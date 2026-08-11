"""
API parser module for extracting API information from documentation
"""
import re
import logging
from typing import List, Dict, Optional
from bs4 import BeautifulSoup, Tag
from src.models import APIElement, APIType, Parameter
import hashlib


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class APIParser:
    """Parser for extracting API information from documentation pages"""
    
    def __init__(self, config: Dict):
        """
        Initialize the API parser
        
        Args:
            config: Configuration dictionary
        """
        self.config = config.get('parser', {})
        self.api_patterns = self.config.get('api_patterns', ['ITK_', 'AOM_', 'POM_', 'WSOM_'])
        self.target_elements = self.config.get('target_elements', ['function', 'method', 'class'])
        
    def parse_page(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """
        Parse a documentation page and extract API elements
        
        Args:
            soup: BeautifulSoup object of the page
            url: URL of the page
            
        Returns:
            List of APIElement objects
        """
        api_elements = []
        
        # Try different parsing strategies
        # First try Doxygen-specific structure (most common for ITK docs)
        api_elements.extend(self._parse_doxygen_list(soup, url))
        
        # Try Doxygen detailed function pages (e.g. aom.h, individual function pages)
        api_elements.extend(self._parse_doxygen_function_detail(soup, url))
        
        # Then try generic strategies
        api_elements.extend(self._parse_function_tables(soup, url))
        api_elements.extend(self._parse_code_blocks(soup, url))
        api_elements.extend(self._parse_api_sections(soup, url))
        api_elements.extend(self._parse_definition_lists(soup, url))
        
        # Remove duplicates based on name
        unique_apis = self._deduplicate_apis(api_elements)
        
        logger.info(f"Extracted {len(unique_apis)} API elements from {url}")
        return unique_apis
    
    def _parse_doxygen_function_detail(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """
        Parse Doxygen detailed function documentation pages.
        
        Handles pages like aom.h that contain full function signatures:
        
        TCCORE_API int AOM_is_type_of (tag_t object_tag, tag_t type_tag, logical * answer)
        
        Description...
        
        Parameters:
          object_tag (I) Tag of an object
          type_tag   (I) Tag of a type object  
          answer     (O) A flag indicating...
        """
        api_elements = []
        
        # Doxygen memitem divs contain individual function documentation
        mem_items = soup.find_all('div', class_='memitem')
        
        for mem_item in mem_items:
            try:
                api = self._extract_from_memitem(mem_item, url)
                if api:
                    api_elements.append(api)
            except Exception as e:
                logger.error(f"Error parsing memitem: {e}")
                continue
        
        # Also try memproto blocks (function prototypes in Doxygen)
        if not mem_items:
            mem_protos = soup.find_all('div', class_='memproto')
            for proto in mem_protos:
                try:
                    api = self._extract_from_memproto(proto, url)
                    if api:
                        api_elements.append(api)
                except Exception as e:
                    continue
        
        if api_elements:
            logger.info(f"Extracted {len(api_elements)} APIs from Doxygen function detail structure")
        
        return api_elements
    
    def _extract_from_memitem(self, mem_item: Tag, url: str) -> Optional[APIElement]:
        """Extract full API details from a Doxygen memitem div"""
        try:
            # Get function prototype from memproto
            proto_div = mem_item.find('div', class_='memproto')
            if not proto_div:
                return None
            
            proto_text = proto_div.get_text(separator=' ', strip=True)
            
            # Extract function name (must match API pattern)
            func_name = None
            name_tag = proto_div.find('a', class_='el')
            if name_tag:
                func_name = name_tag.get_text(strip=True)
            else:
                # Try to extract from text
                match = re.search(r'\b([A-Z][A-Z0-9]*(?:_[A-Za-z0-9]+)+)\s*\(', proto_text)
                if match:
                    func_name = match.group(1)
            
            if not func_name or not self._contains_api_pattern(func_name):
                return None
            
            # Extract return type
            return_type = None
            return_type_tag = proto_div.find('td', class_='memtype')
            if return_type_tag:
                return_type = return_type_tag.get_text(strip=True)
            else:
                # Try to get it from prototype text before function name
                rt_match = re.search(r'(?:TCCORE_API|DLLAPI|extern)?\s*([\w\s\*]+?)\s+' + re.escape(func_name), proto_text)
                if rt_match:
                    return_type = rt_match.group(1).strip()
            
            # Get description from memdoc
            description = ""
            doc_div = mem_item.find('div', class_='memdoc')
            if doc_div:
                # First paragraph is the description
                first_p = doc_div.find('p')
                if first_p:
                    description = first_p.get_text(strip=True)
                else:
                    description = doc_div.get_text(separator=' ', strip=True)[:1000]
            
            # Extract parameters, notes, and return description from memdoc
            parameters = []
            return_description = None
            notes = []
            if doc_div:
                parameters = self._extract_doxygen_params(doc_div)
                return_description, notes = self._extract_notes_and_returns(doc_div)
            
            # Extract module from URL
            module = self._extract_module_from_url(url, func_name)
            
            # Get code snippet (full prototype)
            code_snippet = proto_text[:500]
            
            api_id = self._generate_api_id(func_name, url)
            api_type = self._determine_api_type(func_name, description)
            
            # Build metadata with notes
            metadata = {}
            if notes:
                metadata['notes'] = notes
            
            return APIElement(
                id=api_id,
                name=func_name,
                api_type=api_type,
                module=module,
                description=description,
                parameters=parameters,
                return_type=return_type,
                return_description=return_description,
                url=url,
                code_snippet=code_snippet,
                related_links=[],
                metadata=metadata
            )
        except Exception as e:
            logger.error(f"Error extracting from memitem: {e}")
            return None
    
    def _extract_from_memproto(self, proto: Tag, url: str) -> Optional[APIElement]:
        """Extract API from a standalone memproto div"""
        try:
            proto_text = proto.get_text(separator=' ', strip=True)
            match = re.search(r'\b([A-Z][A-Z0-9]*(?:_[A-Za-z0-9]+)+)\s*\(', proto_text)
            if not match:
                return None
            func_name = match.group(1)
            if not self._contains_api_pattern(func_name):
                return None
            api_id = self._generate_api_id(func_name, url)
            return APIElement(
                id=api_id,
                name=func_name,
                api_type=APIType.FUNCTION,
                module=self._extract_module_from_url(url, func_name),
                description="",
                url=url,
                code_snippet=proto_text[:500]
            )
        except Exception:
            return None
    
    # Direction codes used in ITK/Teamcenter documentation:
    # (I) = Input, (O) = Output, (OF) = Output+Free (caller frees memory),
    # (IF) = Input+Free, (I/O) = Input/Output bidirectional
    _DIRECTION_RE = re.compile(r'^\(([A-Z][A-Z/]*)\)\s*')

    def _extract_doxygen_params(self, doc_div: Tag) -> List[Parameter]:
        """
        Extract parameters from Doxygen documentation table.

        Handles standard Doxygen <dl class="params"> table structure:
          <dl class="params"><dt>Parameters</dt><dd>
            <table class="params">
              <tr>
                <td class="paramdir">[in]</td>
                <td class="paramname">window</td>
                <td>Description of window parameter.</td>
              </tr>
            </table>
          </dd></dl>

        Also handles ITK plain-text direction format: (I), (O), (OF), (IF), (I/O)
        """
        parameters = []

        try:
            # Standard Doxygen params table: <dl class="params"> → <table class="params">
            params_dl = doc_div.find('dl', class_='params')
            if params_dl:
                rows = params_dl.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) < 2:
                        continue

                    # CRITICAL: Use class-based lookup — cells[0] is paramdir (direction),
                    # cells[1] is paramname (the actual name), cells[-1] is description.
                    name_td = row.find('td', class_='paramname')
                    dir_td = row.find('td', class_='paramdir')

                    if not name_td:
                        # Fallback for rows without explicit classes
                        if len(cells) >= 3:
                            param_name = cells[1].get_text(strip=True)
                        else:
                            param_name = cells[0].get_text(strip=True)
                    else:
                        param_name = name_td.get_text(strip=True)

                    # Skip header rows ("Parameters" label row)
                    if not param_name or param_name.lower() in ('parameters', ''):
                        continue

                    # Description is always the last cell
                    desc_text = cells[-1].get_text(strip=True)

                    # Direction: first check paramdir cell ([in]/[out]/[in,out] format)
                    direction = None
                    if dir_td:
                        dir_text = dir_td.get_text(strip=True).lower().strip('[]')
                        if dir_text in ('in',):
                            direction = 'I'
                        elif dir_text in ('out',):
                            direction = 'O'
                        elif dir_text in ('in,out', 'in/out', 'inout'):
                            direction = 'I/O'
                        else:
                            # Try ITK parenthesis format from paramdir text
                            dir_match = self._DIRECTION_RE.match(dir_td.get_text(strip=True))
                            if dir_match:
                                direction = dir_match.group(1)

                    # Also check ITK direction prefix in description: (I), (O), (OF), (IF)
                    if not direction:
                        dir_match = self._DIRECTION_RE.match(desc_text)
                        if dir_match:
                            direction = dir_match.group(1)
                            desc_text = desc_text[dir_match.end():].strip()

                    parameters.append(Parameter(
                        name=param_name,
                        direction=direction,
                        description=desc_text,
                    ))
                return parameters

            # Fallback: look for any <dl> with 'params' in class
            section_dl = doc_div.find('dl', class_=lambda c: c and 'params' in c)
            if section_dl:
                dts = section_dl.find_all('dt')
                dds = section_dl.find_all('dd')
                for dt, dd in zip(dts, dds):
                    name = dt.get_text(strip=True)
                    desc = dd.get_text(strip=True)
                    direction = None
                    if name and name.lower() not in ('parameters',):
                        dir_match = self._DIRECTION_RE.match(desc)
                        if dir_match:
                            direction = dir_match.group(1)
                            desc = desc[dir_match.end():].strip()
                        parameters.append(Parameter(name=name, direction=direction, description=desc))

        except Exception as e:
            logger.error(f"Error extracting params: {e}")

        return parameters

    def _extract_notes_and_returns(self, doc_div: Tag):
        """
        Extract Note and Returns sections from Doxygen memdoc.
        
        Doxygen generates these as:
          <dl class="section note"><dt>Note</dt><dd>...</dd></dl>
          <dl class="section return"><dt>Returns</dt><dd>...</dd></dl>
        
        Returns:
            Tuple of (return_description: str|None, notes: List[str])
        """
        return_description = None
        notes = []
        
        try:
            # Collect all <dl class="section ..."> blocks
            for dl in doc_div.find_all('dl', class_='section'):
                classes = dl.get('class', [])
                dt = dl.find('dt')
                dd = dl.find('dd')
                if not dt or not dd:
                    continue
                
                label = dt.get_text(strip=True).lower()
                content = dd.get_text(separator=' ', strip=True)
                
                if 'return' in label or 'return' in classes:
                    return_description = content
                elif 'note' in label or 'note' in classes:
                    notes.append(content)
                elif 'warning' in label or 'warning' in classes:
                    notes.append(f"Warning: {content}")
                elif 'attention' in label:
                    notes.append(f"Attention: {content}")
            
            # Also handle <dl class="section return"> / <dl class="section note">
            # where the class is on the dl directly
            for dl in doc_div.find_all('dl', class_='return'):
                dd = dl.find('dd')
                if dd and not return_description:
                    return_description = dd.get_text(separator=' ', strip=True)
            
            for dl in doc_div.find_all('dl', class_='note'):
                dd = dl.find('dd')
                if dd:
                    notes.append(dd.get_text(separator=' ', strip=True))
        
        except Exception as e:
            logger.error(f"Error extracting notes/returns: {e}")
        
        return return_description, notes
    
    def _extract_module_from_url(self, url: str, func_name: str) -> Optional[str]:
        """Extract module name from URL or function name prefix"""
        # Try from function name prefix (e.g. AOM_is_type_of -> AOM)
        match = re.match(r'^([A-Z][A-Z0-9]+)_', func_name)
        if match:
            return match.group(1)
        # Try from URL (e.g. group___a_o_m.html -> AOM)
        url_match = re.search(r'group___?([A-Z_]+)', url)
        if url_match:
            return url_match.group(1).strip('_')
        return None
    
    def _parse_doxygen_list(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """
        Parse Doxygen-generated API list structure
        
        This handles the specific structure used by Siemens ITK documentation:
        <div class="contents">
          <ul>
            <li>API_NAME : <a href="...">header.h</a></li>
          </ul>
        </div>
        """
        api_elements = []
        
        # Find the contents div
        contents_div = soup.find('div', class_='contents')
        if not contents_div:
            return api_elements
        
        # Find all list items in the contents
        list_items = contents_div.find_all('li')
        logger.info(f"Found {len(list_items)} list items in Doxygen structure")
        
        for li in list_items:
            try:
                # Get the full text
                full_text = li.get_text(strip=True)
                
                # Split by colon - format is "API_NAME : file.h"
                if ':' not in full_text:
                    continue
                
                parts = full_text.split(':', 1)
                api_name = parts[0].strip()
                
                # Skip if doesn't match any API pattern
                if not self._contains_api_pattern(api_name):
                    continue
                
                # Extract all hyperlinks from this list item
                links = li.find_all('a', href=True)
                related_links = []
                module = None
                
                for link in links:
                    href = link.get('href', '')
                    link_text = link.get_text(strip=True)
                    
                    # Build absolute URL
                    from urllib.parse import urljoin
                    absolute_url = urljoin(url, href)
                    related_links.append(absolute_url)
                    
                    # Extract module from the link if it contains "group_"
                    if 'group_' in href and not module:
                        # Extract module name from URL like "group___x_f_o_r_m_e_r.html"
                        module_match = re.search(r'group___?([A-Z_]+)', href)
                        if module_match:
                            module = module_match.group(1)
                    
                    # Also check if the link text is a header file name
                    if link_text.endswith('.h'):
                        if not module:
                            # Use header file name as module
                            module = link_text.replace('.h', '')
                
                # Determine API type
                api_type = self._determine_api_type(api_name, full_text)
                
                # Generate unique ID
                api_id = self._generate_api_id(api_name, url)
                
                # Create API element
                api_element = APIElement(
                    id=api_id,
                    name=api_name,
                    api_type=api_type,
                    module=module,
                    description=f"Defined in {parts[1].strip()}" if len(parts) > 1 else "",
                    url=url,
                    related_links=related_links,
                    tags=[api_type.value]
                )
                
                api_elements.append(api_element)
                
            except Exception as e:
                logger.error(f"Error parsing Doxygen list item: {e}")
                continue
        
        logger.info(f"Extracted {len(api_elements)} APIs from Doxygen list structure")
        return api_elements
    
    def _parse_function_tables(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """Parse API information from table structures"""
        api_elements = []
        
        # Look for tables containing API information
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    # Check if this looks like an API definition
                    text = ' '.join(cell.get_text(strip=True) for cell in cells)
                    if self._contains_api_pattern(text):
                        api = self._extract_api_from_row(row, url)
                        if api:
                            api_elements.append(api)
        
        return api_elements
    
    def _parse_code_blocks(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """Parse API information from code blocks"""
        api_elements = []
        
        # Look for code blocks
        code_blocks = soup.find_all(['code', 'pre'])
        for block in code_blocks:
            text = block.get_text()
            if self._contains_api_pattern(text):
                apis = self._extract_apis_from_code(text, block, url)
                api_elements.extend(apis)
        
        return api_elements
    
    def _parse_api_sections(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """Parse API sections with headings and descriptions"""
        api_elements = []
        
        # Look for headings that might indicate API sections
        headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        for heading in headings:
            heading_text = heading.get_text(strip=True)
            if self._contains_api_pattern(heading_text):
                # Extract API from the section following this heading
                api = self._extract_api_from_section(heading, url)
                if api:
                    api_elements.append(api)
        
        return api_elements
    
    def _parse_definition_lists(self, soup: BeautifulSoup, url: str) -> List[APIElement]:
        """Parse API information from definition lists (dl, dt, dd)"""
        api_elements = []
        
        dl_tags = soup.find_all('dl')
        for dl in dl_tags:
            dt_tags = dl.find_all('dt')
            for dt in dt_tags:
                dt_text = dt.get_text(strip=True)
                if self._contains_api_pattern(dt_text):
                    dd = dt.find_next_sibling('dd')
                    api = self._extract_api_from_definition(dt, dd, url)
                    if api:
                        api_elements.append(api)
        
        return api_elements
    
    def _extract_api_from_row(self, row: Tag, url: str) -> Optional[APIElement]:
        """Extract API element from a table row"""
        try:
            cells = row.find_all(['td', 'th'])
            if not cells:
                return None
            
            # Try to identify API name, description, parameters
            api_name = None
            description = ""
            
            for cell in cells:
                text = cell.get_text(strip=True)
                if self._contains_api_pattern(text):
                    # Extract the API name
                    match = re.search(r'(\w+_\w+(?:_\w+)*)', text)
                    if match:
                        api_name = match.group(1)
                        break
            
            if not api_name:
                return None
            
            # Get description from subsequent cells
            if len(cells) > 1:
                description = ' '.join(cell.get_text(strip=True) for cell in cells[1:])
            
            api_type = self._determine_api_type(api_name, description)
            api_id = self._generate_api_id(api_name, url)
            
            return APIElement(
                id=api_id,
                name=api_name,
                api_type=api_type,
                description=description,
                url=url
            )
        except Exception as e:
            logger.error(f"Error extracting API from row: {e}")
            return None
    
    def _extract_apis_from_code(self, code_text: str, element: Tag, url: str) -> List[APIElement]:
        """Extract API elements from code text"""
        api_elements = []
        
        # Find all potential API names using patterns
        for pattern in self.api_patterns:
            matches = re.finditer(rf'({pattern}\w+)\s*\(([^)]*)\)', code_text)
            for match in matches:
                api_name = match.group(1)
                params_text = match.group(2)
                
                # Parse parameters
                parameters = self._parse_parameters(params_text)
                
                # Extract return type if present
                return_type = self._extract_return_type(code_text, api_name)
                
                api_id = self._generate_api_id(api_name, url)
                
                # Get surrounding context as description
                description = self._get_surrounding_description(element)
                
                api_elements.append(APIElement(
                    id=api_id,
                    name=api_name,
                    api_type=APIType.FUNCTION,
                    description=description,
                    parameters=parameters,
                    return_type=return_type,
                    url=url,
                    code_snippet=code_text[:500]  # First 500 chars
                ))
        
        return api_elements
    
    def _extract_api_from_section(self, heading: Tag, url: str) -> Optional[APIElement]:
        """Extract API from a section starting with a heading"""
        try:
            heading_text = heading.get_text(strip=True)
            
            # Extract API name from heading
            match = re.search(r'(\w+_\w+(?:_\w+)*)', heading_text)
            if not match:
                return None
            
            api_name = match.group(1)
            api_id = self._generate_api_id(api_name, url)
            
            # Collect content until next heading of same or higher level
            description_parts = []
            parameters = []
            return_type = None
            code_snippet = None
            examples = []
            
            current = heading.find_next_sibling()
            while current and current.name not in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                if current.name == 'p':
                    description_parts.append(current.get_text(strip=True))
                elif current.name in ['code', 'pre']:
                    if not code_snippet:
                        code_snippet = current.get_text()
                    else:
                        examples.append(current.get_text())
                elif current.name == 'ul' or current.name == 'ol':
                    # Might be parameter list
                    params = self._extract_parameters_from_list(current)
                    if params:
                        parameters.extend(params)
                
                current = current.find_next_sibling()
            
            description = ' '.join(description_parts)
            api_type = self._determine_api_type(api_name, description)
            
            return APIElement(
                id=api_id,
                name=api_name,
                api_type=api_type,
                description=description,
                parameters=parameters,
                return_type=return_type,
                url=url,
                code_snippet=code_snippet,
                examples=examples
            )
        except Exception as e:
            logger.error(f"Error extracting API from section: {e}")
            return None
    
    def _extract_api_from_definition(self, dt: Tag, dd: Optional[Tag], url: str) -> Optional[APIElement]:
        """Extract API from definition list"""
        try:
            dt_text = dt.get_text(strip=True)
            match = re.search(r'(\w+_\w+(?:_\w+)*)', dt_text)
            if not match:
                return None
            
            api_name = match.group(1)
            api_id = self._generate_api_id(api_name, url)
            description = dd.get_text(strip=True) if dd else ""
            
            api_type = self._determine_api_type(api_name, description)
            
            return APIElement(
                id=api_id,
                name=api_name,
                api_type=api_type,
                description=description,
                url=url
            )
        except Exception as e:
            logger.error(f"Error extracting API from definition: {e}")
            return None
    
    def _parse_parameters(self, params_text: str) -> List[Parameter]:
        """Parse parameter string into Parameter objects"""
        parameters = []
        if not params_text.strip():
            return parameters
        
        # Split by comma
        param_parts = params_text.split(',')
        for part in param_parts:
            part = part.strip()
            if not part:
                continue
            
            # Try to parse type and name
            # Format might be "type name" or just "name"
            tokens = part.split()
            if len(tokens) >= 2:
                param_type = tokens[0]
                param_name = tokens[1]
            else:
                param_type = None
                param_name = tokens[0] if tokens else part
            
            parameters.append(Parameter(
                name=param_name,
                type=param_type
            ))
        
        return parameters
    
    def _extract_parameters_from_list(self, list_element: Tag) -> List[Parameter]:
        """Extract parameters from a list element"""
        parameters = []
        items = list_element.find_all('li')
        
        for item in items:
            text = item.get_text(strip=True)
            # Look for parameter patterns like "name (type): description"
            match = re.match(r'(\w+)\s*(?:\(([^)]+)\))?\s*[:-]?\s*(.*)', text)
            if match:
                param_name = match.group(1)
                param_type = match.group(2)
                param_desc = match.group(3)
                
                parameters.append(Parameter(
                    name=param_name,
                    type=param_type,
                    description=param_desc if param_desc else None
                ))
        
        return parameters
    
    def _extract_return_type(self, code_text: str, api_name: str) -> Optional[str]:
        """Extract return type from code"""
        # Look for patterns like "int api_name(" or "api_name() -> int"
        pattern1 = rf'(\w+)\s+{re.escape(api_name)}\s*\('
        pattern2 = rf'{re.escape(api_name)}\s*\([^)]*\)\s*->\s*(\w+)'
        
        match = re.search(pattern1, code_text) or re.search(pattern2, code_text)
        if match:
            return match.group(1)
        return None
    
    def _get_surrounding_description(self, element: Tag) -> str:
        """Get description from surrounding elements"""
        description_parts = []
        
        # Look backwards for description
        prev = element.find_previous_sibling()
        if prev and prev.name == 'p':
            description_parts.append(prev.get_text(strip=True))
        
        # Look forwards for description
        next_elem = element.find_next_sibling()
        if next_elem and next_elem.name == 'p':
            description_parts.append(next_elem.get_text(strip=True))
        
        return ' '.join(description_parts)
    
    def _contains_api_pattern(self, text: str) -> bool:
        """Check if text contains any API pattern"""
        # Check configured patterns
        if any(pattern in text for pattern in self.api_patterns):
            return True
        
        # Also check for common ITK/Teamcenter patterns not in config
        # All caps with underscores (like XFORMER_create_function_scope)
        if re.match(r'^[A-Z][A-Z0-9_]*(_[a-z]|_[A-Z]|\(\))', text):
            return True
        
        # Mixed case with underscores starting with caps (XML_DATA_, XLT_REF, etc)
        if re.match(r'^[A-Z]{2,}[A-Z0-9_]*', text):
            return True
        
        return False
    
    def _determine_api_type(self, name: str, description: str) -> APIType:
        """Determine the type of API element"""
        desc_lower = description.lower()
        name_lower = name.lower()
        
        if 'class' in desc_lower or 'Class' in description:
            return APIType.CLASS
        elif 'method' in desc_lower:
            return APIType.METHOD
        elif 'constant' in desc_lower or name.isupper():
            return APIType.CONSTANT
        elif 'enum' in desc_lower:
            return APIType.ENUM
        elif 'interface' in desc_lower:
            return APIType.INTERFACE
        else:
            return APIType.FUNCTION
    
    def _generate_api_id(self, api_name: str, url: str) -> str:
        """Generate a unique ID for an API element"""
        combined = f"{api_name}_{url}"
        return hashlib.md5(combined.encode()).hexdigest()[:16]
    
    def _deduplicate_apis(self, api_elements: List[APIElement]) -> List[APIElement]:
        """Remove duplicate API elements based on name"""
        seen = {}
        unique = []
        
        for api in api_elements:
            if api.name not in seen:
                seen[api.name] = api
                unique.append(api)
            else:
                # Merge information if we see the same API again
                existing = seen[api.name]
                if api.description and len(api.description) > len(existing.description or ""):
                    existing.description = api.description
                if api.parameters and not existing.parameters:
                    existing.parameters = api.parameters
                if api.code_snippet and not existing.code_snippet:
                    existing.code_snippet = api.code_snippet
        
        return unique
