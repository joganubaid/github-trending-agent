"""
Runner Service - Auto-detect and run cloned projects
Starts dev servers and returns preview URLs
"""

import subprocess
import json
import time
import socket
import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

DATA_DIR = Path(__file__).parent.parent.parent / "data"
WORKSPACE = Path("C:/github-trending-workspace")

# Project type configurations
PROJECT_CONFIGS = {
    "nodejs": {
        "detect_files": ["package.json"],
        "install_commands": [
            ["npm", "install"],
            ["yarn", "install"],
            ["pnpm", "install"]
        ],
        "run_commands": [
            ["npm", "run", "dev"],
            ["npm", "start"],
            ["yarn", "dev"],
            ["pnpm", "dev"]
        ],
        "default_ports": [3000, 5173, 8080, 4000],
        "env_vars": {"NODE_ENV": "development"}
    },
    "python-fastapi": {
        "detect_files": ["requirements.txt", "main.py"],
        "detect_content": {"requirements.txt": ["fastapi", "uvicorn"]},
        "install_commands": [
            ["pip", "install", "-r", "requirements.txt"]
        ],
        "run_commands": [
            ["uvicorn", "main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"],
            ["python", "-m", "uvicorn", "main:app", "--reload"]
        ],
        "default_ports": [8000],
        "env_vars": {}
    },
    "python-flask": {
        "detect_files": ["requirements.txt", "app.py"],
        "detect_content": {"requirements.txt": ["flask"]},
        "install_commands": [
            ["pip", "install", "-r", "requirements.txt"]
        ],
        "run_commands": [
            ["flask", "run", "--host=0.0.0.0"],
            ["python", "app.py"]
        ],
        "default_ports": [5000],
        "env_vars": {"FLASK_ENV": "development", "FLASK_DEBUG": "1"}
    },
    "python-streamlit": {
        "detect_files": ["requirements.txt"],
        "detect_content": {"requirements.txt": ["streamlit"]},
        "install_commands": [
            ["pip", "install", "-r", "requirements.txt"]
        ],
        "run_commands": [
            ["streamlit", "run", "app.py"],
            ["streamlit", "run", "main.py"]
        ],
        "default_ports": [8501],
        "env_vars": {}
    },
    "python-gradio": {
        "detect_files": ["requirements.txt"],
        "detect_content": {"requirements.txt": ["gradio"]},
        "install_commands": [
            ["pip", "install", "-r", "requirements.txt"]
        ],
        "run_commands": [
            ["python", "app.py"],
            ["python", "main.py"]
        ],
        "default_ports": [7860],
        "env_vars": {}
    },
    "docker": {
        "detect_files": ["docker-compose.yml", "docker-compose.yaml", "Dockerfile"],
        "install_commands": [],
        "run_commands": [
            ["docker-compose", "up", "-d"],
            ["docker", "compose", "up", "-d"]
        ],
        "default_ports": [3000, 8000, 8080, 80],
        "env_vars": {}
    },
    "go": {
        "detect_files": ["go.mod"],
        "install_commands": [
            ["go", "mod", "download"]
        ],
        "run_commands": [
            ["go", "run", "."],
            ["go", "run", "main.go"]
        ],
        "default_ports": [8080],
        "env_vars": {}
    },
    "rust": {
        "detect_files": ["Cargo.toml"],
        "install_commands": [
            ["cargo", "build"]
        ],
        "run_commands": [
            ["cargo", "run"]
        ],
        "default_ports": [8080],
        "env_vars": {}
    }
}


class RunnerService:
    def __init__(self, workspace: Path = None):
        self.workspace = workspace or WORKSPACE
        self.running_processes: Dict[str, Dict[str, Any]] = {}
        self._load_state()
    
    def _load_state(self):
        """Load running processes state"""
        try:
            with open(DATA_DIR / "running.json", 'r') as f:
                self.running_processes = json.load(f)
        except:
            self.running_processes = {}
    
    def _save_state(self):
        """Save running processes state"""
        DATA_DIR.mkdir(exist_ok=True)
        with open(DATA_DIR / "running.json", 'w') as f:
            json.dump(self.running_processes, f, indent=2, default=str)
    
    def detect_project_type(self, repo_path: Path) -> Optional[str]:
        """Detect the project type based on files present"""
        
        # Check for Docker first (highest priority)
        if (repo_path / "docker-compose.yml").exists() or \
           (repo_path / "docker-compose.yaml").exists():
            return "docker"
        
        # Check for Node.js
        if (repo_path / "package.json").exists():
            return "nodejs"
        
        # Check for Python projects with specific frameworks
        if (repo_path / "requirements.txt").exists():
            try:
                req_content = (repo_path / "requirements.txt").read_text().lower()
                
                if "streamlit" in req_content:
                    return "python-streamlit"
                if "gradio" in req_content:
                    return "python-gradio"
                if "fastapi" in req_content or "uvicorn" in req_content:
                    return "python-fastapi"
                if "flask" in req_content:
                    return "python-flask"
                
                # Generic Python
                return "python-generic"
            except:
                pass
        
        # Check for Go
        if (repo_path / "go.mod").exists():
            return "go"
        
        # Check for Rust
        if (repo_path / "Cargo.toml").exists():
            return "rust"
        
        return None
    
    def find_available_port(self, default_ports: list) -> int:
        """Find an available port from the list"""
        for port in default_ports:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(1)
                result = sock.connect_ex(('127.0.0.1', port))
                sock.close()
                if result != 0:  # Port is available
                    return port
            except:
                pass
        
        # Find any available port
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(('', 0))
        port = sock.getsockname()[1]
        sock.close()
        return port
    
    def install_dependencies(self, repo_path: Path, project_type: str) -> Dict[str, Any]:
        """Install project dependencies"""
        config = PROJECT_CONFIGS.get(project_type)
        if not config:
            return {"status": "skipped", "message": "Unknown project type"}
        
        for cmd in config.get("install_commands", []):
            try:
                # Check if command exists
                if not self._command_exists(cmd[0]):
                    continue
                
                result = subprocess.run(
                    cmd,
                    cwd=str(repo_path),
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minutes timeout
                )
                
                if result.returncode == 0:
                    return {
                        "status": "success",
                        "command": " ".join(cmd),
                        "output": result.stdout[:500]
                    }
            except subprocess.TimeoutExpired:
                return {"status": "timeout", "command": " ".join(cmd)}
            except Exception as e:
                continue
        
        return {"status": "skipped", "message": "No suitable install command found"}
    
    def _command_exists(self, cmd: str) -> bool:
        """Check if a command exists in PATH"""
        try:
            result = subprocess.run(
                ["where" if os.name == 'nt' else "which", cmd],
                capture_output=True
            )
            return result.returncode == 0
        except:
            return False
    
    def run_project(self, repo_name: str, auto_install: bool = True) -> Dict[str, Any]:
        """
        Run a cloned project and return the preview URL
        
        Returns:
            {
                "status": "running" | "failed" | "already_running",
                "preview_url": "http://localhost:3000",
                "project_type": "nodejs",
                "port": 3000,
                "pid": 12345
            }
        """
        # Get repo path
        safe_name = repo_name.replace('/', '_')
        repo_path = self.workspace / safe_name
        
        if not repo_path.exists():
            return {
                "status": "not_found",
                "error": f"Repository not cloned. Clone it first: {repo_name}",
                "repo_name": repo_name
            }
        
        # Check if already running
        if repo_name in self.running_processes:
            proc_info = self.running_processes[repo_name]
            return {
                "status": "already_running",
                "preview_url": proc_info.get("preview_url"),
                "port": proc_info.get("port"),
                "project_type": proc_info.get("project_type"),
                "started_at": proc_info.get("started_at")
            }
        
        # Detect project type
        project_type = self.detect_project_type(repo_path)
        if not project_type:
            return {
                "status": "unsupported",
                "error": "Could not detect project type",
                "repo_name": repo_name,
                "path": str(repo_path)
            }
        
        config = PROJECT_CONFIGS.get(project_type)
        if not config:
            return {
                "status": "unsupported",
                "error": f"No run configuration for {project_type}",
                "project_type": project_type
            }
        
        # Install dependencies first
        if auto_install and config.get("install_commands"):
            install_result = self.install_dependencies(repo_path, project_type)
            if install_result["status"] == "timeout":
                return {
                    "status": "install_failed",
                    "error": "Dependency installation timed out",
                    "project_type": project_type
                }
        
        # Find available port
        port = self.find_available_port(config.get("default_ports", [3000]))
        
        # Try each run command
        for cmd in config.get("run_commands", []):
            try:
                # Check if command exists
                if not self._command_exists(cmd[0]):
                    continue
                
                # Adjust port in command if needed
                cmd_with_port = self._inject_port(cmd, port, project_type)
                
                # Set up environment
                env = os.environ.copy()
                env.update(config.get("env_vars", {}))
                env["PORT"] = str(port)
                
                # Start the process
                process = subprocess.Popen(
                    cmd_with_port,
                    cwd=str(repo_path),
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
                )
                
                # Wait a bit for the server to start
                time.sleep(3)
                
                # Check if process is still running
                if process.poll() is None:
                    preview_url = f"http://localhost:{port}"
                    
                    # Save state
                    self.running_processes[repo_name] = {
                        "pid": process.pid,
                        "port": port,
                        "preview_url": preview_url,
                        "project_type": project_type,
                        "command": " ".join(cmd_with_port),
                        "path": str(repo_path),
                        "started_at": datetime.now().isoformat()
                    }
                    self._save_state()
                    
                    return {
                        "status": "running",
                        "preview_url": preview_url,
                        "port": port,
                        "project_type": project_type,
                        "pid": process.pid,
                        "command": " ".join(cmd_with_port),
                        "repo_name": repo_name
                    }
                
            except Exception as e:
                continue
        
        return {
            "status": "failed",
            "error": "Could not start any dev server",
            "project_type": project_type,
            "repo_name": repo_name
        }
    
    def _inject_port(self, cmd: list, port: int, project_type: str) -> list:
        """Inject port into command if needed"""
        cmd = list(cmd)  # Copy
        
        if project_type == "nodejs":
            # Most Node.js apps respect PORT env var
            pass
        elif project_type in ["python-fastapi"]:
            # Replace port in uvicorn command
            cmd = [c.replace("8000", str(port)) for c in cmd]
        elif project_type == "python-flask":
            cmd.append(f"--port={port}")
        elif project_type == "python-streamlit":
            cmd.extend(["--server.port", str(port)])
        elif project_type == "python-gradio":
            # Gradio respects GRADIO_SERVER_PORT env var
            pass
        
        return cmd
    
    def stop_project(self, repo_name: str) -> Dict[str, Any]:
        """Stop a running project"""
        if repo_name not in self.running_processes:
            return {"status": "not_running", "repo_name": repo_name}
        
        proc_info = self.running_processes[repo_name]
        pid = proc_info.get("pid")
        
        try:
            if os.name == 'nt':
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            else:
                os.kill(pid, 9)
            
            del self.running_processes[repo_name]
            self._save_state()
            
            return {
                "status": "stopped",
                "repo_name": repo_name,
                "port": proc_info.get("port")
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "repo_name": repo_name
            }
    
    def get_running(self) -> Dict[str, Any]:
        """Get all running projects"""
        return {
            "count": len(self.running_processes),
            "projects": self.running_processes
        }
    
    def get_project_status(self, repo_name: str) -> Dict[str, Any]:
        """Get status of a specific project"""
        if repo_name in self.running_processes:
            return {
                "status": "running",
                **self.running_processes[repo_name]
            }
        
        safe_name = repo_name.replace('/', '_')
        repo_path = self.workspace / safe_name
        
        if repo_path.exists():
            project_type = self.detect_project_type(repo_path)
            return {
                "status": "stopped",
                "repo_name": repo_name,
                "path": str(repo_path),
                "project_type": project_type,
                "can_run": project_type is not None
            }
        
        return {
            "status": "not_cloned",
            "repo_name": repo_name
        }
    
    def check_dependencies(self, repo_name: str = None, project_type: str = None) -> Dict[str, Any]:
        """
        Check if required dependencies for a project are installed.
        Returns missing dependencies with install commands.
        """
        from core.services.dependencies import DependencyService
        
        dep_service = DependencyService()
        
        # If repo_name provided, detect project type
        if repo_name and not project_type:
            safe_name = repo_name.replace('/', '_')
            repo_path = self.workspace / safe_name
            
            if not repo_path.exists():
                return {
                    "status": "not_cloned",
                    "error": f"Repository not cloned: {repo_name}"
                }
            
            project_type = self.detect_project_type(repo_path)
        
        if not project_type:
            return {
                "status": "unknown",
                "error": "Could not detect project type"
            }
        
        # Check dependencies
        result = dep_service.check_for_project(project_type)
        
        # Add install commands for missing deps
        missing_deps = []
        for name, status in result["dependencies"].items():
            if not status.get("installed"):
                install_info = dep_service.auto_install(name)
                missing_deps.append({
                    "name": name,
                    "display_name": status.get("name", name),
                    "install_command": install_info.get("command"),
                    "install_method": install_info.get("method"),
                    "manual_url": install_info.get("url") if install_info.get("status") == "manual_required" else None
                })
        
        return {
            "project_type": project_type,
            "all_satisfied": result["all_satisfied"],
            "missing_count": len(missing_deps),
            "missing_dependencies": missing_deps,
            "dependencies": result["dependencies"]
        }

