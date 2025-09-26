"""
Prompt management for G-SIA.

This module provides centralized prompt templates and management
to eliminate hardcoded prompts in agent constructors.
"""

from .policy_prompts import (
    POLICY_ANALYSIS_PROMPT,
    POLICY_ANALYSIS_PROMPT_V2
)
from .query_rewriter_prompts import (
    QUERY_REWRITE_PROMPT,
    QUERY_REWRITE_PROMPT_V2
)
from .sql_prompts import (
    SQL_GENERATION_PROMPT,
    SQL_GENERATION_PROMPT_V2
)
from .prompt_manager import PromptManager

__all__ = [
    "POLICY_ANALYSIS_PROMPT",
    "POLICY_ANALYSIS_PROMPT_V2", 
    "QUERY_REWRITE_PROMPT",
    "QUERY_REWRITE_PROMPT_V2",
    "SQL_GENERATION_PROMPT",
    "SQL_GENERATION_PROMPT_V2",
    "PromptManager"
]

