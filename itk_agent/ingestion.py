 
"""
Data ingestion module for loading ITK API JSON files into ChromaDB.
"""

import json
import os
import logging
import re
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from .config import AgentConfig
from .database import ITKDatabase
from .models import ITKApi, APIParameter, CodePattern


logger = logging.getLogger(__name__)


class DataIngester:
    """
    Ingests ITK API data from JSON files into ChromaDB.
    
    Supports:
    - Single file ingestion
    - Directory batch ingestion
    - Incremental updates
    """
    
    def __init__(self, database: ITKDatabase, config: AgentConfig):
        self.database = database
        self.config = config
        self.stats = {
            "files_processed": 0,
            "apis_added": 0,
            "apis_updated": 0,
            "errors": 0,            "qa_examples_added": 0
        }
    
    def ingest_file(self, file_path: str) -> int:
        """
        Ingest a single JSON file containing ITK API data.
        
        Expected JSON format:
        {
            "source": "tccore/aom.h",
            "apis": [
                {
                    "id": "...",
                    "name": "AOM_save",
                    ...
                }
            ]
        }
        
        Returns: Number of APIs added
        """
        path = Path(file_path)
        
        if not path.exists():
            logger.error(f"File not found: {file_path}")
            self.stats["errors"] += 1
            return 0
        
        if not path.suffix.lower() == ".json":
            logger.warning(f"Skipping non-JSON file: {file_path}")
            return 0
        
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            apis = self._parse_api_data(data)
            
            if apis:
                count = self.database.add_apis_bulk(apis)
                self.stats["files_processed"] += 1
                self.stats["apis_added"] += count
                logger.info(f"Ingested {count} APIs from {path.name}")
                return count
            else:
                logger.warning(f"No APIs found in {file_path}")
                return 0
                
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error in {file_path}: {e}")
            self.stats["errors"] += 1
            return 0
        except Exception as e:
            logger.error(f"Error ingesting {file_path}: {e}")
            self.stats["errors"] += 1
            return 0
    
    def ingest_directory(
        self,
        directory_path: str,
        recursive: bool = True,
        pattern: str = "*.json"
    ) -> int:
        """
        Ingest all JSON files from a directory.
        
        Returns: Total number of APIs added
        """
        dir_path = Path(directory_path)
        
        if not dir_path.exists():
            logger.error(f"Directory not found: {directory_path}")
            return 0
        
        if not dir_path.is_dir():
            logger.error(f"Not a directory: {directory_path}")
            return 0
        
        # Find all matching files
        if recursive:
            files = list(dir_path.rglob(pattern))
        else:
            files = list(dir_path.glob(pattern))
        
        logger.info(f"Found {len(files)} JSON files in {directory_path}")
        
        total_apis = 0
        for file_path in files:
            count = self.ingest_file(str(file_path))
            total_apis += count
        
        # Persist after bulk ingestion
        self.database.persist()
        
        logger.info(f"Ingestion complete: {total_apis} APIs from {len(files)} files")
        return total_apis
    
    def ingest_from_dict(self, data: Dict[str, Any]) -> int:
        """
        Ingest API data directly from a dictionary.
        Useful for programmatic ingestion.
        """
        apis = self._parse_api_data(data)
        
        if apis:
            count = self.database.add_apis_bulk(apis)
            self.stats["apis_added"] += count
            return count
        
        return 0
    def ingest_qa_file(self, file_path: str) -> int:
        """
        Ingest Question/Answer text file into the QA collection.
        """

        path = Path(file_path)

        if not path.exists():
            logger.error(f"QA file not found: {file_path}")
            return 0

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        blocks = self._split_qa_blocks(content)
        existing_count = self.database.qa_collection.count()
        ids = []
        documents = []
        metadatas = []
        print(f"Number of QA blocks found: {len(blocks)}")
        for index, block in enumerate(blocks):

            metadata = self._extract_qa_metadata(block)

            ids.append(f"qa_{existing_count + index + 1:03d}")

            documents.append(block)

            metadatas.append(metadata)

        count = self.database.add_qa_examples_bulk(
            ids,
            documents,
            metadatas
        )
        self.stats["qa_examples_added"] += count

        self.database.persist()

        logger.info(f"Added {count} QA examples")

        return count
    
    def get_stats(self) -> Dict[str, int]:
        """Get ingestion statistics."""
        return self.stats.copy()
    
    def reset_stats(self) -> None:
        """Reset ingestion statistics."""
        self.stats = {
            "files_processed": 0,
            "apis_added": 0,
            "apis_updated": 0,
            "errors": 0
        }
    
    def _parse_api_data(self, data: Dict[str, Any]) -> List[ITKApi]:
        """
        Parse API data from JSON structure.
        
        Handles both single API and array of APIs.
        """
        apis = []
        
        # Check for apis array
        apis_data = data.get("apis", [])
        
        if not apis_data:
            # Maybe it's a single API object
            if "name" in data and "id" in data:
                apis_data = [data]
            else:
                return []
        
        # Get source metadata
        source = data.get("source", "")
        source_url = data.get("url", "")
        
        for api_data in apis_data:
            try:
                api = self._parse_single_api(api_data, source, source_url)
                if api:
                    apis.append(api)
            except Exception as e:
                logger.warning(f"Failed to parse API: {api_data.get('name', 'unknown')}: {e}")
                continue
        
        return apis
    
    def _parse_single_api(
        self,
        api_data: Dict[str, Any],
        source: str = "",
        source_url: str = ""
    ) -> Optional[ITKApi]:
        """Parse a single API entry from JSON."""
        
        # Required fields
        api_id = api_data.get("id")
        name = api_data.get("name")
        
        if not api_id or not name:
            logger.warning(f"API missing id or name: {api_data}")
            return None
        
        # Parse parameters
        parameters = []
        for param_data in api_data.get("parameters", []):
            param = APIParameter(
                name=param_data.get("name", ""),
                type=param_data.get("type"),
                direction=param_data.get("direction", "I"),
                description=param_data.get("description", "")
            )
            parameters.append(param)
        
        # Create API object
        api = ITKApi(
            id=api_id,
            name=name,
            type=api_data.get("type", "function"),
            module=api_data.get("module", self._extract_module(name)),
            header_file=api_data.get("header_file", ""),
            url=api_data.get("url", source_url),
            prototype=api_data.get("prototype", ""),
            description=api_data.get("description", ""),
            parameters=parameters,
            return_type=api_data.get("return_type"),
            return_description=api_data.get("return_description"),
            constraints=api_data.get("constraints", []),
            notes=api_data.get("notes", []),
            code_snippet=api_data.get("code_snippet", ""),
            related_links=api_data.get("related_links", []),
            tags=api_data.get("tags", []),
            metadata=api_data.get("metadata", {}),
            deprecated=api_data.get("deprecated", False)
        )
        
        return api
    
    def _extract_module(self, api_name: str) -> str:
        """
        Extract module name from API name prefix.
        
        Examples:
        - AOM_save -> TCCORE
        - ITEM_create_item -> ITEM
        - BOM_init -> BOM
        """
        # Common prefix to module mapping
        prefix_map = {
            "AOM": "TCCORE",
            "AOM_PROP": "TCCORE",
            "TCTYPE": "TCCORE",
            "POM": "TCCORE",
            "PROP": "PROPERTY",
            "ITEM": "ITEM",
            "BOM": "BOM",
            "FL": "FOLDER",
            "SA": "SA",
            "EPM": "EPM",
            "PS": "PS",
            "AE": "AE",
            "IMF": "IMF",
            "TC": "TCCORE"
        }
        
        # Check compound prefixes first (e.g., AOM_PROP_)
        api_name_upper = api_name.upper()
        if api_name_upper.startswith("AOM_PROP_"):
            return "TCCORE"
        
        # Extract prefix (before first underscore)
        if "_" in api_name:
            prefix = api_name.split("_")[0].upper()
            return prefix_map.get(prefix, prefix)
        
        return "UNKNOWN"
    def _split_qa_blocks(
        self,
        content: str
    ):
        """
        Split QA text file into individual questions.
        """

        blocks = re.split(
            r"=+\s*\n(?:QUESTION END|DOCUMENT END)\s*\n=+",
            content
        )

        return [
            block.strip()
            for block in blocks
            if block.strip()
        ]
    def _extract_qa_metadata(
        self,
        block: str
    ):
        """
        Extract searchable metadata from a QA block.
        """

        metadata = {
            "question": "",
            "primary_api": "",
            "module": "",
            "source": "teamcenter_itk_qa.txt"
        }

        question = re.search(
            r"Question:\s*(.*?)\n",
            block,
            re.DOTALL
        )

        if question:
            metadata["question"] = question.group(1).strip()

        api = re.search(
            r"Primary API:\s*(.*?)\n",
            block
        )

        if api:
            metadata["primary_api"] = api.group(1).strip()

        module = re.search(
            r"Module:\s*(.*?)\n",
            block
        )

        if module:
            metadata["module"] = module.group(1).strip()

        return metadata


def create_sample_code_patterns() -> List[CodePattern]:
    """
    Create sample code patterns for common ITK operations.
    These can be loaded into the database for code generation guidance.
    """
    patterns = []
    
    # Load-Modify-Save pattern
    patterns.append(CodePattern(
        id="pattern_load_modify_save",
        pattern_name="load_modify_save",
        description="Load an object, modify it, and save changes",
        apis_used=["AOM_refresh", "AOM_save"],
        use_case="Modify existing Teamcenter object properties",
        code_template="""
// Load object for modification
ifail = AOM_refresh(object_tag, TRUE);
CHECK_FAIL;

// Make modifications here
// ...

// Save changes
ifail = AOM_save(object_tag);
CHECK_FAIL;

// Unlock object
ifail = AOM_refresh(object_tag, FALSE);
CHECK_FAIL;
""",
        prerequisites=["Object must exist in database", "User must have write access"],
        cleanup_steps=["Always unlock object with AOM_refresh(obj, FALSE)"]
    ))
    
    # Bulk save pattern
    patterns.append(CodePattern(
        id="pattern_bulk_save",
        pattern_name="bulk_save",
        description="Save multiple objects in a single transaction",
        apis_used=["AOM_bulk_save_instances", "AOM_refresh"],
        use_case="Efficient bulk modification of multiple objects",
        code_template="""
// Lock all objects for modification
for (int i = 0; i < n_objects; i++)
{
    ifail = AOM_refresh(objects[i], TRUE);
    if (ifail != ITK_ok)
    {
        // Handle error
    }
}

// Make modifications to all objects
// ...

// Bulk save all objects
ifail = AOM_bulk_save_instances(n_objects, objects);
CHECK_FAIL;

// Unlock all objects
for (int i = 0; i < n_objects; i++)
{
    AOM_refresh(objects[i], FALSE);
}
""",
        prerequisites=["All objects must be locked before modification"],
        cleanup_steps=["Unlock all objects even if save fails"]
    ))
    
    # Bulk delete pattern
    patterns.append(CodePattern(
        id="pattern_bulk_delete",
        pattern_name="bulk_delete",
        description="Delete multiple objects with error tracking",
        apis_used=["AOM_bulk_delete_instances"],
        use_case="Delete multiple objects and track individual failures",
        code_template="""
int* delete_status = NULL;

// Delete objects in bulk
ifail = AOM_bulk_delete_instances(n_objects, objects, &delete_status);

if (ifail != ITK_ok)
{
    // Overall operation failed
    return ifail;
}

// Check individual results
for (int i = 0; i < n_objects; i++)
{
    if (delete_status[i] != ITK_ok)
    {
        // Log failure for object i
    }
}

// Cleanup
if (delete_status != NULL)
{
    MEM_free(delete_status);
}
""",
        prerequisites=["User must have delete access to all objects"],
        cleanup_steps=["Free delete_status array with MEM_free"]
    ))
    
    return patterns


def ingest_default_patterns(database: ITKDatabase) -> int:
    """Load default code patterns into the database."""
    patterns = create_sample_code_patterns()
    
    for pattern in patterns:
        database.add_code_pattern(pattern)
    
    logger.info(f"Added {len(patterns)} default code patterns")
    return len(patterns)
