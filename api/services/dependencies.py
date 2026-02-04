"""
Dependency Checker and Installer Service
Detects missing runtime dependencies and provides installation commands/automation
"""

import subprocess
import os
import platform
from typing import Dict, List, Optional, Any
from pathlib import Path


# Dependency configurations with detection and install info
DEPENDENCIES = {
    "node": {
        "name": "Node.js",
        "check_cmd": ["node", "--version"],
        "min_version": "16.0.0",
        "install": {
            "windows": {
                "winget": "winget install OpenJS.NodeJS.LTS",
                "choco": "choco install nodejs-lts",
                "scoop": "scoop install nodejs-lts",
                "manual": "https://nodejs.org/en/download/"
            },
            "darwin": {
                "brew": "brew install node",
                "manual": "https://nodejs.org/en/download/"
            },
            "linux": {
                "apt": "sudo apt install nodejs npm",
                "dnf": "sudo dnf install nodejs",
                "manual": "https://nodejs.org/en/download/"
            }
        },
        "env_var": "NODE_HOME"
    },
    "npm": {
        "name": "npm",
        "check_cmd": ["npm", "--version"],
        "bundled_with": "node",
        "install": {}  # Comes with Node.js
    },
    "python": {
        "name": "Python",
        "check_cmd": ["python", "--version"],
        "min_version": "3.8.0",
        "install": {
            "windows": {
                "winget": "winget install Python.Python.3.11",
                "choco": "choco install python",
                "scoop": "scoop install python",
                "manual": "https://python.org/downloads/"
            },
            "darwin": {
                "brew": "brew install python",
                "manual": "https://python.org/downloads/"
            },
            "linux": {
                "apt": "sudo apt install python3 python3-pip",
                "dnf": "sudo dnf install python3 python3-pip",
                "manual": "https://python.org/downloads/"
            }
        }
    },
    "pip": {
        "name": "pip",
        "check_cmd": ["pip", "--version"],
        "bundled_with": "python",
        "install": {}
    },
    "go": {
        "name": "Go",
        "check_cmd": ["go", "version"],
        "min_version": "1.20.0",
        "install": {
            "windows": {
                "winget": "winget install GoLang.Go",
                "choco": "choco install golang",
                "scoop": "scoop install go",
                "manual": "https://go.dev/dl/"
            },
            "darwin": {
                "brew": "brew install go",
                "manual": "https://go.dev/dl/"
            },
            "linux": {
                "apt": "sudo apt install golang",
                "dnf": "sudo dnf install golang",
                "snap": "sudo snap install go --classic",
                "manual": "https://go.dev/dl/"
            }
        },
        "env_var": "GOROOT"
    },
    "rust": {
        "name": "Rust (cargo)",
        "check_cmd": ["cargo", "--version"],
        "min_version": "1.70.0",
        "install": {
            "windows": {
                "rustup": "winget install Rustlang.Rustup",
                "manual": "https://rustup.rs/"
            },
            "darwin": {
                "rustup": "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh",
                "brew": "brew install rustup-init && rustup-init",
                "manual": "https://rustup.rs/"
            },
            "linux": {
                "rustup": "curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh",
                "manual": "https://rustup.rs/"
            }
        }
    },
    "docker": {
        "name": "Docker",
        "check_cmd": ["docker", "--version"],
        "min_version": "20.0.0",
        "install": {
            "windows": {
                "winget": "winget install Docker.DockerDesktop",
                "manual": "https://www.docker.com/products/docker-desktop/"
            },
            "darwin": {
                "brew": "brew install --cask docker",
                "manual": "https://www.docker.com/products/docker-desktop/"
            },
            "linux": {
                "apt": "sudo apt install docker.io docker-compose",
                "script": "curl -fsSL https://get.docker.com | sh",
                "manual": "https://docs.docker.com/engine/install/"
            }
        }
    },
    "git": {
        "name": "Git",
        "check_cmd": ["git", "--version"],
        "min_version": "2.0.0",
        "install": {
            "windows": {
                "winget": "winget install Git.Git",
                "choco": "choco install git",
                "scoop": "scoop install git",
                "manual": "https://git-scm.com/download/win"
            },
            "darwin": {
                "brew": "brew install git",
                "xcode": "xcode-select --install",
                "manual": "https://git-scm.com/download/mac"
            },
            "linux": {
                "apt": "sudo apt install git",
                "dnf": "sudo dnf install git",
                "manual": "https://git-scm.com/download/linux"
            }
        }
    }
}

# Project type to required dependencies mapping
PROJECT_DEPENDENCIES = {
    "nodejs": ["node", "npm"],
    "python-fastapi": ["python", "pip"],
    "python-flask": ["python", "pip"],
    "python-streamlit": ["python", "pip"],
    "python-gradio": ["python", "pip"],
    "docker": ["docker"],
    "go": ["go"],
    "rust": ["rust"]
}


class DependencyService:
    """Service to check and help install missing dependencies"""
    
    def __init__(self):
        self.system = platform.system().lower()
        if self.system == "windows":
            self.platform = "windows"
        elif self.system == "darwin":
            self.platform = "darwin"
        else:
            self.platform = "linux"
    
    def check_dependency(self, dep_name: str) -> Dict[str, Any]:
        """Check if a dependency is installed and get version"""
        dep = DEPENDENCIES.get(dep_name)
        if not dep:
            return {"installed": False, "error": f"Unknown dependency: {dep_name}"}
        
        try:
            result = subprocess.run(
                dep["check_cmd"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                version = self._parse_version(result.stdout + result.stderr)
                min_version = dep.get("min_version", "0.0.0")
                
                return {
                    "installed": True,
                    "name": dep["name"],
                    "version": version,
                    "min_version": min_version,
                    "meets_minimum": self._version_gte(version, min_version)
                }
            else:
                return {
                    "installed": False,
                    "name": dep["name"],
                    "error": "Command failed"
                }
                
        except FileNotFoundError:
            return {
                "installed": False,
                "name": dep["name"],
                "error": "Not found in PATH"
            }
        except subprocess.TimeoutExpired:
            return {
                "installed": False,
                "name": dep["name"],
                "error": "Check timed out"
            }
        except Exception as e:
            return {
                "installed": False,
                "name": dep["name"],
                "error": str(e)
            }
    
    def check_all(self) -> Dict[str, Any]:
        """Check all known dependencies"""
        results = {}
        for dep_name in DEPENDENCIES:
            results[dep_name] = self.check_dependency(dep_name)
        return results
    
    def check_for_project(self, project_type: str) -> Dict[str, Any]:
        """Check dependencies required for a specific project type"""
        required = PROJECT_DEPENDENCIES.get(project_type, [])
        
        results = {
            "project_type": project_type,
            "all_satisfied": True,
            "dependencies": {}
        }
        
        for dep_name in required:
            check = self.check_dependency(dep_name)
            results["dependencies"][dep_name] = check
            
            if not check.get("installed") or not check.get("meets_minimum", True):
                results["all_satisfied"] = False
        
        return results
    
    def get_install_instructions(self, dep_name: str) -> Dict[str, Any]:
        """Get installation instructions for a dependency"""
        dep = DEPENDENCIES.get(dep_name)
        if not dep:
            return {"error": f"Unknown dependency: {dep_name}"}
        
        install_info = dep.get("install", {}).get(self.platform, {})
        
        if not install_info:
            # Check if bundled with another dependency
            bundled = dep.get("bundled_with")
            if bundled:
                return {
                    "name": dep["name"],
                    "bundled_with": bundled,
                    "message": f"{dep['name']} comes bundled with {DEPENDENCIES[bundled]['name']}"
                }
            return {"error": f"No install instructions for {self.platform}"}
        
        return {
            "name": dep["name"],
            "platform": self.platform,
            "commands": install_info,
            "recommended": self._get_recommended_installer()
        }
    
    def _get_recommended_installer(self) -> str:
        """Get the recommended package manager for this platform"""
        if self.platform == "windows":
            # Check what's available
            for pm in ["winget", "choco", "scoop"]:
                if self._command_exists(pm):
                    return pm
            return "winget"  # Default recommendation
        elif self.platform == "darwin":
            return "brew" if self._command_exists("brew") else "manual"
        else:
            if self._command_exists("apt"):
                return "apt"
            elif self._command_exists("dnf"):
                return "dnf"
            return "manual"
    
    def _command_exists(self, cmd: str) -> bool:
        """Check if a command exists in PATH"""
        try:
            result = subprocess.run(
                ["where" if self.platform == "windows" else "which", cmd],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False
    
    def _parse_version(self, output: str) -> str:
        """Extract version number from command output"""
        import re
        match = re.search(r'(\d+\.\d+\.?\d*)', output)
        return match.group(1) if match else "unknown"
    
    def _version_gte(self, version: str, min_version: str) -> bool:
        """Check if version >= min_version"""
        try:
            v_parts = [int(x) for x in version.split('.')[:3]]
            m_parts = [int(x) for x in min_version.split('.')[:3]]
            
            # Pad to same length
            while len(v_parts) < 3:
                v_parts.append(0)
            while len(m_parts) < 3:
                m_parts.append(0)
            
            return v_parts >= m_parts
        except:
            return True  # Assume OK if can't parse
    
    def auto_install(self, dep_name: str, method: str = None) -> Dict[str, Any]:
        """
        Attempt to auto-install a dependency.
        Returns the command that should be run (for user confirmation).
        """
        instructions = self.get_install_instructions(dep_name)
        
        if "error" in instructions:
            return instructions
        
        if "bundled_with" in instructions:
            return self.auto_install(instructions["bundled_with"], method)
        
        # Get the install command
        method = method or instructions.get("recommended", "manual")
        commands = instructions.get("commands", {})
        
        if method not in commands:
            method = "manual"
        
        cmd = commands.get(method)
        
        if method == "manual":
            return {
                "status": "manual_required",
                "name": instructions["name"],
                "url": cmd,
                "message": f"Please install {instructions['name']} manually from: {cmd}"
            }
        
        return {
            "status": "ready",
            "name": instructions["name"],
            "method": method,
            "command": cmd,
            "message": f"Run this command to install {instructions['name']}: {cmd}"
        }
    
    def get_setup_report(self) -> Dict[str, Any]:
        """Generate a full setup report with all dependencies and recommendations"""
        all_deps = self.check_all()
        
        missing = []
        outdated = []
        ok = []
        
        for name, status in all_deps.items():
            if not status.get("installed"):
                missing.append({
                    "name": name,
                    "display_name": status.get("name", name),
                    "install": self.get_install_instructions(name)
                })
            elif not status.get("meets_minimum", True):
                outdated.append({
                    "name": name,
                    "display_name": status.get("name", name),
                    "current": status.get("version"),
                    "required": status.get("min_version"),
                    "install": self.get_install_instructions(name)
                })
            else:
                ok.append({
                    "name": name,
                    "display_name": status.get("name", name),
                    "version": status.get("version")
                })
        
        return {
            "platform": self.platform,
            "recommended_installer": self._get_recommended_installer(),
            "summary": {
                "ok": len(ok),
                "missing": len(missing),
                "outdated": len(outdated)
            },
            "ok": ok,
            "missing": missing,
            "outdated": outdated
        }
