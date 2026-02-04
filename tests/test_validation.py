"""
Unit tests for URL and input validation
"""

import unittest
from utils.validation import (
    validate_github_url,
    validate_repo_name,
    sanitize_path_component,
    validate_url
)


class TestValidation(unittest.TestCase):
    """Test validation functions"""
    
    def test_validate_github_url_valid(self):
        """Test valid GitHub URLs"""
        valid_urls = [
            'https://github.com/owner/repo',
            'https://github.com/owner/repo.git',
            'https://github.com/user-name/repo-name',
            'https://github.com/user_name/repo_name',
            'https://github.com/user123/repo456',
        ]
        for url in valid_urls:
            with self.subTest(url=url):
                self.assertTrue(validate_github_url(url))
    
    def test_validate_github_url_invalid(self):
        """Test invalid GitHub URLs"""
        invalid_urls = [
            'http://github.com/owner/repo',  # HTTP not HTTPS
            'https://gitlab.com/owner/repo',  # Not GitHub
            'https://github.com/owner',  # Missing repo
            'https://github.com/owner/repo/extra',  # Extra path
            'github.com/owner/repo',  # Missing protocol
            'https://github.com/../../../etc/passwd',  # Path traversal
            '',  # Empty
            'https://github.com/owner/repo with spaces',  # Spaces
        ]
        for url in invalid_urls:
            with self.subTest(url=url):
                self.assertFalse(validate_github_url(url))
    
    def test_validate_repo_name_valid(self):
        """Test valid repository names"""
        valid_names = [
            'owner/repo',
            'user-name/repo-name',
            'user_name/repo_name',
            'user123/repo456',
            'owner/repo.name',
        ]
        for name in valid_names:
            with self.subTest(name=name):
                self.assertTrue(validate_repo_name(name))
    
    def test_validate_repo_name_invalid(self):
        """Test invalid repository names"""
        invalid_names = [
            'owner',  # Missing slash
            'owner/',  # Missing repo
            '/repo',  # Missing owner
            'owner/repo/extra',  # Extra parts
            '',  # Empty
            'owner repo',  # Space
            'owner/../repo',  # Path traversal
        ]
        for name in invalid_names:
            with self.subTest(name=name):
                self.assertFalse(validate_repo_name(name))
    
    def test_sanitize_path_component(self):
        """Test path component sanitization"""
        test_cases = [
            ('owner/repo', 'owner_repo'),
            ('owner\\repo', 'owner_repo'),
            ('../../../etc/passwd', '______etc_passwd'),
            ('~/.ssh/id_rsa', '__.ssh_id_rsa'),
            ('normal-name', 'normal-name'),
            ('name_with_underscore', 'name_with_underscore'),
            ('.hidden', '_hidden'),
            ('', 'unknown'),
        ]
        for input_val, expected in test_cases:
            with self.subTest(input=input_val):
                self.assertEqual(sanitize_path_component(input_val), expected)
    
    def test_validate_url_valid(self):
        """Test valid URLs"""
        valid_urls = [
            'https://example.com',
            'http://example.com',
            'https://github.com/owner/repo',
            'https://api.github.com/repos/owner/repo',
        ]
        for url in valid_urls:
            with self.subTest(url=url):
                self.assertTrue(validate_url(url))
    
    def test_validate_url_invalid(self):
        """Test invalid URLs"""
        invalid_urls = [
            'ftp://example.com',  # Not HTTP(S)
            'javascript:alert(1)',  # JavaScript protocol
            '',  # Empty
            'not-a-url',  # Invalid format
        ]
        for url in invalid_urls:
            with self.subTest(url=url):
                self.assertFalse(validate_url(url))


if __name__ == '__main__':
    unittest.main()
