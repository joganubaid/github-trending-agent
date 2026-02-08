"""
Enhanced Runner Service with Safety Checks and Error Handling
Implements try/catch wrappers for all commands with UI-friendly error messages
"""

import subprocess
import json
import os
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

class SafeRunner:
    """Enhanced runner with error handling and beginner-friendly messages"""
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.error_guide = self._load_error_guide()
    
    def _load_error_guide(self) -> dict:
        """Error patterns and beginner-friendly solutions"""
        return {
            "npm": {
                "ENOENT": {
                    "message": "Node.js is not installed or not in PATH",
                    "solution": "Install Node.js: winget install OpenJS.NodeJS",
                    "docs": "https://nodejs.org/en/download/"
                },
                "ERR_UNSUPPORTED": {
                    "message": "Node.js version mismatch",
                    "solution": "This project needs a different Node version. Install nvm: winget install CoreyButler.NVMforWindows",
                    "docs": "https://github.com/coreybutler/nvm-windows"
                },
                "EACCES": {
                    "message": "Permission denied",
                    "solution": "Try running terminal as Administrator",
                    "docs": None
                }
            },
            "python": {
                "ModuleNotFoundError": {
                    "message": "Python package is missing",
                    "solution": "Install missing package: pip install <package_name>",
                    "docs": "https://pip.pypa.io/en/stable/"
                },
                "FileNotFoundError": {
                    "message": "Python is not installed or not in PATH",
                    "solution": "Install Python: winget install Python.Python.3.11",
                    "docs": "https://www.python.org/downloads/"
                },
                "venv": {
                    "message": "Virtual environment activation failed",
                    "solution": "Try: python -m venv venv && .\\venv\\Scripts\\activate",
                    "docs": None
                }
            },
            "docker": {
                "daemon": {
                    "message": "Docker Desktop is not running",
                    "solution": "Start Docker Desktop application",
                    "docs": "https://docs.docker.com/desktop/"
                },
                "permission": {
                    "message": "Docker permission denied",
                    "solution": "Make sure Docker Desktop is running and you're in docker-users group",
                    "docs": None
                }
            },
            "go": {
                "not found": {
                    "message": "Go is not installed",
                    "solution": "Install Go: winget install GoLang.Go",
                    "docs": "https://go.dev/doc/install"
                }
            },
            "rust": {
                "cargo": {
                    "message": "Rust/Cargo is not installed",
                    "solution": "Install Rust: winget install Rustlang.Rust.MSVC",
                    "docs": "https://www.rust-lang.org/tools/install"
                }
            }
        }
    
    async def safe_execute(
        self, 
        command: List[str], 
        cwd: Path,
        timeout: int = 300,
        env_check: bool = True
    ) -> Dict:
        """
        Execute command with comprehensive error handling
        Returns: {success, output, error, suggestion, needs_env}
        """
        result = {
            "success": False,
            "output": "",
            "error": None,
            "suggestion": None,
            "needs_env": [],
            "execution_time": 0
        }
        
        start_time = time.time()
        
        # Pre-execution: Check for .env requirements
        if env_check:
            env_vars = self._scan_for_env_requirements(cwd)
            if env_vars:
                result["needs_env"] = env_vars
                result["error"] = "Environment variables required"
                result["suggestion"] = f"Create .env file with: {', '.join(env_vars)}"
                return result
        
        try:
            # Execute command with timeout
            process = subprocess.Popen(
                command,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=False
            )
            
            try:
                stdout, stderr = process.communicate(timeout=timeout)
                result["output"] = stdout + stderr
                result["success"] = process.returncode == 0
                
                if not result["success"]:
                    result["error"] = stderr or "Command failed"
                    result["suggestion"] = self._get_error_suggestion(
                        command[0], 
                        stderr or stdout
                    )
                    
            except subprocess.TimeoutExpired:
                process.kill()
                result["error"] = f"Command timed out after {timeout} seconds"
                result["suggestion"] = "This might be a long-running server. Check if it started successfully."
                
        except FileNotFoundError:
            result["error"] = f"{command[0]} command not found"
            result["suggestion"] = self._get_install_command(command[0])
            
        except Exception as e:
            result["error"] = str(e)
            result["suggestion"] = "Unexpected error. Check command syntax."
        
        result["execution_time"] = round(time.time() - start_time, 2)
        return result
    
    def _scan_for_env_requirements(self, cwd: Path) -> List[str]:
        """Scan for .env.example or similar to detect required env vars"""
        required_vars = []
        
        env_files = [
            cwd / ".env.example",
            cwd / ".env.sample",
            cwd / "env.example"
        ]
        
        for env_file in env_files:
            if env_file.exists():
                try:
                    content = env_file.read_text()
                    # Extract variable names (simple parser)
                    for line in content.splitlines():
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            var_name = line.split("=")[0].strip()
                            required_vars.append(var_name)
                except:
                    pass
        
        return required_vars
    
    def _get_error_suggestion(self, command: str, error_text: str) -> str:
        """Match error patterns and return beginner-friendly suggestions"""
        error_lower = error_text.lower()
        
        # Check npm errors
        if command == "npm":
            for pattern, info in self.error_guide["npm"].items():
                if pattern.lower() in error_lower:
                    suggestion = f"💡 {info['message']}\n"
                    suggestion += f"   Solution: {info['solution']}"
                    if info.get("docs"):
                        suggestion += f"\n   Docs: {info['docs']}"
                    return suggestion
        
        # Check Python errors
        elif command in ["python", "pip", "python3"]:
            for pattern, info in self.error_guide["python"].items():
                if pattern.lower() in error_lower:
                    suggestion = f"💡 {info['message']}\n"
                    suggestion += f"   Solution: {info['solution']}"
                    if info.get("docs"):
                        suggestion += f"\n   Docs: {info['docs']}"
                    return suggestion
        
        # Check Docker errors
        elif command == "docker":
            if "daemon" in error_lower or "connection" in error_lower:
                info = self.error_guide["docker"]["daemon"]
                return f"💡 {info['message']}\n   Solution: {info['solution']}"
        
        # Check Go errors
        elif command == "go":
            info = self.error_guide["go"]["not found"]
            return f"💡 {info['message']}\n   Solution: {info['solution']}"
        
        # Check Rust errors
        elif command in ["cargo", "rustc"]:
            info = self.error_guide["rust"]["cargo"]
            return f"💡 {info['message']}\n   Solution: {info['solution']}"
        
        return "Check the error message above for details."
    
    def _get_install_command(self, tool: str) -> str:
        """Get Windows install command for missing tools"""
        install_map = {
            "npm": "winget install OpenJS.NodeJS",
            "node": "winget install OpenJS.NodeJS",
            "python": "winget install Python.Python.3.11",
            "pip": "winget install Python.Python.3.11",
            "docker": "winget install Docker.DockerDesktop",
            "go": "winget install GoLang.Go",
            "cargo": "winget install Rustlang.Rust.MSVC",
            "rustc": "winget install Rustlang.Rust.MSVC"
        }
        
        cmd = install_map.get(tool.lower(), f"Search for '{tool}' installation guide")
        return f"Install {tool}: {cmd}"
