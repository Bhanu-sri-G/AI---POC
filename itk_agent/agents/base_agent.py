 
"""
Base agent class and LLM interface for the ITK Agent system.
"""

import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from ..config import AgentConfig, LLMConfig


logger = logging.getLogger(__name__)


class LLMInterface:
    """
    Interface for interacting with Large Language Models.
    
    Supports multiple providers: OpenAI, Azure OpenAI, Ollama, Anthropic.
    """
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client based on provider."""
        provider = self.config.provider.lower()
        
        if provider == "openai":
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.config.api_key)
                logger.info("Initialized OpenAI client")
            except ImportError:
                logger.error("openai package not installed. Run: pip install openai")
                raise
                
        elif provider == "azure":
            try:
                from openai import AzureOpenAI
                self.client = AzureOpenAI(
                    api_key=self.config.api_key,
                    azure_endpoint=self.config.azure_endpoint,
                    api_version="2024-02-15-preview"
                )
                logger.info("Initialized Azure OpenAI client")
            except ImportError:
                logger.error("openai package not installed. Run: pip install openai")
                raise
                
        elif provider == "ollama":
            # Ollama uses OpenAI-compatible API
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    base_url="http://localhost:11434/v1",
                    api_key="ollama"  # Ollama doesn't require real key
                )
                logger.info("Initialized Ollama client")
            except ImportError:
                logger.error("openai package not installed. Run: pip install openai")
                raise
                
        elif provider == "anthropic":
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=self.config.api_key)
                logger.info("Initialized Anthropic client")
            except ImportError:
                logger.error("anthropic package not installed. Run: pip install anthropic")
                raise
                
        elif provider == "gemini":
            try:
                import google.generativeai as genai
                api_key = self.config.gemini_api_key or self.config.api_key
                if not api_key:
                    raise ValueError("GEMINI_API_KEY environment variable not set")
                genai.configure(api_key=api_key)
                self.client = genai.GenerativeModel(self.config.model_name)
                logger.info(f"Initialized Gemini client with model: {self.config.model_name}")
            except ImportError:
                logger.error("google-generativeai package not installed. Run: pip install google-generativeai")
                raise
                
        elif provider == "groq":
            # Groq uses OpenAI-compatible API
            try:
                from openai import OpenAI
                api_key = self.config.groq_api_key or self.config.api_key
                if not api_key:
                    raise ValueError("GROQ_API_KEY environment variable not set")
                self.client = OpenAI(
                    base_url="https://api.groq.com/openai/v1",
                    api_key=api_key
                )
                logger.info(f"Initialized Groq client with model: {self.config.model_name}")
            except ImportError:
                logger.error("openai package not installed. Run: pip install openai")
                raise
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
    
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            system_prompt: System context/instructions
            user_prompt: User's query
            temperature: Override default temperature
            max_tokens: Override default max tokens
            
        Returns:
            Generated text response
        """
        temp = temperature if temperature is not None else self.config.temperature
        tokens = max_tokens if max_tokens is not None else self.config.max_tokens
        
        provider = self.config.provider.lower()
        
        try:
            if provider in ["openai", "azure", "ollama", "groq"]:
                model = self.config.azure_deployment if provider == "azure" else self.config.model_name
                
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=temp,
                    max_tokens=tokens
                )
                return response.choices[0].message.content.strip()
                
            elif provider == "anthropic":
                response = self.client.messages.create(
                    model=self.config.model_name,
                    max_tokens=tokens,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_prompt}
                    ]
                )
                return response.content[0].text.strip()
                
            elif provider == "gemini":
                # Gemini uses a combined prompt approach
                full_prompt = f"System Instructions:\n{system_prompt}\n\nUser Query:\n{user_prompt}"
                
                generation_config = {
                    "temperature": temp,
                    "max_output_tokens": tokens,
                }
                
                response = self.client.generate_content(
                    full_prompt,
                    generation_config=generation_config
                )
                return response.text.strip()
                
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise
    
    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0
    ) -> Dict[str, Any]:
        """
        Generate a JSON response from the LLM.
        Automatically parses the response and handles JSON extraction.
        """
        # Add JSON instruction to system prompt
        json_system = system_prompt + "\n\nIMPORTANT: Respond ONLY with valid JSON. No additional text."
        
        response = self.generate(json_system, user_prompt, temperature=temperature)
        
        # Try to parse JSON
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            
            # Return empty dict on failure
            logger.warning(f"Failed to parse JSON from LLM response: {response[:200]}...")
            return {}


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system.
    
    Provides:
    - LLM interface
    - Logging
    - Common utilities
    """
    
    def __init__(self, config: AgentConfig, llm: Optional[LLMInterface] = None):
        self.config = config
        self.llm = llm or LLMInterface(config.llm)
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the agent's name."""
        pass
    
    @abstractmethod
    def process(self, input_data: Any) -> Any:
        """
        Process input and return output.
        Each agent implements its own processing logic.
        """
        pass
    
    def log_info(self, message: str):
        """Log an info message."""
        self.logger.info(f"[{self.name}] {message}")
    
    def log_debug(self, message: str):
        """Log a debug message."""
        self.logger.debug(f"[{self.name}] {message}")
    
    def log_error(self, message: str):
        """Log an error message."""
        self.logger.error(f"[{self.name}] {message}")
    
    def extract_json_from_text(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Extract JSON object from text that may contain other content.
        """
        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON object in text
        patterns = [
            r'```json\s*([\s\S]*?)\s*```',  # Markdown code block
            r'```\s*([\s\S]*?)\s*```',       # Generic code block
            r'(\{[\s\S]*\})',                 # Raw JSON object
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    continue
        
        return None
