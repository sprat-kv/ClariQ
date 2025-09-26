"""
Security configuration for G-SIA.

This module centralizes all security-related constants and configurations
to eliminate hardcoded security values across agents.
"""

from dataclasses import dataclass
from typing import List, Dict, Set
from enum import Enum


class RiskLevel(Enum):
    """Risk levels for compliance analysis."""
    LOW = "LOW"
    MEDIUM = "MEDIUM" 
    HIGH = "HIGH"


class PolicyVerdict(Enum):
    """Policy compliance verdicts."""
    ALLOW = "ALLOW"
    REWRITE = "REWRITE"
    BLOCK = "BLOCK"


@dataclass
class SecurityConfig:
    """Centralized security configuration."""
    
    # SQL Security
    FORBIDDEN_SQL_KEYWORDS: List[str] = None
    PII_FIELDS: List[str] = None
    REQUIRED_SQL_CLAUSES: List[str] = None
    
    # Query Rewriting
    REWRITE_STRATEGIES: Dict[str, str] = None
    PII_PATTERNS: Dict[str, List[str]] = None
    
    # Policy Analysis
    SUPPORTED_REGULATIONS: List[str] = None
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.7
    
    def __post_init__(self):
        """Initialize default values if not provided."""
        if self.FORBIDDEN_SQL_KEYWORDS is None:
            self.FORBIDDEN_SQL_KEYWORDS = [
                'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE',
                'GRANT', 'REVOKE', 'EXEC', 'EXECUTE', 'CALL', 'MERGE', 'UPSERT'
            ]
        
        if self.PII_FIELDS is None:
            self.PII_FIELDS = [
                'SSN', 'DRIVERS', 'PASSPORT', 'FIRST', 'LAST', 'MAIDEN',
                'ADDRESS', 'EMAIL', 'PHONE', 'BIRTHDATE', 'ZIP', 'CITY'
            ]
        
        if self.REQUIRED_SQL_CLAUSES is None:
            self.REQUIRED_SQL_CLAUSES = ['LIMIT']
        
        if self.REWRITE_STRATEGIES is None:
            self.REWRITE_STRATEGIES = {
                "remove_pii": "Remove or replace personally identifiable information",
                "add_aggregation": "Convert individual record requests to aggregated statistics", 
                "add_anonymization": "Add anonymization or de-identification requirements",
                "limit_scope": "Limit the scope of data access to compliant subsets",
                "add_consent_check": "Add requirements for explicit consent verification",
                "temporal_restriction": "Add time-based restrictions to limit data exposure"
            }
        
        if self.PII_PATTERNS is None:
            self.PII_PATTERNS = {
                "names": ["name", "first", "last", "full name", "patient name", "given name", "surname"],
                "identifiers": ["ssn", "social security", "id number", "patient id", "medical record number", "mrn"],
                "contact": ["address", "phone", "email", "contact information", "telephone", "mobile"],
                "demographics": ["date of birth", "birthdate", "age", "gender", "race", "ethnicity", "dob"]
            }
        
        if self.SUPPORTED_REGULATIONS is None:
            self.SUPPORTED_REGULATIONS = ["HIPAA", "GDPR", "CCPA"]
    
    def get_pii_patterns_for_category(self, category: str) -> List[str]:
        """Get PII patterns for a specific category."""
        return self.PII_PATTERNS.get(category, [])
    
    def is_pii_field(self, field_name: str) -> bool:
        """Check if a field name contains PII."""
        field_upper = field_name.upper()
        return any(pii_field in field_upper for pii_field in self.PII_FIELDS)
    
    def is_forbidden_sql_keyword(self, keyword: str) -> bool:
        """Check if a SQL keyword is forbidden."""
        return keyword.upper() in [k.upper() for k in self.FORBIDDEN_SQL_KEYWORDS]
    
    def get_rewrite_strategy_description(self, strategy: str) -> str:
        """Get description for a rewrite strategy."""
        return self.REWRITE_STRATEGIES.get(strategy, "Unknown strategy")


# Global security configuration instance
SECURITY_CONFIG = SecurityConfig()

