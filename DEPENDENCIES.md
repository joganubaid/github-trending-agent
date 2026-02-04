# 📦 Dependencies & Prerequisites

This document lists all optional dependencies needed to run different types of trending repositories.

## Quick Dependency Check

```bash
# Check all dependencies
python skills/check_deps.py

# Check for specific project type
python skills/check_deps.py --for nodejs
python skills/check_deps.py --for python-fastapi
python skills/check_deps.py --for docker

# Get install command for missing dependency
python skills/check_deps.py --install go
```

---

## Required Dependencies by Project Type

### Node.js Projects
| Dependency | Required | Install (Windows) |
|------------|----------|-------------------|
| Node.js 16+ | ✅ | `winget install OpenJS.NodeJS.LTS` |
| npm | ✅ | Comes with Node.js |

### Python Projects (FastAPI, Flask, Streamlit, Gradio)
| Dependency | Required | Install (Windows) |
|------------|----------|-------------------|
| Python 3.8+ | ✅ | `winget install Python.Python.3.11` |
| pip | ✅ | Comes with Python |

### Go Projects
| Dependency | Required | Install (Windows) |
|------------|----------|-------------------|
| Go 1.20+ | ✅ | `winget install GoLang.Go` |

### Rust Projects
| Dependency | Required | Install (Windows) |
|------------|----------|-------------------|
| Rust/Cargo | ✅ | `winget install Rustlang.Rustup` |

### Docker Projects
| Dependency | Required | Install (Windows) |
|------------|----------|-------------------|
| Docker Desktop | ✅ | `winget install Docker.DockerDesktop` |

---

## Windows Installation Commands

### Using winget (Recommended)
```powershell
# Node.js
winget install OpenJS.NodeJS.LTS

# Python
winget install Python.Python.3.11

# Go
winget install GoLang.Go

# Rust
winget install Rustlang.Rustup

# Docker
winget install Docker.DockerDesktop

# Git
winget install Git.Git
```

### Using Chocolatey
```powershell
# Install Chocolatey first: https://chocolatey.org/install
choco install nodejs-lts python golang rust docker-desktop git
```

### Using Scoop
```powershell
# Install Scoop first: https://scoop.sh/
scoop install nodejs-lts python go rust git
```

---

## macOS Installation Commands

### Using Homebrew (Recommended)
```bash
# Install Homebrew first: https://brew.sh/
brew install node python go rustup-init git
brew install --cask docker
```

---

## Linux Installation Commands

### Using apt (Ubuntu/Debian)
```bash
# Node.js (via NodeSource)
curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
sudo apt install nodejs

# Python
sudo apt install python3 python3-pip

# Go
sudo apt install golang

# Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Docker
curl -fsSL https://get.docker.com | sh

# Git
sudo apt install git
```

---

## Auto-Detection in Runner

When you run a project, the runner automatically:

1. **Detects project type** from files (package.json, requirements.txt, etc.)
2. **Checks dependencies** for that project type
3. **Provides install commands** if dependencies are missing
4. **Installs project-specific packages** (npm install, pip install, etc.)
5. **Starts the dev server** and returns the preview URL

### Example Flow

```
You: Run owner/repo

Agent checks:
├── Detected: nodejs project
├── Checking: node... ✅ v20.10.0
├── Checking: npm... ✅ v10.2.3
├── Installing: npm install... ✅
├── Starting: npm run dev... ✅
└── Preview: http://localhost:3000
```

If Node.js was missing:
```
Agent checks:
├── Detected: nodejs project
├── Checking: node... ❌ Not found
└── Missing dependency! Install with:
    winget install OpenJS.NodeJS.LTS
```

---

## Environment Variables

Some dependencies require environment variables. After installation, you may need to:

### Go
```powershell
# Add to PATH (usually automatic)
$env:GOROOT = "C:\Program Files\Go"
$env:GOPATH = "$HOME\go"
$env:PATH += ";$env:GOROOT\bin;$env:GOPATH\bin"
```

### Rust
```powershell
# Run after rustup install
rustup default stable
```

### Docker
Make sure Docker Desktop is running before using Docker projects.

---

## Verifying Installation

```bash
# Node.js
node --version
npm --version

# Python
python --version
pip --version

# Go
go version

# Rust
cargo --version

# Docker
docker --version

# Git
git --version
```

---

## Troubleshooting

### "Command not found" after installation
- Restart your terminal/PowerShell
- Check if the install directory is in your PATH
- Log out and log back in (for system-wide PATH changes)

### Docker: "Cannot connect to Docker daemon"
- Make sure Docker Desktop is running
- On Linux: `sudo systemctl start docker`

### Permission errors on Linux
- Add your user to the docker group: `sudo usermod -aG docker $USER`
- Log out and back in

### Node.js: npm permission errors
- Use a Node version manager like nvm
- Or fix npm permissions: https://docs.npmjs.com/resolving-eacces-permissions-errors
