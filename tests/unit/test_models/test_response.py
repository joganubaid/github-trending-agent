"""
Unit tests for AgentResponse and ErrorCode models.
"""

import pytest
from datetime import datetime

from core.models.response import AgentResponse, ErrorCode, ResponseMetadata


class TestErrorCode:
    """Test ErrorCode enum."""
    
    def test_all_error_codes_exist(self):
        """Test that all required error codes exist."""
        required_codes = [
            'RATE_LIMITED',
            'NETWORK_ERROR',
            'TIMEOUT',
            'CLONE_FAILED',
            'BUILD_FAILED',
            'NOT_FOUND',
            'PERMISSION_DENIED',
            'INVALID_URL',
            'INVALID_INPUT',
            'INVALID_CONFIG',
            'ALREADY_EXISTS',
            'OPERATION_FAILED',
            'UNSUPPORTED_PROJECT_TYPE'
        ]
        
        for code in required_codes:
            assert hasattr(ErrorCode, code), f"Missing error code: {code}"
            assert ErrorCode[code].value == code
    
    def test_error_code_serialization(self):
        """Test that error codes serialize correctly."""
        for code in ErrorCode:
            assert isinstance(code.value, str)
            assert code.value == code.name


class TestResponseMetadata:
    """Test ResponseMetadata model."""
    
    def test_default_values(self):
        """Test default metadata values."""
        metadata = ResponseMetadata()
        
        assert metadata.timestamp is not None
        assert metadata.duration_ms is None
        assert metadata.version == "1.0.0"
        assert metadata.cache_hit is False
    
    def test_custom_values(self):
        """Test custom metadata values."""
        metadata = ResponseMetadata(
            duration_ms=123,
            version="2.0.0",
            cache_hit=True
        )
        
        assert metadata.duration_ms == 123
        assert metadata.version == "2.0.0"
        assert metadata.cache_hit is True
    
    def test_to_dict(self):
        """Test metadata to_dict conversion."""
        metadata = ResponseMetadata(duration_ms=456)
        result = metadata.to_dict()
        
        assert isinstance(result, dict)
        assert 'timestamp' in result
        assert result['duration_ms'] == 456
        assert result['version'] == "1.0.0"
        assert result['cache_hit'] is False


class TestAgentResponse:
    """Test AgentResponse model."""
    
    def test_ok_creates_success_response(self):
        """Test that AgentResponse.ok() creates a success response."""
        response = AgentResponse.ok(data={'key': 'value'})
        
        assert response.success is True
        assert response.error_code is None
        assert response.error_message is None
        assert response.data == {'key': 'value'}
        assert isinstance(response.metadata, ResponseMetadata)
    
    def test_ok_with_duration(self):
        """Test ok response with duration_ms."""
        response = AgentResponse.ok(data={'test': 'data'}, duration_ms=100)
        
        assert response.success is True
        assert response.metadata.duration_ms == 100
    
    def test_error_creates_error_response(self):
        """Test that AgentResponse.error() creates an error response."""
        response = AgentResponse.error(
            code=ErrorCode.NOT_FOUND,
            message='Resource not found'
        )
        
        assert response.success is False
        assert response.error_code == ErrorCode.NOT_FOUND
        assert response.error_message == 'Resource not found'
        assert response.data is None
    
    def test_error_with_duration(self):
        """Test error response with duration_ms."""
        response = AgentResponse.error(
            code=ErrorCode.TIMEOUT,
            message='Operation timed out',
            duration_ms=5000
        )
        
        assert response.success is False
        assert response.error_code == ErrorCode.TIMEOUT
        assert response.metadata.duration_ms == 5000
    
    def test_all_error_codes_work(self):
        """Test that all error codes can be used in responses."""
        for error_code in ErrorCode:
            response = AgentResponse.error(
                code=error_code,
                message=f"Test error: {error_code.value}"
            )
            
            assert response.success is False
            assert response.error_code == error_code
    
    def test_to_dict_success(self):
        """Test to_dict() produces valid JSON-serializable output for success."""
        response = AgentResponse.ok(
            data={'count': 5, 'items': ['a', 'b', 'c']},
            duration_ms=123
        )
        
        result = response.to_dict()
        
        assert isinstance(result, dict)
        assert result['success'] is True
        assert result['error'] is None
        assert result['data'] == {'count': 5, 'items': ['a', 'b', 'c']}
        assert 'metadata' in result
        assert result['metadata']['duration_ms'] == 123
    
    def test_to_dict_error(self):
        """Test to_dict() produces valid JSON-serializable output for error."""
        response = AgentResponse.error(
            code=ErrorCode.CLONE_FAILED,
            message='Failed to clone repository',
            duration_ms=50
        )
        
        result = response.to_dict()
        
        assert isinstance(result, dict)
        assert result['success'] is False
        assert result['error'] is not None
        assert result['error']['code'] == 'CLONE_FAILED'
        assert result['error']['message'] == 'Failed to clone repository'
        assert result['data'] is None
        assert result['metadata']['duration_ms'] == 50
    
    def test_metadata_includes_timestamp(self):
        """Test that metadata includes timestamp."""
        response = AgentResponse.ok(data={})
        
        result = response.to_dict()
        
        assert 'timestamp' in result['metadata']
        # Verify timestamp is a valid ISO format string
        timestamp = result['metadata']['timestamp']
        assert isinstance(timestamp, str)
        # Should be parseable as datetime
        datetime.fromisoformat(timestamp)
    
    def test_metadata_includes_duration_ms(self):
        """Test that metadata includes duration_ms when provided."""
        response = AgentResponse.ok(data={}, duration_ms=999)
        
        result = response.to_dict()
        
        assert result['metadata']['duration_ms'] == 999
    
    def test_complex_data_structure(self):
        """Test response with complex nested data structure."""
        complex_data = {
            'repos': [
                {'name': 'repo1', 'stars': 100},
                {'name': 'repo2', 'stars': 200}
            ],
            'metadata': {
                'total': 2,
                'language': 'Python'
            }
        }
        
        response = AgentResponse.ok(data=complex_data)
        result = response.to_dict()
        
        assert result['data'] == complex_data
        assert result['success'] is True
