#!/usr/bin/env python3
"""
GitHub Trending Agent - Automatically clone and test trending repositories
Supports both AI-friendly JSON and human-friendly Rich output
"""

import os
import json
import sys
import argparse
import subprocess
import shutil
import logging
from pathlib import Path
from datetime import datetime

from utils.validation import validate_github_url, validate_repo_name, sanitize_path_component
from utils.platform import get_pip_path, get_default_workspace

# Import new service layer
from core.models.config import AppConfig
from core.services.processor_service import ProcessorService
from core.services.trending_service import TrendingService
from core.services.storage_service import StorageService
from core.models.response import AgentResponse
from core.cli.rich_cli import RichCLI

class GitHubTrendingAgent:
    def __init__(self, config_file="config.json"):
        # Setup logging
        self._setup_logging()
        
        # Load configuration
        self.config = self.load_config(config_file)
        
        # Use cross-platform workspace path
        workspace_dir = self.config.get("agent_settings", {}).get("workspace_directory")
        if workspace_dir:
            self.workspace = Path(workspace_dir)
        else:
            self.workspace = get_default_workspace()
        
        self.workspace.mkdir(exist_ok=True)
        self.results_file = self.workspace / "test_results.json"
        self.results = self.load_results()
        self.max_repos = self.config.get("agent_settings", {}).get("max_repos_per_run", 2)
        self.timeout = self.config.get("agent_settings", {}).get("timeout_seconds", 300)
        self.project_types = self.config.get("project_types_to_process", {})
        
        # Check available tools
        self.available_tools = self.detect_available_tools()
        logging.info(f"🔧 Available tools: {', '.join(self.available_tools) or 'Python only'}")
    
    def _setup_logging(self):
        """Setup logging configuration"""
        log_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
        
        # Create logs directory
        log_dir = Path(__file__).parent / "logs"
        log_dir.mkdir(exist_ok=True)
        
        # Configure logging
        logging.basicConfig(
            level=getattr(logging, log_level, logging.INFO),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / 'agent.log'),
                logging.StreamHandler()
            ]
        )
    
    def load_config(self, config_file):
        """Load configuration from JSON file"""
        config_path = Path(__file__).parent / config_file
        if config_path.exists():
            with open(config_path, 'r') as f:
                return json.load(f)
        return {}
    
    def detect_available_tools(self):
        """Detect which build tools are available on the system"""
        tools = []
        tool_checks = {
            'npm': ['npm', '--version'],
            'docker': ['docker', '--version'],
            'cargo': ['cargo', '--version'],
            'go': ['go', 'version'],
        }
        
        for tool, cmd in tool_checks.items():
            try:
                subprocess.run(cmd, capture_output=True, timeout=10, check=False)
                tools.append(tool)
            except (subprocess.SubprocessError, FileNotFoundError, OSError) as e:
                logging.debug(f"Tool {tool} not available: {e}")
            except Exception as e:
                logging.warning(f"Unexpected error checking {tool}: {e}")
        
        return tools
        
    def load_results(self):
        """Load previous test results"""
        if self.results_file.exists():
            with open(self.results_file, 'r') as f:
                return json.load(f)
        return {}
    
    def save_results(self):
        """Save test results"""
        with open(self.results_file, 'w') as f:
            json.dump(self.results, f, indent=2)
    
    def clone_repo(self, repo_url, repo_name):
        """Clone a GitHub repository"""
        # Validate URL and repo name for security
        if not validate_github_url(repo_url):
            logging.error(f"❌ Invalid GitHub URL: {repo_url}")
            return None
        
        if not validate_repo_name(repo_name):
            logging.error(f"❌ Invalid repository name: {repo_name}")
            return None
        
        # Sanitize the repo name for safe path creation
        safe_name = sanitize_path_component(repo_name)
        repo_path = self.workspace / safe_name
        
        # Skip if already tested
        if repo_name in self.results:
            logging.info(f"⏭️  Skipping {repo_name} - already tested")
            return None
        
        # Remove if exists
        if repo_path.exists():
            shutil.rmtree(repo_path)
        
        logging.info(f"📥 Cloning {repo_name}...")
        try:
            subprocess.run(['git', 'clone', repo_url, str(repo_path)], 
                         check=True, capture_output=True, timeout=300)
            return repo_path
        except subprocess.TimeoutExpired:
            logging.error(f"❌ Clone timeout for {repo_name}")
            return None
        except subprocess.SubprocessError as e:
            logging.error(f"❌ Failed to clone {repo_name}: {e}")
            return None
        except Exception as e:
            logging.error(f"❌ Unexpected error cloning {repo_name}: {e}")
            return None
    
    def detect_project_type(self, repo_path):
        """Detect what type of project this is"""
        files = {f.name for f in repo_path.iterdir() if f.is_file()}
        
        project_info = {
            'type': 'unknown',
            'setup_files': [],
            'docker': False
        }
        
        # Check for Docker
        if 'Dockerfile' in files or 'docker-compose.yml' in files:
            project_info['docker'] = True
            project_info['type'] = 'docker'
        
        # Check for Node.js
        if 'package.json' in files:
            project_info['type'] = 'nodejs'
            project_info['setup_files'].append('package.json')
        
        # Check for Python
        if 'requirements.txt' in files or 'pyproject.toml' in files or 'setup.py' in files:
            if project_info['type'] == 'unknown':
                project_info['type'] = 'python'
            project_info['setup_files'].extend([f for f in ['requirements.txt', 'pyproject.toml', 'setup.py'] if f in files])
        
        # Check for Go
        if 'go.mod' in files:
            project_info['type'] = 'go'
            project_info['setup_files'].append('go.mod')
        
        # Check for Rust
        if 'Cargo.toml' in files:
            project_info['type'] = 'rust'
            project_info['setup_files'].append('Cargo.toml')
        
        return project_info
    
    def setup_and_run(self, repo_path, project_info):
        """Setup and run the project"""
        logging.info(f"🔧 Project type: {project_info['type']}")
        
        result = {
            'success': False,
            'setup_output': '',
            'run_output': '',
            'errors': [],
            'skipped': False
        }
        
        try:
            # Docker setup
            if project_info['docker']:
                if 'docker' not in self.available_tools:
                    logging.info("⏭️  Skipping Docker - Docker not installed")
                    result['skipped'] = True
                    result['errors'].append("Docker not installed")
                    return result
                    
                logging.info("🐳 Running with Docker...")
                if (repo_path / 'docker-compose.yml').exists():
                    cmd = ['docker-compose', 'up', '-d']
                else:
                    cmd = ['docker', 'build', '-t', 'test-repo', '.']
                
                proc = subprocess.run(cmd, cwd=repo_path, capture_output=True, 
                                    text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Node.js setup
            elif project_info['type'] == 'nodejs':
                if 'npm' not in self.available_tools:
                    logging.info("⏭️  Skipping Node.js - npm not installed")
                    result['skipped'] = True
                    result['errors'].append("npm not installed. Install Node.js from https://nodejs.org")
                    return result
                    
                logging.info("📦 Installing Node.js dependencies...")
                proc = subprocess.run(['npm', 'install'], cwd=repo_path, 
                                    capture_output=True, text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                
                if proc.returncode == 0:
                    result['success'] = True
                    logging.info("✅ Dependencies installed (skipping dev server start)")
            
            # Python setup (always available)
            elif project_info['type'] == 'python':
                logging.info("🐍 Setting up Python environment...")
                subprocess.run(['python', '-m', 'venv', 'venv'], 
                             cwd=repo_path, timeout=self.timeout)
                
                if 'requirements.txt' in project_info['setup_files']:
                    # Use cross-platform pip path
                    venv_path = repo_path / 'venv'
                    pip_cmd = str(get_pip_path(venv_path))
                    proc = subprocess.run([pip_cmd, 'install', '-r', 'requirements.txt'],
                                        cwd=repo_path, capture_output=True, 
                                        text=True, timeout=self.timeout)
                    result['setup_output'] = proc.stdout + proc.stderr
                    result['success'] = proc.returncode == 0
                else:
                    result['success'] = True
                    result['setup_output'] = "No requirements.txt found, venv created"
            
            # Go setup
            elif project_info['type'] == 'go':
                if 'go' not in self.available_tools:
                    logging.info("⏭️  Skipping Go - go not installed")
                    result['skipped'] = True
                    result['errors'].append("Go not installed. Install from https://go.dev")
                    return result
                    
                logging.info("🔷 Building Go project...")
                proc = subprocess.run(['go', 'build'], cwd=repo_path,
                                    capture_output=True, text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Rust setup
            elif project_info['type'] == 'rust':
                if 'cargo' not in self.available_tools:
                    logging.info("⏭️  Skipping Rust - cargo not installed")
                    result['skipped'] = True
                    result['errors'].append("Rust not installed. Install from https://rustup.rs")
                    return result
                    
                logging.info("🦀 Building Rust project...")
                proc = subprocess.run(['cargo', 'build'], cwd=repo_path,
                                    capture_output=True, text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Unknown project type
            else:
                logging.info("⏭️  Unknown project type - just cloned")
                result['success'] = True
                result['setup_output'] = "Repository cloned. No setup needed."
        
        except subprocess.TimeoutExpired:
            result['errors'].append("Command timed out")
            logging.warning("⏱️  Command timed out")
        except Exception as e:
            result['errors'].append(str(e))
            logging.error(f"❌ Error: {e}")
        
        return result
    
    def process_repo(self, repo_data):
        """Process a single repository"""
        repo_name = repo_data['name']
        repo_url = repo_data['url']
        
        logging.info(f"\n{'='*60}")
        logging.info(f"Processing: {repo_name}")
        logging.info(f"Description: {repo_data['description'][:80]}...")
        logging.info(f"{'='*60}")
        
        # Clone the repo
        repo_path = self.clone_repo(repo_url, repo_name)
        if not repo_path:
            self.results[repo_name] = {
                'status': 'clone_failed',
                'timestamp': datetime.now().isoformat()
            }
            self.save_results()
            return
        
        # Detect project type
        project_info = self.detect_project_type(repo_path)
        logging.info(f"📋 Detected files: {', '.join(project_info['setup_files'])}")
        
        # Setup and run
        test_result = self.setup_and_run(repo_path, project_info)
        
        # Save results
        self.results[repo_name] = {
            'status': 'success' if test_result['success'] else 'failed',
            'project_type': project_info['type'],
            'has_docker': project_info['docker'],
            'timestamp': datetime.now().isoformat(),
            'errors': test_result['errors'],
            'setup_output_preview': test_result['setup_output'][:500]
        }
        self.save_results()
        
        # Print summary
        if test_result['success']:
            logging.info(f"✅ Successfully set up {repo_name}")
        else:
            logging.warning(f"⚠️  Setup completed with issues")
    
    def run(self, repos_file='trending_repos.json'):
        """Run the agent on all trending repos"""
        if not os.path.exists(repos_file):
            logging.error(f"❌ File not found: {repos_file}")
            return
        
        with open(repos_file, 'r') as f:
            repos = json.load(f)
        
        # Filter out already processed repos
        new_repos = [r for r in repos if r['name'] not in self.results]
        
        if not new_repos:
            logging.info("✅ All repos already processed! Run fetch_trending.py to get new repos.")
            return
        
        # Limit to max_repos
        repos_to_process = new_repos[:self.max_repos]
        
        logging.info(f"🤖 GitHub Trending Agent Started")
        logging.info(f"📊 Found {len(repos)} repos, {len(new_repos)} new, processing {len(repos_to_process)}")
        logging.info(f"📁 Workspace: {self.workspace}")
        logging.info(f"⚙️  Max repos per run: {self.max_repos}\n")
        
        processed = 0
        for repo in repos_to_process:
            try:
                self.process_repo(repo)
                processed += 1
            except Exception as e:
                logging.error(f"❌ Unexpected error: {e}", exc_info=True)
        
        logging.info(f"\n{'='*60}")
        logging.info(f"🎉 Agent completed!")
        logging.info(f"📊 Results saved to: {self.results_file}")
        self.print_summary()
    
    def print_summary(self):
        """Print summary of results"""
        total = len(self.results)
        success = sum(1 for r in self.results.values() if r['status'] == 'success')
        failed = total - success
        
        logging.info(f"\n📈 Summary:")
        logging.info(f"  Total processed: {total}")
        logging.info(f"  ✅ Successful: {success}")
        logging.info(f"  ❌ Failed: {failed}")
    
    def process_trending_with_services(
        self, 
        language=None, 
        since='daily', 
        limit=None,
        keywords=None,
        output_format='pretty'
    ) -> AgentResponse:
        """
        Process trending repositories using the new service layer.
        
        Args:
            language: Programming language filter
            since: Time period (daily, weekly, monthly)
            limit: Maximum number of repositories to process
            keywords: Keywords to filter repositories
            output_format: Output format ('json' or 'pretty')
            
        Returns:
            AgentResponse with processing results
        """
        # Initialize processor service
        processor = ProcessorService(
            workspace=self.workspace,
            timeout=self.timeout
        )
        
        # Process trending repos
        response = processor.process_trending(
            language=language,
            since=since,
            limit=limit or self.max_repos,
            keywords=keywords,
            skip_existing=True
        )
        
        # Output based on format
        if output_format == 'json':
            print(json.dumps(response.to_dict(), indent=2))
        else:
            self._print_pretty_response(response)
        
        return response
    
    def _print_pretty_response(self, response: AgentResponse):
        """Print response in human-readable format."""
        if not response.success:
            logging.error(f"❌ Error: {response.error_message}")
            logging.error(f"   Code: {response.error_code.value if response.error_code else 'UNKNOWN'}")
            return
        
        data = response.data
        summary = data.get('summary', {})
        
        logging.info("\n" + "="*60)
        logging.info("🎉 Processing Complete!")
        logging.info("="*60)
        logging.info(f"📊 Summary:")
        logging.info(f"  Total fetched: {summary.get('total_fetched', 0)}")
        logging.info(f"  ✅ Successful: {summary.get('successful', 0)}")
        logging.info(f"  ❌ Build failed: {summary.get('build_failed', 0)}")
        logging.info(f"  ⏭️  Skipped: {summary.get('skipped', 0)}")
        logging.info(f"  ❗ Failed: {summary.get('failed', 0)}")
        logging.info(f"⏱️  Duration: {response.metadata.duration_ms}ms")
        logging.info("="*60)

def main():
    """Main entry point with CLI argument support."""
    parser = argparse.ArgumentParser(
        description='🔥 GitHub Trending Agent - Discover and test trending repositories'
    )
    
    # Global options (before subcommands)
    parser.add_argument('--format', '-f', default='pretty', choices=['json', 'pretty'],
                       help='Output format (json for AI, pretty for humans)')
    parser.add_argument('--config', '-c', default='config.json', help='Config file path')
    parser.add_argument('--legacy', action='store_true', help='Use legacy processing method (deprecated)')
    parser.add_argument('--repos-file', default='trending_repos.json',
                       help='JSON file with repositories (legacy mode)')
    
    # Subcommands
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Trending command
    trending_parser = subparsers.add_parser('trending', help='Fetch trending repositories')
    trending_parser.add_argument('--language', '-l', help='Filter by language')
    trending_parser.add_argument('--since', '-s', default='daily', choices=['daily', 'weekly', 'monthly'])
    trending_parser.add_argument('--limit', '-n', type=int, default=10)
    
    # Process command
    process_parser = subparsers.add_parser('process', help='Fetch and process trending repos')
    process_parser.add_argument('--language', '-l', help='Filter by language')
    process_parser.add_argument('--since', '-s', default='daily', choices=['daily', 'weekly', 'monthly'])
    process_parser.add_argument('--limit', '-n', type=int, default=3)
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show statistics')
    
    # Search command
    search_parser = subparsers.add_parser('search', help='Search repositories')
    search_parser.add_argument('query', help='Search query')
    search_parser.add_argument('--limit', '-n', type=int, default=20)
    
    # History command
    history_parser = subparsers.add_parser('history', help='Show processing history for a repo')
    history_parser.add_argument('repo', help='Repository name (owner/repo)')
    
    # Legacy command (backward compatibility)
    legacy_parser = subparsers.add_parser('run', help='Run legacy mode')
    legacy_parser.add_argument('--repos-file', default='trending_repos.json', 
                               help='JSON file with repositories to process')
    
    args = parser.parse_args()
    
    # Initialize agent
    agent = GitHubTrendingAgent(config_file=args.config)
    
    # Initialize CLI and services
    cli = RichCLI()
    storage = StorageService()
    
    # Handle backward compatibility
    if args.legacy or (args.command is None and len(sys.argv) == 1):
        # Legacy mode - process from repos file
        agent.run(args.repos_file)
        return
    
    # Show banner for pretty mode
    if args.format == 'pretty':
        cli.print_banner()
    
    # Handle commands
    if args.command == 'trending':
        # Get keywords from config
        keywords = agent.config.get('trending_settings', {}).get('keywords', [])
        
        # Create trending service
        trending_service = TrendingService(language=args.language, since=args.since)
        response = trending_service.fetch(keywords=keywords, limit=args.limit)
        
        if response.success:
            # Save to database
            repos = response.data['repos']
            storage.save_trending_repos(repos, period=args.since)
            
            if args.format == 'json':
                print(json.dumps(response.to_dict(), indent=2))
            else:
                cli.print_trending_table(repos)
        else:
            if args.format == 'json':
                print(json.dumps(response.to_dict(), indent=2))
            else:
                cli.print_error(response.error_message, 
                              response.error_code.value if response.error_code else None)
    
    elif args.command == 'process':
        # Get keywords from config
        keywords = agent.config.get('trending_settings', {}).get('keywords', [])
        
        # Initialize processor service
        processor = ProcessorService(workspace=agent.workspace, timeout=agent.timeout)
        
        if args.format == 'pretty':
            with cli.create_progress() as progress:
                task = progress.add_task("Processing trending repos...", total=None)
                response = processor.process_trending(
                    language=args.language,
                    since=args.since,
                    limit=args.limit,
                    keywords=keywords
                )
                progress.update(task, completed=True)
        else:
            response = processor.process_trending(
                language=args.language,
                since=args.since,
                limit=args.limit,
                keywords=keywords
            )
        
        # Save to database
        if response.success:
            data = response.data
            # Save trending repos
            if data.get('processed'):
                for repo in data['processed']:
                    # Save processing result
                    storage.save_processing_result(
                        repo_name=repo.get('name'),
                        status=repo.get('state'),
                        project_type=repo.get('project_type'),
                        has_docker=repo.get('has_docker', False),
                        setup_output=repo.get('setup_output', ''),
                        errors=repo.get('errors', [])
                    )
        
        if args.format == 'json':
            print(json.dumps(response.to_dict(), indent=2))
        else:
            if response.success:
                cli.print_processing_results(response.data)
            else:
                cli.print_error(response.error_message)
    
    elif args.command == 'stats':
        response = storage.get_statistics()
        
        if args.format == 'json':
            print(json.dumps(response.to_dict(), indent=2))
        else:
            if response.success:
                cli.print_statistics(response.data)
            else:
                cli.print_error(response.error_message)
    
    elif args.command == 'search':
        response = storage.search(args.query, args.limit)
        
        if args.format == 'json':
            print(json.dumps(response.to_dict(), indent=2))
        else:
            if response.success:
                repos = response.data['repos']
                if repos:
                    cli.print_trending_table(repos, title=f"🔍 Search Results for '{args.query}'")
                else:
                    cli.print_warning(f"No results found for '{args.query}'")
            else:
                cli.print_error(response.error_message)
    
    elif args.command == 'history':
        from core.storage.repository import RepositoryStore
        store = RepositoryStore()
        history = store.get_processing_history(args.repo)
        
        if args.format == 'json':
            print(json.dumps(history, indent=2))
        else:
            if history:
                cli.print_state_history(history)
            else:
                cli.print_warning(f"No history found for '{args.repo}'")
    
    elif args.command == 'run':
        # Legacy mode
        agent.run(args.repos_file)
    
    else:
        # No command provided - show help
        parser.print_help()

if __name__ == "__main__":
    main()
