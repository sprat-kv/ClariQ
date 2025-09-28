"""
Base agent class for G-SIA.

This module provides a common base class for all agents,
eliminating code duplication and standardizing interfaces.
"""

import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod
from dataclasses import dataclass

from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

from src.g_sia.config.agent_config import BaseAgentConfig
from src.g_sia.config.security_config import SecurityConfig, SECURITY_CONFIG


# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

# Load environment variables
load_dotenv()


@dataclass
class AgentResult:
    """Standardized result format for all agents."""
    
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    warnings: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Initialize empty lists if None."""
        if self.warnings is None:
            self.warnings = []
        if self.metadata is None:
            self.metadata = {}


class AgentError(Exception):
    """Base exception for agent-related errors."""
    
    def __init__(self, message: str, agent_name: str = "Unknown", error_code: str = "AGENT_ERROR"):
        self.message = message
        self.agent_name = agent_name
        self.error_code = error_code
        super().__init__(f"[{agent_name}] {message}")


class ConfigurationError(AgentError):
    """Exception raised for configuration-related errors."""
    
    def __init__(self, message: str, agent_name: str = "Unknown"):
        super().__init__(message, agent_name, "CONFIG_ERROR")


class ValidationError(AgentError):
    """Exception raised for validation errors."""
    
    def __init__(self, message: str, agent_name: str = "Unknown"):
        super().__init__(message, agent_name, "VALIDATION_ERROR")


class BaseAgent(ABC):
    """
    Base class for all G-SIA agents.
    
    Provides common functionality including:
    - Standardized initialization
    - Common logging setup
    - LLM initialization
    - Error handling
    - Result formatting
    """
    
    def __init__(self, config: BaseAgentConfig, agent_name: str = "BaseAgent"):
        """
        Initialize base agent.
        
        Args:
            config: Agent configuration
            agent_name: Name of the agent for logging
        """
        self.config = config
        self.agent_name = agent_name
        self.security_config = SECURITY_CONFIG
        
        # Setup logging
        self.logger = self._setup_logging()
        
        # Initialize LLM
        self.llm = self._initialize_llm()
        
        # Agent state
        self._is_initialized = False
        
        self.logger.info(f"{self.agent_name} initialized with model: {self.config.model}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup standardized logging for the agent."""
        logger = logging.getLogger(f"g_sia.{self.agent_name.lower()}")
        
        # Only configure if not already configured
        if not logger.handlers:
            logger.setLevel(getattr(logging, self.config.log_level.upper()))
            
            # Create console handler
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                f'%(asctime)s - {self.agent_name} - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _initialize_llm(self) -> ChatOpenAI:
        """Initialize the LLM with agent configuration."""
        try:
            llm_kwargs = {
                'model': self.config.model,
                'temperature': self.config.temperature
            }
            
            if self.config.max_tokens:
                llm_kwargs['max_tokens'] = self.config.max_tokens
            
            return ChatOpenAI(**llm_kwargs)
        
        except Exception as e:
            raise ConfigurationError(
                f"Failed to initialize LLM: {e}",
                self.agent_name
            )
    
    def is_ready(self) -> bool:
        """
        Check if the agent is ready for processing.
        
        Returns:
            True if agent is ready
        """
        return self._is_initialized
    
    def mark_initialized(self):
        """Mark the agent as initialized."""
        self._is_initialized = True
        self.logger.info(f"{self.agent_name} marked as initialized")
    
    def create_success_result(
        self, 
        data: Dict[str, Any], 
        warnings: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        """Create a standardized success result."""
        return AgentResult(
            success=True,
            data=data,
            warnings=warnings or [],
            metadata=metadata or {}
        )
    
    def create_error_result(
        self, 
        error: str, 
        warnings: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        """Create a standardized error result."""
        return AgentResult(
            success=False,
            error=error,
            warnings=warnings or [],
            metadata=metadata or {}
        )
    
    def validate_input(self, input_data: Any, input_name: str = "input") -> None:
        """
        Validate input data.
        
        Args:
            input_data: Data to validate
            input_name: Name of the input for error messages
            
        Raises:
            ValidationError: If validation fails
        """
        if input_data is None:
            raise ValidationError(f"{input_name} cannot be None", self.agent_name)
        
        if isinstance(input_data, str) and not input_data.strip():
            raise ValidationError(f"{input_name} cannot be empty", self.agent_name)
    
    def safe_execute(self, func, *args, **kwargs) -> AgentResult:
        """
        Safely execute a function with error handling.
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            AgentResult with success/error status
        """
        try:
            result = func(*args, **kwargs)
            return result if isinstance(result, AgentResult) else self.create_success_result(result)
        
        except ValidationError as e:
            self.logger.error(f"Validation error: {e}")
            return self.create_error_result(str(e))
        
        except ConfigurationError as e:
            self.logger.error(f"Configuration error: {e}")
            return self.create_error_result(str(e))
        
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            return self.create_error_result(f"Unexpected error: {str(e)}")
    
    @abstractmethod
    def process(self, input_data: Any) -> AgentResult:
        """
        Process input data. Must be implemented by subclasses.
        
        Args:
            input_data: Input data to process
            
        Returns:
            AgentResult with processing results
        """
        pass
    
    def get_agent_info(self) -> Dict[str, Any]:
        """Get information about the agent."""
        return {
            "agent_name": self.agent_name,
            "model": self.config.model,
            "temperature": self.config.temperature,
            "is_ready": self.is_ready(),
            "config_type": type(self.config).__name__
        }
