"""
Prompt management system for G-SIA.

This module provides centralized prompt management with versioning,
A/B testing capabilities, and dynamic prompt loading.
"""

import json
from typing import Dict, Any, Optional, List
from pathlib import Path
from dataclasses import dataclass
from enum import Enum


class PromptVersion(Enum):
    """Available prompt versions."""
    V1 = "v1"
    V2 = "v2"
    LATEST = "latest"


@dataclass
class PromptConfig:
    """Configuration for a prompt template."""
    
    name: str
    version: str
    template: str
    variables: List[str]
    description: str = ""
    tags: List[str] = None
    is_active: bool = True
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []


class PromptManager:
    """
    Centralized prompt management system.
    
    Provides versioning, A/B testing, and dynamic prompt loading
    to eliminate hardcoded prompts in agent constructors.
    """
    
    def __init__(self, prompts_dir: Optional[str] = None):
        """
        Initialize prompt manager.
        
        Args:
            prompts_dir: Directory containing prompt files (optional)
        """
        self.prompts_dir = Path(prompts_dir) if prompts_dir else Path(__file__).parent
        self._prompts: Dict[str, Dict[str, PromptConfig]] = {}
        self._load_prompts()
    
    def _load_prompts(self):
        """Load all available prompts."""
        # Load built-in prompts
        self._load_builtin_prompts()
        
        # Load external prompt files if directory exists
        if self.prompts_dir.exists():
            self._load_external_prompts()
    
    def _load_builtin_prompts(self):
        """Load built-in prompt templates."""
        from .policy_prompts import POLICY_ANALYSIS_PROMPT, POLICY_ANALYSIS_PROMPT_V2
        from .query_rewriter_prompts import QUERY_REWRITE_PROMPT, QUERY_REWRITE_PROMPT_V2
        from .sql_prompts import SQL_GENERATION_PROMPT, SQL_GENERATION_PROMPT_V2
        
        # Policy analysis prompts
        self._register_prompt(PromptConfig(
            name="policy_analysis",
            version="v1",
            template=POLICY_ANALYSIS_PROMPT,
            variables=["query", "context"],
            description="Policy compliance analysis prompt",
            tags=["policy", "compliance", "analysis"]
        ))
        
        self._register_prompt(PromptConfig(
            name="policy_analysis",
            version="v2",
            template=POLICY_ANALYSIS_PROMPT_V2,
            variables=["query", "context"],
            description="Enhanced policy compliance analysis prompt",
            tags=["policy", "compliance", "analysis", "enhanced"]
        ))
        
        # Query rewriter prompts
        self._register_prompt(PromptConfig(
            name="query_rewrite",
            version="v1",
            template=QUERY_REWRITE_PROMPT,
            variables=["original_query", "violations", "requirements"],
            description="Query rewriting prompt",
            tags=["rewrite", "compliance", "query"]
        ))
        
        self._register_prompt(PromptConfig(
            name="query_rewrite",
            version="v2",
            template=QUERY_REWRITE_PROMPT_V2,
            variables=["original_query", "violations", "requirements"],
            description="Enhanced query rewriting prompt",
            tags=["rewrite", "compliance", "query", "enhanced"]
        ))
        
        # SQL generation prompts
        self._register_prompt(PromptConfig(
            name="sql_generation",
            version="v1",
            template=SQL_GENERATION_PROMPT,
            variables=["schema_info", "question"],
            description="SQL generation prompt",
            tags=["sql", "generation", "database"]
        ))
        
        self._register_prompt(PromptConfig(
            name="sql_generation",
            version="v2",
            template=SQL_GENERATION_PROMPT_V2,
            variables=["schema_info", "question"],
            description="Enhanced SQL generation prompt",
            tags=["sql", "generation", "database", "enhanced"]
        ))
    
    def _load_external_prompts(self):
        """Load external prompt files from directory."""
        for prompt_file in self.prompts_dir.glob("*.json"):
            try:
                with open(prompt_file, 'r', encoding='utf-8') as f:
                    prompt_data = json.load(f)
                
                config = PromptConfig(**prompt_data)
                self._register_prompt(config)
                
            except Exception as e:
                print(f"Warning: Failed to load prompt file {prompt_file}: {e}")
    
    def _register_prompt(self, config: PromptConfig):
        """Register a prompt configuration."""
        if config.name not in self._prompts:
            self._prompts[config.name] = {}
        
        self._prompts[config.name][config.version] = config
    
    def get_prompt(
        self, 
        name: str, 
        version: str = "latest",
        **variables
    ) -> str:
        """
        Get a prompt template with variables substituted.
        
        Args:
            name: Prompt name
            version: Prompt version (default: "latest")
            **variables: Variables to substitute in the template
            
        Returns:
            Formatted prompt string
            
        Raises:
            ValueError: If prompt not found or variables missing
        """
        if name not in self._prompts:
            raise ValueError(f"Prompt '{name}' not found")
        
        prompt_versions = self._prompts[name]
        
        # Determine version to use
        if version == "latest":
            # Use the highest version number
            available_versions = list(prompt_versions.keys())
            if not available_versions:
                raise ValueError(f"No versions available for prompt '{name}'")
            version = max(available_versions)
        
        if version not in prompt_versions:
            available = list(prompt_versions.keys())
            raise ValueError(f"Version '{version}' not found for prompt '{name}'. Available: {available}")
        
        config = prompt_versions[version]
        
        if not config.is_active:
            raise ValueError(f"Prompt '{name}' version '{version}' is not active")
        
        # Check for missing variables
        missing_vars = [var for var in config.variables if var not in variables]
        if missing_vars:
            raise ValueError(f"Missing required variables for prompt '{name}': {missing_vars}")
        
        # Format the template
        try:
            return config.template.format(**variables)
        except KeyError as e:
            raise ValueError(f"Error formatting prompt '{name}': {e}")
    
    def list_prompts(self) -> Dict[str, List[str]]:
        """List all available prompts and their versions."""
        return {
            name: list(versions.keys()) 
            for name, versions in self._prompts.items()
        }
    
    def get_prompt_info(self, name: str, version: str = "latest") -> Dict[str, Any]:
        """Get information about a specific prompt."""
        if name not in self._prompts:
            raise ValueError(f"Prompt '{name}' not found")
        
        prompt_versions = self._prompts[name]
        
        if version == "latest":
            version = max(prompt_versions.keys())
        
        if version not in prompt_versions:
            raise ValueError(f"Version '{version}' not found for prompt '{name}'")
        
        config = prompt_versions[version]
        
        return {
            "name": config.name,
            "version": config.version,
            "description": config.description,
            "variables": config.variables,
            "tags": config.tags,
            "is_active": config.is_active
        }
    
    def set_active_version(self, name: str, version: str):
        """Set the active version for a prompt."""
        if name not in self._prompts:
            raise ValueError(f"Prompt '{name}' not found")
        
        if version not in self._prompts[name]:
            raise ValueError(f"Version '{version}' not found for prompt '{name}'")
        
        # Deactivate all versions
        for v in self._prompts[name].values():
            v.is_active = False
        
        # Activate the specified version
        self._prompts[name][version].is_active = True
    
    def add_prompt(self, config: PromptConfig):
        """Add a new prompt configuration."""
        self._register_prompt(config)
    
    def export_prompts(self, output_file: str):
        """Export all prompts to a JSON file."""
        export_data = {}
        
        for name, versions in self._prompts.items():
            export_data[name] = {}
            for version, config in versions.items():
                export_data[name][version] = {
                    "name": config.name,
                    "version": config.version,
                    "template": config.template,
                    "variables": config.variables,
                    "description": config.description,
                    "tags": config.tags,
                    "is_active": config.is_active
                }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)


# Global prompt manager instance
PROMPT_MANAGER = PromptManager()


