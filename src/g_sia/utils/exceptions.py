"""Custom exceptions for G-SIA."""


class G_SIAError(Exception):
    """Base exception for G-SIA."""
    pass


class PolicyError(G_SIAError):
    """Policy-related errors."""
    pass


class SQLError(G_SIAError):
    """SQL-related errors."""
    pass


class WorkflowError(G_SIAError):
    """Workflow-related errors."""
    pass


class ConfigurationError(G_SIAError):
    """Configuration-related errors."""
    pass


class CacheError(G_SIAError):
    """Cache-related errors."""
    pass



