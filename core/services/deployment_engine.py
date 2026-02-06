"""
Smart Deployment Engine
Handles Docker, Node.js, Python, Go, Rust with intelligent fallback
Implements the "if Docker exists -> docker up, else -> local setup" logic
"""

import docker
import subprocess
import json
from pathlib import Path
from typing import Dict, Optional, List
from .safe_runner import SafeRunner

class DeploymentEngine:
    """Intelligent deployment with Docker-first approach"""
    
    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.runner = SafeRunner(workspace_dir)
        self.docker_client = None
        self.running_containers = {}
        
        # Try to connect to Docker
        try:
            self.docker_client = docker.from_env()
            self.docker_available = True
        except:
            self.docker_available = False
    
    async def deploy(self, repo_name: str, auto_install: bool = True) -> Dict:
        """
        Smart deployment: Try Docker first, fallback to local
        Returns detailed deployment info for the UI
        """
        repo_path = self.workspace / repo_name.replace('/', '_')
        
        if not repo_path.exists():
            return {
                "status": "error",
                "message": f"Repository not found: {repo_name}",
                "deployed": False
            }
        
        # Detect project structure
        project_info = self._analyze_project(repo_path)
        
        deployment_result = {
            "repo": repo_name,
            "path": str(repo_path),
            "project_type": project_info["type"],
            "has_docker": project_info["has_docker"],
            "status": "pending",
            "method": None,
            "url": None,
            "port": None,
            "logs": [],
            "errors": [],
            "warnings": [],
            "dependencies_checked": False,
            "env_vars_needed": []
        }
        
        # Strategy 1: Try Docker if available
        if project_info["has_docker"] and self.docker_available:
            deployment_result["logs"].append("🐳 Docker found! Attempting Docker deployment...")
            docker_result = await self._deploy_docker(repo_path, repo_name)
            
            if docker_result["success"]:
                deployment_result.update({
                    "status": "running",
                    "method": "docker",
                    "url": docker_result.get("url"),
                    "port": docker_result.get("port"),
                    "container_id": docker_result.get("container_id")
                })
                deployment_result["logs"].extend(docker_result.get("logs", []))
                return deployment_result
            else:
                deployment_result["warnings"].append(
                    "Docker deployment failed, falling back to local setup"
                )
                deployment_result["errors"].extend(docker_result.get("errors", []))
        
        # Strategy 2: Local deployment based on project type
        if not auto_install:
            deployment_result["warnings"].append("Auto-install disabled. Manual setup required.")
            deployment_result["status"] = "needs_setup"
            return deployment_result
        
        deployment_result["logs"].append(f"📦 Setting up {project_info['type']} project locally...")
        
        if project_info["type"] == "nodejs":
            local_result = await self._deploy_nodejs(repo_path, repo_name)
        elif project_info["type"] == "python":
            local_result = await self._deploy_python(repo_path, repo_name)
        elif project_info["type"] == "go":
            local_result = await self._deploy_go(repo_path, repo_name)
        elif project_info["type"] == "rust":
            local_result = await self._deploy_rust(repo_path, repo_name)
        else:
            return {
                **deployment_result,
                "status": "unsupported",
                "errors": [f"Project type '{project_info['type']}' not supported yet"]
            }
        
        # Merge local deployment results
        deployment_result.update({
            "status": local_result.get("status", "error"),
            "method": "local",
            "url": local_result.get("url"),
            "port": local_result.get("port"),
            "pid": local_result.get("pid")
        })
        deployment_result["logs"].extend(local_result.get("logs", []))
        deployment_result["errors"].extend(local_result.get("errors", []))
        deployment_result["env_vars_needed"] = local_result.get("env_vars_needed", [])
        
        return deployment_result
    
    def _analyze_project(self, repo_path: Path) -> Dict:
        """Detect project type and Docker support"""
        files = {f.name for f in repo_path.iterdir() if f.is_file()}
        
        info = {
            "type": "unknown",
            "has_docker": False,
            "setup_files": []
        }
        
        # Check for Docker
        if "Dockerfile" in files or "docker-compose.yml" in files:
            info["has_docker"] = True
            info["type"] = "docker"
        
        # Check for Node.js
        if "package.json" in files:
            if info["type"] == "unknown":
                info["type"] = "nodejs"
            info["setup_files"].append("package.json")
        
        # Check for Python
        python_files = {"requirements.txt", "pyproject.toml", "setup.py", "Pipfile"}
        if any(f in files for f in python_files):
            if info["type"] == "unknown":
                info["type"] = "python"
            info["setup_files"].extend([f for f in python_files if f in files])
        
        # Check for Go
        if "go.mod" in files:
            if info["type"] == "unknown":
                info["type"] = "go"
            info["setup_files"].append("go.mod")
        
        # Check for Rust
        if "Cargo.toml" in files:
            if info["type"] == "unknown":
                info["type"] = "rust"
            info["setup_files"].append("Cargo.toml")
        
        return info
    
    async def _deploy_docker(self, repo_path: Path, repo_name: str) -> Dict:
        """Deploy using Docker or docker-compose"""
        result = {
            "success": False,
            "logs": [],
            "errors": [],
            "url": None,
            "port": None,
            "container_id": None
        }
        
        try:
            # Check for docker-compose
            if (repo_path / "docker-compose.yml").exists():
                result["logs"].append("Found docker-compose.yml, using compose...")
                
                # Run docker-compose up -d
                cmd_result = await self.runner.safe_execute(
                    ["docker-compose", "up", "-d"],
                    cwd=repo_path,
                    timeout=600
                )
                
                if cmd_result["success"]:
                    result["success"] = True
                    result["logs"].append("✅ Docker Compose deployment successful")
                    # Try to detect port from docker-compose.yml
                    port = self._extract_port_from_compose(repo_path / "docker-compose.yml")
                    if port:
                        result["port"] = port
                        result["url"] = f"http://localhost:{port}"
                else:
                    result["errors"].append(cmd_result["error"])
                    if cmd_result["suggestion"]:
                        result["errors"].append(cmd_result["suggestion"])
            
            # Single Dockerfile
            elif (repo_path / "Dockerfile").exists():
                result["logs"].append("Found Dockerfile, building image...")
                
                # Build image
                image_name = repo_name.replace('/', '-').lower()
                build_result = await self.runner.safe_execute(
                    ["docker", "build", "-t", image_name, "."],
                    cwd=repo_path,
                    timeout=600
                )
                
                if not build_result["success"]:
                    result["errors"].append(f"Build failed: {build_result['error']}")
                    return result
                
                result["logs"].append(f"✅ Image built: {image_name}")
                
                # Try to find EXPOSE port in Dockerfile
                port = self._extract_port_from_dockerfile(repo_path / "Dockerfile")
                if not port:
                    port = 3000  # Default
                
                # Run container
                run_result = await self.runner.safe_execute(
                    ["docker", "run", "-d", "-p", f"{port}:{port}", image_name],
                    cwd=repo_path,
                    timeout=60
                )
                
                if run_result["success"]:
                    result["success"] = True
                    result["container_id"] = run_result["output"].strip()
                    result["port"] = port
                    result["url"] = f"http://localhost:{port}"
                    result["logs"].append(f"✅ Container running on port {port}")
                else:
                    result["errors"].append(run_result["error"])
        
        except Exception as e:
            result["errors"].append(f"Docker deployment error: {str(e)}")
        
        return result
    
    async def _deploy_nodejs(self, repo_path: Path, repo_name: str) -> Dict:
        """Deploy Node.js project"""
        result = {
            "status": "error",
            "logs": [],
            "errors": [],
            "url": None,
            "port": None,
            "pid": None,
            "env_vars_needed": []
        }
        
        # Step 1: Install dependencies
        result["logs"].append("Running npm install...")
        install_result = await self.runner.safe_execute(
            ["npm", "install"],
            cwd=repo_path,
            timeout=600
        )
        
        if install_result.get("needs_env"):
            result["env_vars_needed"] = install_result["needs_env"]
            result["errors"].append(f"Needs environment variables: {', '.join(install_result['needs_env'])}")
            result["status"] = "needs_env"
            return result
        
        if not install_result["success"]:
            result["errors"].append(f"npm install failed: {install_result['error']}")
            if install_result["suggestion"]:
                result["errors"].append(install_result["suggestion"])
            return result
        
        result["logs"].append(f"✅ Dependencies installed ({install_result['execution_time']}s)")
        
        # Step 2: Detect start script
        package_json = repo_path / "package.json"
        start_script = "npm start"  # Default
        port = 3000  # Default
        
        if package_json.exists():
            try:
                pkg = json.loads(package_json.read_text())
                scripts = pkg.get("scripts", {})
                
                # Prefer dev over start for development
                if "dev" in scripts:
                    start_script = "npm run dev"
                elif "start" in scripts:
                    start_script = "npm start"
                
                # Try to detect port from package.json
                if "config" in pkg and "port" in pkg["config"]:
                    port = pkg["config"]["port"]
                    
            except:
                pass
        
        result["logs"].append(f"Starting with: {start_script}")
        
        # Step 3: Start the server (non-blocking)
        # Note: We start it but don't wait for it to finish
        start_result = await self.runner.safe_execute(
            start_script.split(),
            cwd=repo_path,
            timeout=10  # Short timeout since servers run indefinitely
        )
        
        # If it timed out, that's actually good - means server is running!
        if "timed out" in start_result.get("error", "").lower():
            result["status"] = "running"
            result["port"] = port
            result["url"] = f"http://localhost:{port}"
            result["logs"].append(f"✅ Server started on port {port}")
        elif start_result["success"]:
            # Command finished too quickly - might not be a server
            result["status"] = "completed"
            result["logs"].append("✅ Script completed successfully")
        else:
            result["errors"].append(f"Start failed: {start_result['error']}")
            if start_result["suggestion"]:
                result["errors"].append(start_result["suggestion"])
        
        return result
    
    async def _deploy_python(self, repo_path: Path, repo_name: str) -> Dict:
        """Deploy Python project (Flask/FastAPI/Streamlit)"""
        result = {
            "status": "error",
            "logs": [],
            "errors": [],
            "url": None,
            "port": None,
            "env_vars_needed": []
        }
        
        # Step 1: Create venv
        result["logs"].append("Creating Python virtual environment...")
        venv_result = await self.runner.safe_execute(
            ["python", "-m", "venv", "venv"],
            cwd=repo_path,
            timeout=300
        )
        
        if not venv_result["success"]:
            result["errors"].append(f"venv creation failed: {venv_result['error']}")
            return result
        
        # Step 2: Install requirements
        pip_path = str(repo_path / "venv" / "Scripts" / "pip.exe")
        
        if (repo_path / "requirements.txt").exists():
            result["logs"].append("Installing requirements.txt...")
            install_result = await self.runner.safe_execute(
                [pip_path, "install", "-r", "requirements.txt"],
                cwd=repo_path,
                timeout=600
            )
            
            if install_result.get("needs_env"):
                result["env_vars_needed"] = install_result["needs_env"]
                result["status"] = "needs_env"
                return result
            
            if not install_result["success"]:
                result["errors"].append(f"pip install failed: {install_result['error']}")
                return result
            
            result["logs"].append(f"✅ Requirements installed ({install_result['execution_time']}s)")
        
        # Step 3: Detect framework and start
        python_path = str(repo_path / "venv" / "Scripts" / "python.exe")
        
        # Check for common Python web frameworks
        if (repo_path / "app.py").exists():
            # Could be Flask or FastAPI
            result["logs"].append("Detected app.py - attempting to start...")
            # Try uvicorn (FastAPI) first
            start_cmd = [python_path, "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
            port = 8000
        elif (repo_path / "main.py").exists():
            # Generic main.py
            result["logs"].append("Detected main.py")
            start_cmd = [python_path, "main.py"]
            port = 8000
        else:
            result["status"] = "needs_manual_setup"
            result["errors"].append("No recognized entry point (app.py or main.py)")
            return result
        
        # Start the server
        start_result = await self.runner.safe_execute(
            start_cmd,
            cwd=repo_path,
            timeout=10
        )
        
        if "timed out" in start_result.get("error", "").lower():
            result["status"] = "running"
            result["port"] = port
            result["url"] = f"http://localhost:{port}"
            result["logs"].append(f"✅ Server started on port {port}")
        else:
            result["errors"].append(f"Start failed: {start_result.get('error', 'Unknown error')}")
        
        return result
    
    async def _deploy_go(self, repo_path: Path, repo_name: str) -> Dict:
        """Deploy Go project"""
        result = {
            "status": "error",
            "logs": [],
            "errors": []
        }
        
        result["logs"].append("Building Go project...")
        build_result = await self.runner.safe_execute(
            ["go", "build"],
            cwd=repo_path,
            timeout=300
        )
        
        if build_result["success"]:
            result["status"] = "built"
            result["logs"].append(f"✅ Go build successful ({build_result['execution_time']}s)")
        else:
            result["errors"].append(f"Go build failed: {build_result['error']}")
            if build_result["suggestion"]:
                result["errors"].append(build_result["suggestion"])
        
        return result
    
    async def _deploy_rust(self, repo_path: Path, repo_name: str) -> Dict:
        """Deploy Rust project"""
        result = {
            "status": "error",
            "logs": [],
            "errors": []
        }
        
        result["logs"].append("Building Rust project...")
        build_result = await self.runner.safe_execute(
            ["cargo", "build", "--release"],
            cwd=repo_path,
            timeout=600
        )
        
        if build_result["success"]:
            result["status"] = "built"
            result["logs"].append(f"✅ Cargo build successful ({build_result['execution_time']}s)")
        else:
            result["errors"].append(f"Cargo build failed: {build_result['error']}")
            if build_result["suggestion"]:
                result["errors"].append(build_result["suggestion"])
        
        return result
    
    def _extract_port_from_dockerfile(self, dockerfile: Path) -> Optional[int]:
        """Extract EXPOSE port from Dockerfile"""
        try:
            content = dockerfile.read_text()
            for line in content.splitlines():
                if line.strip().startswith("EXPOSE"):
                    port_str = line.split()[1]
                    return int(port_str)
        except:
            pass
        return None
    
    def _extract_port_from_compose(self, compose_file: Path) -> Optional[int]:
        """Extract port from docker-compose.yml"""
        try:
            import yaml
            content = yaml.safe_load(compose_file.read_text())
            services = content.get("services", {})
            for service in services.values():
                ports = service.get("ports", [])
                if ports:
                    # Parse "8000:8000" format
                    port_mapping = str(ports[0])
                    host_port = port_mapping.split(":")[0]
                    return int(host_port)
        except:
            pass
        return None
