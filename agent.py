#!/usr/bin/env python3
"""
GitHub Trending Agent - Automatically clone and test trending repositories
"""

import os
import json
import subprocess
import shutil
from pathlib import Path
from datetime import datetime

class GitHubTrendingAgent:
    def __init__(self, config_file="config.json"):
        # Load configuration
        self.config = self.load_config(config_file)
        self.workspace = Path(self.config.get("agent_settings", {}).get("workspace_directory", "C:\\github-trending-workspace"))
        self.workspace.mkdir(exist_ok=True)
        self.results_file = self.workspace / "test_results.json"
        self.results = self.load_results()
        self.max_repos = self.config.get("agent_settings", {}).get("max_repos_per_run", 2)
        self.timeout = self.config.get("agent_settings", {}).get("timeout_seconds", 300)
        self.project_types = self.config.get("project_types_to_process", {})
        
        # Check available tools
        self.available_tools = self.detect_available_tools()
        print(f"🔧 Available tools: {', '.join(self.available_tools) or 'Python only'}")
    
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
                subprocess.run(cmd, capture_output=True, timeout=10)
                tools.append(tool)
            except:
                pass
        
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
        repo_path = self.workspace / repo_name.replace('/', '_')
        
        # Skip if already tested
        if repo_name in self.results:
            print(f"⏭️  Skipping {repo_name} - already tested")
            return None
        
        # Remove if exists
        if repo_path.exists():
            shutil.rmtree(repo_path)
        
        print(f"📥 Cloning {repo_name}...")
        try:
            subprocess.run(['git', 'clone', repo_url, str(repo_path)], 
                         check=True, capture_output=True, timeout=300)
            return repo_path
        except Exception as e:
            print(f"❌ Failed to clone: {e}")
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
        print(f"🔧 Project type: {project_info['type']}")
        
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
                    print("⏭️  Skipping Docker - Docker not installed")
                    result['skipped'] = True
                    result['errors'].append("Docker not installed")
                    return result
                    
                print("🐳 Running with Docker...")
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
                    print("⏭️  Skipping Node.js - npm not installed")
                    result['skipped'] = True
                    result['errors'].append("npm not installed. Install Node.js from https://nodejs.org")
                    return result
                    
                print("📦 Installing Node.js dependencies...")
                proc = subprocess.run(['npm', 'install'], cwd=repo_path, 
                                    capture_output=True, text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                
                if proc.returncode == 0:
                    result['success'] = True
                    print("✅ Dependencies installed (skipping dev server start)")
            
            # Python setup (always available)
            elif project_info['type'] == 'python':
                print("🐍 Setting up Python environment...")
                subprocess.run(['python', '-m', 'venv', 'venv'], 
                             cwd=repo_path, timeout=self.timeout)
                
                if 'requirements.txt' in project_info['setup_files']:
                    pip_cmd = str(repo_path / 'venv' / 'Scripts' / 'pip.exe')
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
                    print("⏭️  Skipping Go - go not installed")
                    result['skipped'] = True
                    result['errors'].append("Go not installed. Install from https://go.dev")
                    return result
                    
                print("🔷 Building Go project...")
                proc = subprocess.run(['go', 'build'], cwd=repo_path,
                                    capture_output=True, text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Rust setup
            elif project_info['type'] == 'rust':
                if 'cargo' not in self.available_tools:
                    print("⏭️  Skipping Rust - cargo not installed")
                    result['skipped'] = True
                    result['errors'].append("Rust not installed. Install from https://rustup.rs")
                    return result
                    
                print("🦀 Building Rust project...")
                proc = subprocess.run(['cargo', 'build'], cwd=repo_path,
                                    capture_output=True, text=True, timeout=self.timeout)
                result['setup_output'] = proc.stdout + proc.stderr
                result['success'] = proc.returncode == 0
            
            # Unknown project type
            else:
                print("⏭️  Unknown project type - just cloned")
                result['success'] = True
                result['setup_output'] = "Repository cloned. No setup needed."
        
        except subprocess.TimeoutExpired:
            result['errors'].append("Command timed out")
            print("⏱️  Command timed out")
        except Exception as e:
            result['errors'].append(str(e))
            print(f"❌ Error: {e}")
        
        return result
    
    def process_repo(self, repo_data):
        """Process a single repository"""
        repo_name = repo_data['name']
        repo_url = repo_data['url']
        
        print(f"\n{'='*60}")
        print(f"Processing: {repo_name}")
        print(f"Description: {repo_data['description'][:80]}...")
        print(f"{'='*60}")
        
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
        print(f"📋 Detected files: {', '.join(project_info['setup_files'])}")
        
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
            print(f"✅ Successfully set up {repo_name}")
        else:
            print(f"⚠️  Setup completed with issues")
    
    def run(self, repos_file='trending_repos.json'):
        """Run the agent on all trending repos"""
        if not os.path.exists(repos_file):
            print(f"❌ File not found: {repos_file}")
            return
        
        with open(repos_file, 'r') as f:
            repos = json.load(f)
        
        # Filter out already processed repos
        new_repos = [r for r in repos if r['name'] not in self.results]
        
        if not new_repos:
            print("✅ All repos already processed! Run fetch_trending.py to get new repos.")
            return
        
        # Limit to max_repos
        repos_to_process = new_repos[:self.max_repos]
        
        print(f"🤖 GitHub Trending Agent Started")
        print(f"📊 Found {len(repos)} repos, {len(new_repos)} new, processing {len(repos_to_process)}")
        print(f"📁 Workspace: {self.workspace}")
        print(f"⚙️  Max repos per run: {self.max_repos}\n")
        
        processed = 0
        for repo in repos_to_process:
            try:
                self.process_repo(repo)
                processed += 1
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
        
        print(f"\n{'='*60}")
        print(f"🎉 Agent completed!")
        print(f"📊 Results saved to: {self.results_file}")
        self.print_summary()
    
    def print_summary(self):
        """Print summary of results"""
        total = len(self.results)
        success = sum(1 for r in self.results.values() if r['status'] == 'success')
        failed = total - success
        
        print(f"\n📈 Summary:")
        print(f"  Total processed: {total}")
        print(f"  ✅ Successful: {success}")
        print(f"  ❌ Failed: {failed}")

if __name__ == "__main__":
    agent = GitHubTrendingAgent()
    agent.run('trending_repos.json')
