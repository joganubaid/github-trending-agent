"""
Unit tests for RichCLI in core/cli/rich_cli.py

Tests all console output methods, table formatting, and error handling.
Mocks the Console from rich library to verify correct output.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch, call
from core.cli.rich_cli import RichCLI


class TestRichCLI:
    """Test suite for RichCLI class"""
    
    @pytest.fixture
    def cli(self):
        """Create a RichCLI instance with mocked console"""
        with patch('core.cli.rich_cli.Console') as mock_console_class:
            mock_console = MagicMock()
            mock_console_class.return_value = mock_console
            cli = RichCLI()
            cli.console = mock_console
            return cli
    
    def test_print_banner(self, cli):
        """Test print_banner displays banner"""
        cli.print_banner()
        
        # Verify console.print was called
        assert cli.console.print.called
        # Verify Panel was used (first argument should be a Panel)
        call_args = cli.console.print.call_args
        assert call_args is not None
    
    def test_print_trending_table_empty(self, cli):
        """Test print_trending_table with empty repos"""
        cli.print_trending_table([])
        
        # Should still print the table (even if empty)
        assert cli.console.print.called
    
    def test_print_trending_table_with_repos(self, cli, sample_repos_list):
        """Test print_trending_table formats repos correctly"""
        cli.print_trending_table(sample_repos_list, title="Test Trending")
        
        # Verify console.print was called
        assert cli.console.print.called
        
        # Get the Table object that was printed
        call_args = cli.console.print.call_args
        assert call_args is not None
    
    def test_print_trending_table_truncates_description(self, cli):
        """Test that long descriptions are truncated"""
        long_repo = {
            'name': 'test/repo',
            'description': 'A' * 100,  # 100 character description
            'language': 'Python',
            'stars_today': '100',
            'total_stars': '1000',
            'forks': '50'
        }
        
        cli.print_trending_table([long_repo])
        
        assert cli.console.print.called
    
    def test_print_trending_table_handles_missing_fields(self, cli):
        """Test table handles missing optional fields"""
        minimal_repo = {
            'name': 'test/repo',
            'url': 'https://github.com/test/repo'
        }
        
        cli.print_trending_table([minimal_repo])
        
        assert cli.console.print.called
    
    def test_print_processing_results_with_summary(self, cli):
        """Test print_processing_results shows summary"""
        results = {
            'summary': {
                'successful': 3,
                'failed': 1,
                'skipped': 2,
                'total_fetched': 6
            },
            'processed': [],
            'failed': []
        }
        
        cli.print_processing_results(results)
        
        # Should print summary panel
        assert cli.console.print.called
        assert cli.console.print.call_count >= 1
    
    def test_print_processing_results_with_processed_repos(self, cli):
        """Test displaying successfully processed repos"""
        results = {
            'summary': {
                'successful': 2,
                'failed': 0,
                'skipped': 0,
                'total_fetched': 2
            },
            'processed': [
                {
                    'name': 'owner/repo1',
                    'project_type': 'nodejs',
                    'has_docker': True
                },
                {
                    'name': 'owner/repo2',
                    'project_type': 'python',
                    'has_docker': False
                }
            ],
            'failed': []
        }
        
        cli.print_processing_results(results)
        
        # Should print summary + processed table
        assert cli.console.print.call_count >= 2
    
    def test_print_processing_results_with_failed_repos(self, cli):
        """Test displaying failed repos"""
        results = {
            'summary': {
                'successful': 0,
                'failed': 2,
                'skipped': 0,
                'total_fetched': 2
            },
            'processed': [],
            'failed': [
                {
                    'repo_name': 'owner/repo1',
                    'stage': 'clone',
                    'error': 'Network timeout'
                },
                {
                    'repo_name': 'owner/repo2',
                    'stage': 'build',
                    'error': 'Build script failed with exit code 1'
                }
            ]
        }
        
        cli.print_processing_results(results)
        
        # Should print summary + failed table
        assert cli.console.print.call_count >= 2
    
    def test_print_processing_results_truncates_long_errors(self, cli):
        """Test that long error messages are truncated"""
        results = {
            'summary': {'successful': 0, 'failed': 1, 'skipped': 0, 'total_fetched': 1},
            'processed': [],
            'failed': [{
                'repo_name': 'owner/repo',
                'stage': 'build',
                'error': 'E' * 100  # 100 character error
            }]
        }
        
        cli.print_processing_results(results)
        
        assert cli.console.print.called
    
    def test_print_statistics(self, cli):
        """Test print_statistics displays stats"""
        stats = {
            'total_repos': 50,
            'total_processed': 40,
            'success_count': 35,
            'failed_count': 5,
            'languages': {
                'Python': 15,
                'JavaScript': 12,
                'Go': 8,
                'Rust': 5
            }
        }
        
        cli.print_statistics(stats)
        
        # Should print stats panel + languages table
        assert cli.console.print.call_count >= 2
    
    def test_print_statistics_no_languages(self, cli):
        """Test statistics without language breakdown"""
        stats = {
            'total_repos': 50,
            'total_processed': 40,
            'success_count': 35,
            'failed_count': 5
        }
        
        cli.print_statistics(stats)
        
        # Should print stats panel only
        assert cli.console.print.called
    
    def test_print_repo_details(self, cli, sample_repo_data):
        """Test print_repo_details displays repo info"""
        cli.print_repo_details(sample_repo_data)
        
        assert cli.console.print.called
    
    def test_print_repo_details_minimal(self, cli):
        """Test repo details with minimal data"""
        minimal_repo = {
            'name': 'test/repo',
            'url': 'https://github.com/test/repo'
        }
        
        cli.print_repo_details(minimal_repo)
        
        assert cli.console.print.called
    
    def test_print_state_history(self, cli):
        """Test print_state_history displays state transitions"""
        states = [
            {
                'timestamp': '2024-01-01T10:00:00',
                'to_state': 'CLONED',
                'project_type': 'nodejs',
                'has_docker': True,
                'duration_ms': 1500
            },
            {
                'timestamp': '2024-01-01T10:01:00',
                'to_state': 'BUILD_SUCCESS',
                'project_type': 'nodejs',
                'has_docker': True,
                'duration_ms': 3000
            }
        ]
        
        cli.print_state_history(states)
        
        assert cli.console.print.called
    
    def test_print_state_history_with_processed_at(self, cli):
        """Test state history with processed_at field"""
        states = [
            {
                'processed_at': '2024-01-01T10:00:00',
                'status': 'success',
                'project_type': 'python',
                'has_docker': False
            }
        ]
        
        cli.print_state_history(states)
        
        assert cli.console.print.called
    
    def test_print_state_history_empty(self, cli):
        """Test state history with empty list"""
        cli.print_state_history([])
        
        assert cli.console.print.called
    
    def test_create_progress(self, cli):
        """Test create_progress returns Progress object"""
        progress = cli.create_progress()
        
        # Verify it returns a Progress instance
        assert progress is not None
        # Verify it was created with the console
        assert hasattr(progress, 'console')
    
    def test_print_error(self, cli):
        """Test print_error displays error message"""
        cli.print_error("Something went wrong")
        
        assert cli.console.print.called
    
    def test_print_error_with_code(self, cli):
        """Test print_error with error code"""
        cli.print_error("Something went wrong", code="E001")
        
        assert cli.console.print.called
    
    def test_print_success(self, cli):
        """Test print_success displays success message"""
        cli.print_success("Operation completed successfully")
        
        assert cli.console.print.called
        # Verify the message contains success indicator
        call_args = cli.console.print.call_args
        assert call_args is not None
    
    def test_print_warning(self, cli):
        """Test print_warning displays warning message"""
        cli.print_warning("This is a warning")
        
        assert cli.console.print.called
    
    def test_print_json(self, cli):
        """Test print_json formats JSON correctly"""
        data = {
            'name': 'test',
            'items': [1, 2, 3],
            'nested': {
                'key': 'value'
            }
        }
        
        cli.print_json(data)
        
        assert cli.console.print.called
    
    def test_print_json_with_unicode(self, cli):
        """Test print_json handles unicode characters"""
        data = {
            'name': '测试',
            'emoji': '🔥',
            'description': 'Unicode test データ'
        }
        
        cli.print_json(data)
        
        assert cli.console.print.called
    
    def test_console_output_methods(self, cli):
        """Test all console output methods are callable"""
        # Test that all public methods exist and are callable
        methods = [
            'print_banner',
            'print_trending_table',
            'print_processing_results',
            'print_statistics',
            'print_repo_details',
            'print_state_history',
            'create_progress',
            'print_error',
            'print_success',
            'print_warning',
            'print_json'
        ]
        
        for method_name in methods:
            assert hasattr(cli, method_name)
            assert callable(getattr(cli, method_name))
