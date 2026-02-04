"""
Sandbox Service
Docker-based isolated environments for running projects
"""

import os
import subprocess
import asyncio
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime, timedelta
import json

DATA_DIR = Path(__file__).parent.parent.parent / "data"
WORKSPACE = Path(os.getenv("WORKSPACE_DIR", "C:/github-trending-workspace"))


class SandboxService:
    """
    Run projects in isolated Docker containers.
    
    Features:
    - Per-project containers
    - Port management
    - Auto-cleanup after timeout
    - Log streaming
    """
    
    def __init__(self):
        self.sandboxes: Dict[str, Dict[str, Any]] = {}
        self.state_file = DATA_DIR / "sandboxes.json"
        self._load_state()
        
        # Default configurations
        self.timeout_minutes = int(os.getenv("SANDBOX_TIMEOUT", "60"))
        self.max_sandboxes = int(os.getenv("MAX_SANDBOXES", "5"))
    
    def _load_state(self):
        """Load sandbox state"""
        try:
            if self.state_file.exists():
                self.sandboxes = json.loads(self.state_file.read_text())
        except:
            self.sandboxes = {}
    
    def _save_state(self):
        """Save sandbox state"""
        DATA_DIR.mkdir(exist_ok=True)
        self.state_file.write_text(json.dumps(self.sandboxes, indent=2, default=str))
    
    def _docker_available(self) -> bool:
        """Check if Docker is available"""
        try:
            result = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                timeout=10
            )
            return result.returncode == 0
        except:
            return False
    
    def _container_name(self, repo_name: str) -> str:
        """Generate container name from repo"""
        safe_name = repo_name.replace("/", "-").replace("_", "-").lower()
        return f"gta-sandbox-{safe_name}"
    
    def run_sandbox(
        self,
        repo_name: str,
        port: int = None,
        timeout_minutes: int = None
    ) -> Dict[str, Any]:
        """
        Run a project in a Docker sandbox.
        
        Args:
            repo_name: Repository name (owner/repo format)
            port: Optional port to expose (auto-assigned if not provided)
            timeout_minutes: Auto-stop after this many minutes
        """
        if not self._docker_available():
            return {"error": "Docker not available", "status": "failed"}
        
        # Check limits
        active = [s for s in self.sandboxes.values() if s.get("status") == "running"]
        if len(active) >= self.max_sandboxes:
            return {
                "error": f"Maximum {self.max_sandboxes} sandboxes allowed",
                "status": "limit_reached"
            }
        
        # Get repo path
        safe_name = repo_name.replace("/", "_")
        repo_path = WORKSPACE / safe_name
        
        if not repo_path.exists():
            return {"error": "Repository not cloned", "status": "not_found"}
        
        # Check for Dockerfile or docker-compose
        has_dockerfile = (repo_path / "Dockerfile").exists()
        has_compose = (repo_path / "docker-compose.yml").exists() or \
                      (repo_path / "docker-compose.yaml").exists()
        
        container_name = self._container_name(repo_name)
        
        # Find available port
        if not port:
            port = self._find_port()
        
        try:
            if has_compose:
                # Use docker-compose
                result = subprocess.run(
                    ["docker-compose", "up", "-d"],
                    cwd=str(repo_path),
                    capture_output=True,
                    text=True,
                    timeout=300
                )
            elif has_dockerfile:
                # Build and run
                # Build image
                build_result = subprocess.run(
                    ["docker", "build", "-t", container_name, "."],
                    cwd=str(repo_path),
                    capture_output=True,
                    text=True,
                    timeout=600
                )
                
                if build_result.returncode != 0:
                    return {
                        "error": "Build failed",
                        "details": build_result.stderr[:500],
                        "status": "build_failed"
                    }
                
                # Run container
                run_cmd = [
                    "docker", "run", "-d",
                    "--name", container_name,
                    "-p", f"{port}:8000",
                    "-p", f"{port + 1}:3000",
                    "--rm",
                    container_name
                ]
                
                result = subprocess.run(
                    run_cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
            else:
                # Create a generic sandbox using node/python image
                project_type = self._detect_type(repo_path)
                result = self._run_generic_sandbox(
                    repo_path, container_name, port, project_type
                )
                if isinstance(result, dict):
                    return result
            
            if result.returncode == 0:
                preview_url = f"http://localhost:{port}"
                
                self.sandboxes[repo_name] = {
                    "container": container_name,
                    "port": port,
                    "preview_url": preview_url,
                    "status": "running",
                    "started_at": datetime.utcnow().isoformat(),
                    "timeout_at": (
                        datetime.utcnow() + 
                        timedelta(minutes=timeout_minutes or self.timeout_minutes)
                    ).isoformat(),
                    "path": str(repo_path)
                }
                self._save_state()
                
                return {
                    "status": "running",
                    "container": container_name,
                    "preview_url": preview_url,
                    "port": port,
                    "repo_name": repo_name,
                    "sandboxed": True
                }
            else:
                return {
                    "error": result.stderr[:500] if result.stderr else "Unknown error",
                    "status": "failed"
                }
                
        except subprocess.TimeoutExpired:
            return {"error": "Timeout starting container", "status": "timeout"}
        except Exception as e:
            return {"error": str(e), "status": "exception"}
    
    def _run_generic_sandbox(
        self,
        repo_path: Path,
        container_name: str,
        port: int,
        project_type: str
    ) -> Any:
        """Run a generic sandbox for non-Docker projects"""
        
        image = "node:20-alpine" if project_type == "nodejs" else "python:3.11-slim"
        
        # Create a simple run command
        if project_type == "nodejs":
            cmd = "npm install && npm start"
        else:
            cmd = "pip install -r requirements.txt && python main.py"
        
        run_cmd = [
            "docker", "run", "-d",
            "--name", container_name,
            "-p", f"{port}:3000",
            "-p", f"{port + 1}:8000",
            "-v", f"{repo_path}:/app",
            "-w", "/app",
            "--rm",
            image,
            "sh", "-c", cmd
        ]
        
        return subprocess.run(
            run_cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
    
    def _detect_type(self, repo_path: Path) -> str:
        """Detect project type"""
        if (repo_path / "package.json").exists():
            return "nodejs"
        return "python"
    
    def _find_port(self, start: int = 9000) -> int:
        """Find an available port"""
        import socket
        for port in range(start, start + 100):
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.bind(('', port))
                sock.close()
                return port
            except:
                continue
        return start
    
    def stop_sandbox(self, repo_name: str) -> Dict[str, Any]:
        """Stop a sandbox container"""
        if repo_name not in self.sandboxes:
            return {"error": "Sandbox not found", "status": "not_found"}
        
        sandbox = self.sandboxes[repo_name]
        container = sandbox.get("container")
        
        try:
            subprocess.run(
                ["docker", "stop", container],
                capture_output=True,
                timeout=30
            )
            
            del self.sandboxes[repo_name]
            self._save_state()
            
            return {"status": "stopped", "container": container}
        except Exception as e:
            return {"error": str(e), "status": "failed"}
    
    def get_logs(self, repo_name: str, lines: int = 100) -> Dict[str, Any]:
        """Get container logs"""
        if repo_name not in self.sandboxes:
            return {"error": "Sandbox not found"}
        
        container = self.sandboxes[repo_name].get("container")
        
        try:
            result = subprocess.run(
                ["docker", "logs", "--tail", str(lines), container],
                capture_output=True,
                text=True,
                timeout=10
            )
            return {
                "logs": result.stdout + result.stderr,
                "container": container
            }
        except Exception as e:
            return {"error": str(e)}
    
    def list_sandboxes(self) -> Dict[str, Any]:
        """List all sandboxes"""
        return {
            "docker_available": self._docker_available(),
            "max_sandboxes": self.max_sandboxes,
            "active_count": len([s for s in self.sandboxes.values() if s.get("status") == "running"]),
            "sandboxes": self.sandboxes
        }
    
    def cleanup_expired(self) -> Dict[str, Any]:
        """Stop expired sandboxes"""
        now = datetime.utcnow()
        stopped = []
        
        for repo_name, sandbox in list(self.sandboxes.items()):
            timeout_at = sandbox.get("timeout_at")
            if timeout_at:
                try:
                    timeout_dt = datetime.fromisoformat(timeout_at)
                    if now > timeout_dt:
                        self.stop_sandbox(repo_name)
                        stopped.append(repo_name)
                except:
                    pass
        
        return {"stopped": stopped, "count": len(stopped)}


class TunnelService:
    """
    Create public URLs for local services using ngrok or Cloudflare Tunnel.
    """
    
    def __init__(self):
        self.ngrok_token = os.getenv("NGROK_AUTHTOKEN")
        self.cf_token = os.getenv("CLOUDFLARE_TUNNEL_TOKEN")
        self.tunnels: Dict[int, Dict[str, Any]] = {}
    
    def create_tunnel(self, port: int, provider: str = "auto") -> Dict[str, Any]:
        """
        Create a public tunnel to a local port.
        
        Args:
            port: Local port to expose
            provider: 'ngrok', 'cloudflare', or 'auto'
        """
        if provider == "auto":
            if self.ngrok_token:
                provider = "ngrok"
            elif self.cf_token:
                provider = "cloudflare"
            else:
                return {"error": "No tunnel provider configured"}
        
        if provider == "ngrok":
            return self._create_ngrok_tunnel(port)
        elif provider == "cloudflare":
            return self._create_cf_tunnel(port)
        else:
            return {"error": f"Unknown provider: {provider}"}
    
    def _create_ngrok_tunnel(self, port: int) -> Dict[str, Any]:
        """Create ngrok tunnel"""
        if not self.ngrok_token:
            return {"error": "NGROK_AUTHTOKEN not set"}
        
        try:
            # Start ngrok
            process = subprocess.Popen(
                ["ngrok", "http", str(port), "--log=stdout"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Wait for tunnel URL
            import time
            time.sleep(3)
            
            # Get tunnel info from ngrok API
            import httpx
            response = httpx.get("http://127.0.0.1:4040/api/tunnels", timeout=5)
            tunnels = response.json().get("tunnels", [])
            
            if tunnels:
                url = tunnels[0].get("public_url")
                self.tunnels[port] = {
                    "url": url,
                    "provider": "ngrok",
                    "pid": process.pid
                }
                return {"url": url, "port": port, "provider": "ngrok"}
            
            return {"error": "Could not get tunnel URL"}
        except Exception as e:
            return {"error": str(e)}
    
    def _create_cf_tunnel(self, port: int) -> Dict[str, Any]:
        """Create Cloudflare tunnel"""
        if not self.cf_token:
            return {"error": "CLOUDFLARE_TUNNEL_TOKEN not set"}
        
        try:
            process = subprocess.Popen(
                ["cloudflared", "tunnel", "--url", f"http://localhost:{port}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Parse URL from output
            import time
            time.sleep(5)
            
            # Read stderr for the URL
            for line in process.stderr:
                line = line.decode()
                if "trycloudflare.com" in line or "cfargotunnel.com" in line:
                    import re
                    match = re.search(r'https://[^\s]+', line)
                    if match:
                        url = match.group(0)
                        self.tunnels[port] = {
                            "url": url,
                            "provider": "cloudflare",
                            "pid": process.pid
                        }
                        return {"url": url, "port": port, "provider": "cloudflare"}
            
            return {"error": "Could not get tunnel URL"}
        except Exception as e:
            return {"error": str(e)}
    
    def close_tunnel(self, port: int) -> Dict[str, Any]:
        """Close a tunnel"""
        if port not in self.tunnels:
            return {"error": "Tunnel not found"}
        
        tunnel = self.tunnels[port]
        try:
            os.kill(tunnel["pid"], 9)
            del self.tunnels[port]
            return {"status": "closed", "port": port}
        except Exception as e:
            return {"error": str(e)}
    
    def list_tunnels(self) -> Dict[str, Any]:
        """List active tunnels"""
        return {
            "ngrok_configured": bool(self.ngrok_token),
            "cloudflare_configured": bool(self.cf_token),
            "tunnels": self.tunnels
        }
