"""
Structured response format for AI-friendly outputs.
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime
from typing import Any, Optional, Dict


class ErrorCode(Enum):
    """Standardized error codes for AI agents to understand."""
    
    RATE_LIMITED = "RATE_LIMITED"
    NETWORK_ERROR = "NETWORK_ERROR"
    TIMEOUT = "TIMEOUT"
    CLONE_FAILED = "CLONE_FAILED"
    BUILD_FAILED = "BUILD_FAILED"
    NOT_FOUND = "NOT_FOUND"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    INVALID_URL = "INVALID_URL"
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_CONFIG = "INVALID_CONFIG"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    OPERATION_FAILED = "OPERATION_FAILED"
    UNSUPPORTED_PROJECT_TYPE = "UNSUPPORTED_PROJECT_TYPE"


@dataclass
class ResponseMetadata:
    """Metadata about the response."""
    
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    duration_ms: Optional[int] = None
    version: str = "1.0.0"
    cache_hit: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class AgentResponse:
    """
    Standardized response format for all agent operations.
    
    This provides a consistent, AI-friendly structure for all responses.
    """
    
    success: bool
    error_code: Optional[ErrorCode] = None
    error_message: Optional[str] = None
    data: Any = None
    metadata: ResponseMetadata = field(default_factory=ResponseMetadata)
    
    @classmethod
    def ok(cls, data: Any = None, **kwargs) -> 'AgentResponse':
        """
        Create a successful response.
        
        Args:
            data: The response data
            **kwargs: Additional metadata fields
            
        Returns:
            AgentResponse instance
        """
        metadata = ResponseMetadata(**kwargs)
        return cls(
            success=True,
            data=data,
            metadata=metadata
        )
    
    @classmethod
    def error(cls, code: ErrorCode, message: str, **kwargs) -> 'AgentResponse':
        """
        Create an error response.
        
        Args:
            code: The error code
            message: Human-readable error message
            **kwargs: Additional metadata fields
            
        Returns:
            AgentResponse instance
        """
        metadata = ResponseMetadata(**kwargs)
        return cls(
            success=False,
            error_code=code,
            error_message=message,
            metadata=metadata
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert response to JSON-serializable dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            'success': self.success,
            'error': {
                'code': self.error_code.value if self.error_code else None,
                'message': self.error_message
            } if not self.success else None,
            'data': self.data,
            'metadata': self.metadata.to_dict()
        }
