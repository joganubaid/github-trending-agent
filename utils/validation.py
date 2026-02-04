"""
URL and input validation utilities for security
"""

import re
from typing import Optional


def validate_github_url(url: str) -> bool:
    """
    Validate that a URL is a valid GitHub repository URL.
    
    Args:
        url: The URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not url:
        return False
    
    # Pattern: https://github.com/{owner}/{repo} or https://github.com/{owner}/{repo}.git
    pattern = r'^https://github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+(?:\.git)?$'
    return bool(re.match(pattern, url))


def validate_repo_name(repo_name: str) -> bool:
    """
    Validate that a repository name matches expected patterns.
    Allows alphanumeric characters, hyphens, underscores, and dots.
    Must be in format: owner/repo
    
    Args:
        repo_name: The repository name to validate (e.g., "owner/repo")
        
    Returns:
        True if valid, False otherwise
    """
    if not repo_name or '/' not in repo_name:
        return False
    
    parts = repo_name.split('/')
    if len(parts) != 2:
        return False
    
    owner, repo = parts
    
    # Validate owner and repo names separately
    name_pattern = r'^[a-zA-Z0-9_.-]+$'
    return bool(re.match(name_pattern, owner) and re.match(name_pattern, repo))


def sanitize_path_component(name: str) -> str:
    """
    Sanitize a string to be used as a safe path component.
    Removes/replaces characters that could cause path traversal attacks.
    
    Args:
        name: The name to sanitize
        
    Returns:
        Sanitized string safe for use as a path component
    """
    if not name:
        return "unknown"
    
    # Remove path separators and parent directory references
    sanitized = name.replace('/', '_').replace('\\', '_')
    sanitized = sanitized.replace('..', '_')
    sanitized = sanitized.replace('~', '_')
    
    # Remove any remaining potentially dangerous characters
    sanitized = re.sub(r'[^a-zA-Z0-9_.-]', '_', sanitized)
    
    # Ensure it doesn't start with a dot (hidden file)
    if sanitized.startswith('.'):
        sanitized = '_' + sanitized[1:]
    
    return sanitized or "unknown"


def validate_url(url: str) -> bool:
    """
    Validate that a URL has a safe format.
    
    Args:
        url: The URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not url:
        return False
    
    # Must start with http:// or https://
    if not url.startswith(('http://', 'https://')):
        return False
    
    # Basic URL pattern validation
    url_pattern = r'^https?://[a-zA-Z0-9.-]+(?:\.[a-zA-Z]{2,})?(?:/[a-zA-Z0-9._~:/?#[\]@!$&\'()*+,;=-]*)?$'
    return bool(re.match(url_pattern, url))
