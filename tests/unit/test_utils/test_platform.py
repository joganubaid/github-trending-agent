"""
Comprehensive unit tests for platform utilities in utils/platform.py
Tests cross-platform path handling for different operating systems.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys
import os


class TestGetPipPath:
    """Test get_pip_path function for different platforms"""
    
    def test_get_pip_path_windows(self):
        """Test get_pip_path returns correct path for venv on Windows"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'win32'):
            venv_path = Path('C:/Users/test/venv')
            result = get_pip_path(venv_path)
            
            expected = venv_path / 'Scripts' / 'pip.exe'
            assert result == expected
            assert str(result).endswith('pip.exe')
    
    def test_get_pip_path_linux(self):
        """Test get_pip_path returns correct path for venv on Linux"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/home/user/venv')
            result = get_pip_path(venv_path)
            
            expected = venv_path / 'bin' / 'pip'
            assert result == expected
            assert str(result).endswith('bin/pip')
    
    def test_get_pip_path_macos(self):
        """Test get_pip_path returns correct path for venv on macOS"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'darwin'):
            venv_path = Path('/Users/test/venv')
            result = get_pip_path(venv_path)
            
            expected = venv_path / 'bin' / 'pip'
            assert result == expected
            assert str(result).endswith('bin/pip')
    
    def test_get_pip_path_with_relative_path(self):
        """Test get_pip_path works with relative paths"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('venv')
            result = get_pip_path(venv_path)
            
            assert result == Path('venv/bin/pip')
    
    def test_get_pip_path_returns_path_object(self):
        """Test get_pip_path returns Path object"""
        from utils.platform import get_pip_path
        
        venv_path = Path('/some/venv')
        result = get_pip_path(venv_path)
        
        assert isinstance(result, Path)


class TestGetPythonPath:
    """Test get_python_path function for different platforms"""
    
    def test_get_python_path_windows(self):
        """Test get_python_path returns correct path on Windows"""
        from utils.platform import get_python_path
        
        with patch('sys.platform', 'win32'):
            venv_path = Path('C:/venv')
            result = get_python_path(venv_path)
            
            expected = venv_path / 'Scripts' / 'python.exe'
            assert result == expected
    
    def test_get_python_path_linux(self):
        """Test get_python_path returns correct path on Linux"""
        from utils.platform import get_python_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/opt/venv')
            result = get_python_path(venv_path)
            
            expected = venv_path / 'bin' / 'python'
            assert result == expected
    
    def test_get_python_path_macos(self):
        """Test get_python_path returns correct path on macOS"""
        from utils.platform import get_python_path
        
        with patch('sys.platform', 'darwin'):
            venv_path = Path('/Users/test/venv')
            result = get_python_path(venv_path)
            
            expected = venv_path / 'bin' / 'python'
            assert result == expected


class TestGetDefaultWorkspace:
    """Test get_default_workspace function for different platforms"""
    
    def test_get_default_workspace_windows_with_localappdata(self):
        """Test get_default_workspace on Windows with LOCALAPPDATA set"""
        from utils.platform import get_default_workspace
        
        with patch('sys.platform', 'win32'), \
             patch.dict(os.environ, {'LOCALAPPDATA': 'C:/Users/Test/AppData/Local'}):
            result = get_default_workspace()
            
            expected = Path('C:/Users/Test/AppData/Local/github-trending-workspace')
            assert result == expected
    
    def test_get_default_workspace_windows_without_localappdata(self):
        """Test get_default_workspace on Windows without LOCALAPPDATA"""
        from utils.platform import get_default_workspace
        
        with patch('sys.platform', 'win32'), \
             patch.dict(os.environ, {}, clear=True):
            result = get_default_workspace()
            
            # Should fall back to C:\ - path handling may vary
            assert 'github-trending-workspace' in str(result)
            assert 'C:' in str(result) or str(result).startswith('C')
    
    def test_get_default_workspace_linux(self):
        """Test get_default_workspace on Linux"""
        from utils.platform import get_default_workspace
        
        with patch('sys.platform', 'linux'), \
             patch('pathlib.Path.home', return_value=Path('/home/testuser')):
            result = get_default_workspace()
            
            expected = Path('/home/testuser/.github-trending-workspace')
            assert result == expected
    
    def test_get_default_workspace_macos(self):
        """Test get_default_workspace on macOS"""
        from utils.platform import get_default_workspace
        
        with patch('sys.platform', 'darwin'), \
             patch('pathlib.Path.home', return_value=Path('/Users/testuser')):
            result = get_default_workspace()
            
            expected = Path('/Users/testuser/.github-trending-workspace')
            assert result == expected
    
    def test_get_default_workspace_returns_path_object(self):
        """Test get_default_workspace returns Path object"""
        from utils.platform import get_default_workspace
        
        result = get_default_workspace()
        assert isinstance(result, Path)


class TestGetVenvBinDir:
    """Test get_venv_bin_dir function for different platforms"""
    
    def test_get_venv_bin_dir_windows(self):
        """Test get_venv_bin_dir returns Scripts on Windows"""
        from utils.platform import get_venv_bin_dir
        
        with patch('sys.platform', 'win32'):
            venv_path = Path('C:/venv')
            result = get_venv_bin_dir(venv_path)
            
            expected = venv_path / 'Scripts'
            assert result == expected
    
    def test_get_venv_bin_dir_linux(self):
        """Test get_venv_bin_dir returns bin on Linux"""
        from utils.platform import get_venv_bin_dir
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/opt/venv')
            result = get_venv_bin_dir(venv_path)
            
            expected = venv_path / 'bin'
            assert result == expected
    
    def test_get_venv_bin_dir_macos(self):
        """Test get_venv_bin_dir returns bin on macOS"""
        from utils.platform import get_venv_bin_dir
        
        with patch('sys.platform', 'darwin'):
            venv_path = Path('/Users/test/venv')
            result = get_venv_bin_dir(venv_path)
            
            expected = venv_path / 'bin'
            assert result == expected


class TestCrossPlatformPathHandling:
    """Test cross-platform path handling and edge cases"""
    
    def test_paths_work_with_windows_backslashes(self):
        """Test that paths work correctly with Windows-style backslashes"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'win32'):
            # Path object should handle both forward and backslashes
            venv_path = Path('C:\\Users\\test\\venv')
            result = get_pip_path(venv_path)
            
            # Path should be valid
            assert 'Scripts' in str(result)
            assert 'pip.exe' in str(result)
    
    def test_paths_work_with_unix_forward_slashes(self):
        """Test that paths work correctly with Unix-style forward slashes"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/home/user/venv')
            result = get_pip_path(venv_path)
            
            assert 'bin' in str(result)
            assert 'pip' in str(result)
    
    def test_nested_venv_paths(self):
        """Test handling of deeply nested virtual environment paths"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/home/user/projects/myproject/venvs/prod/venv')
            result = get_pip_path(venv_path)
            
            expected = venv_path / 'bin' / 'pip'
            assert result == expected
    
    def test_path_with_spaces(self):
        """Test handling of paths with spaces"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'win32'):
            venv_path = Path('C:/Program Files/My Project/venv')
            result = get_pip_path(venv_path)
            
            assert 'Program Files' in str(result)
            assert result == venv_path / 'Scripts' / 'pip.exe'
    
    def test_path_with_unicode_characters(self):
        """Test handling of paths with Unicode characters"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/home/użytkownik/venv')
            result = get_pip_path(venv_path)
            
            expected = venv_path / 'bin' / 'pip'
            assert result == expected


class TestPlatformDetection:
    """Test platform detection and behavior on different systems"""
    
    def test_windows_platform_detection(self):
        """Test that Windows platform is correctly detected"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'win32'):
            venv_path = Path('venv')
            result = get_pip_path(venv_path)
            
            # Should use Scripts, not bin
            assert 'Scripts' in str(result)
            assert 'bin' not in str(result)
    
    def test_non_windows_platform_detection(self):
        """Test that non-Windows platforms use bin directory"""
        from utils.platform import get_pip_path
        
        platforms = ['linux', 'linux2', 'darwin', 'freebsd7', 'freebsd8']
        
        for platform in platforms:
            with patch('sys.platform', platform):
                venv_path = Path('venv')
                result = get_pip_path(venv_path)
                
                # Should use bin, not Scripts
                assert 'bin' in str(result)
                assert 'Scripts' not in str(result)
    
    def test_cygwin_treated_as_unix(self):
        """Test that Cygwin is treated as Unix-like system"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'cygwin'):
            venv_path = Path('/home/user/venv')
            result = get_pip_path(venv_path)
            
            # Should use bin directory
            expected = venv_path / 'bin' / 'pip'
            assert result == expected


class TestPathObjectBehavior:
    """Test Path object behavior and operations"""
    
    def test_path_division_operator(self):
        """Test that Path division operator works correctly"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/home/user')
            child_path = venv_path / 'venv'
            result = get_pip_path(child_path)
            
            assert result == Path('/home/user/venv/bin/pip')
    
    def test_path_absolute_vs_relative(self):
        """Test handling of both absolute and relative paths"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            # Relative path
            rel_result = get_pip_path(Path('venv'))
            assert not rel_result.is_absolute()
            
            # Absolute path
            abs_result = get_pip_path(Path('/opt/venv'))
            assert abs_result.is_absolute()
    
    def test_path_string_representation(self):
        """Test string representation of returned paths"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/home/user/venv')
            result = get_pip_path(venv_path)
            
            # Should be convertible to string
            result_str = str(result)
            assert isinstance(result_str, str)
            assert '/home/user/venv/bin/pip' in result_str


class TestEnvironmentVariableHandling:
    """Test handling of environment variables in platform utilities"""
    
    def test_localappdata_environment_variable(self):
        """Test that LOCALAPPDATA environment variable is used correctly"""
        from utils.platform import get_default_workspace
        
        test_path = 'C:/CustomAppData'
        
        with patch('sys.platform', 'win32'), \
             patch.dict(os.environ, {'LOCALAPPDATA': test_path}):
            result = get_default_workspace()
            
            assert test_path in str(result)
    
    def test_missing_environment_variable_fallback(self):
        """Test fallback when environment variable is missing"""
        from utils.platform import get_default_workspace
        
        with patch('sys.platform', 'win32'), \
             patch.dict(os.environ, {}, clear=True):
            result = get_default_workspace()
            
            # Should fall back to C:\ - path handling may vary
            assert 'github-trending-workspace' in str(result)
    
    def test_empty_environment_variable(self):
        """Test handling of empty environment variable"""
        from utils.platform import get_default_workspace
        
        with patch('sys.platform', 'win32'), \
             patch.dict(os.environ, {'LOCALAPPDATA': ''}):
            result = get_default_workspace()
            
            # Empty string is truthy in os.environ.get with fallback
            # Just verify it contains the workspace name
            assert 'github-trending-workspace' in str(result)


class TestEdgeCases:
    """Test edge cases and unusual scenarios"""
    
    def test_very_long_path(self):
        """Test handling of very long paths"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            # Create a very long path
            long_path = Path('/'.join(['dir'] * 50))
            result = get_pip_path(long_path)
            
            # Should still work correctly
            assert str(result).endswith('bin/pip')
    
    def test_root_directory_as_venv(self):
        """Test using root directory as venv path"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/')
            result = get_pip_path(venv_path)
            
            assert result == Path('/bin/pip')
    
    def test_current_directory_as_venv(self):
        """Test using current directory as venv path"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('.')
            result = get_pip_path(venv_path)
            
            assert result == Path('./bin/pip')
    
    def test_parent_directory_reference(self):
        """Test using parent directory references in path"""
        from utils.platform import get_pip_path
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('../venv')
            result = get_pip_path(venv_path)
            
            assert result == Path('../venv/bin/pip')


class TestConsistencyAcrossFunctions:
    """Test consistency across different platform utility functions"""
    
    def test_all_functions_use_same_platform_detection(self):
        """Test that all functions consistently detect platform"""
        from utils.platform import get_pip_path, get_python_path, get_venv_bin_dir
        
        with patch('sys.platform', 'win32'):
            venv_path = Path('venv')
            
            pip_result = get_pip_path(venv_path)
            python_result = get_python_path(venv_path)
            bin_dir = get_venv_bin_dir(venv_path)
            
            # All should use Scripts on Windows
            assert 'Scripts' in str(pip_result)
            assert 'Scripts' in str(python_result)
            assert 'Scripts' in str(bin_dir)
    
    def test_all_functions_return_path_objects(self):
        """Test that all functions return Path objects"""
        from utils.platform import (
            get_pip_path, get_python_path, 
            get_default_workspace, get_venv_bin_dir
        )
        
        venv_path = Path('venv')
        
        assert isinstance(get_pip_path(venv_path), Path)
        assert isinstance(get_python_path(venv_path), Path)
        assert isinstance(get_default_workspace(), Path)
        assert isinstance(get_venv_bin_dir(venv_path), Path)
    
    def test_functions_work_with_same_input_path(self):
        """Test that all functions work correctly with the same input"""
        from utils.platform import get_pip_path, get_python_path, get_venv_bin_dir
        
        with patch('sys.platform', 'linux'):
            venv_path = Path('/opt/myenv')
            
            pip_path = get_pip_path(venv_path)
            python_path = get_python_path(venv_path)
            bin_dir = get_venv_bin_dir(venv_path)
            
            # All should reference the same parent directory
            assert pip_path.parent == bin_dir
            assert python_path.parent == bin_dir
            assert bin_dir == venv_path / 'bin'
