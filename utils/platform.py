"""
Cross-platform path utilities
"""

import sys
import os
from pathlib import Path


def get_pip_path(venv_path: Path) -> Path:
    """
    Get the path to pip executable in a virtual environment.
    Handles differences between Windows and Unix-like systems.
    
    Args:
        venv_path: Path to the virtual environment directory
        
    Returns:
        Path to the pip executable
    """
    if sys.platform == 'win32':
        return venv_path / 'Scripts' / 'pip.exe'
    else:
        return venv_path / 'bin' / 'pip'


def get_python_path(venv_path: Path) -> Path:
    """
    Get the path to python executable in a virtual environment.
    Handles differences between Windows and Unix-like systems.
    
    Args:
        venv_path: Path to the virtual environment directory
        
    Returns:
        Path to the python executable
    """
    if sys.platform == 'win32':
        return venv_path / 'Scripts' / 'python.exe'
    else:
        return venv_path / 'bin' / 'python'


def get_default_workspace() -> Path:
    """
    Get the default workspace directory based on the platform.
    
    Returns:
        Path to the default workspace directory
    """
    if sys.platform == 'win32':
        # Use LOCALAPPDATA on Windows, fallback to C:\
        base = os.environ.get('LOCALAPPDATA', 'C:\\')
        return Path(base) / 'github-trending-workspace'
    else:
        # Use home directory on Unix-like systems
        return Path.home() / '.github-trending-workspace'


def get_venv_bin_dir(venv_path: Path) -> Path:
    """
    Get the bin/Scripts directory in a virtual environment.
    
    Args:
        venv_path: Path to the virtual environment directory
        
    Returns:
        Path to the bin or Scripts directory
    """
    if sys.platform == 'win32':
        return venv_path / 'Scripts'
    else:
        return venv_path / 'bin'
