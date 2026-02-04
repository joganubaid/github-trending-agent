# Core Refactoring: AI-Friendly Architecture

## Overview

This document describes the new AI-friendly structured output and service layer architecture added to the GitHub Trending Agent.

## Key Features

### 1. Structured Response Format

All operations now return a consistent `AgentResponse` structure with:
- `success`: Boolean indicating operation success
- `error`: Object with `code` and `message` (null if successful)
- `data`: Operation-specific data
- `metadata`: Timestamp, duration, version, cache info

Example success response:
```json
{
  "success": true,
  "error": null,
  "data": {
    "repos": [...],
    "count": 10
  },
  "metadata": {
    "timestamp": "2026-02-04T07:09:16.910297",
    "duration_ms": 1250,
    "version": "1.0.0",
    "cache_hit": false
  }
}
```

Example error response:
```json
{
  "success": false,
  "error": {
    "code": "CLONE_FAILED",
    "message": "Git clone failed: Permission denied"
  },
  "data": null,
  "metadata": {
    "timestamp": "2026-02-04T07:09:16.910297",
    "duration_ms": 500,
    "version": "1.0.0",
    "cache_hit": false
  }
}
```

### 2. Error Codes

Standardized error codes for AI agents:
- `RATE_LIMITED`: API rate limit exceeded
- `NETWORK_ERROR`: Network connectivity issue
- `TIMEOUT`: Operation timed out
- `CLONE_FAILED`: Git clone failed
- `BUILD_FAILED`: Build/setup failed
- `NOT_FOUND`: Resource not found
- `PERMISSION_DENIED`: Permission denied
- `INVALID_URL`: Invalid URL format
- `INVALID_INPUT`: Invalid input parameter
- `INVALID_CONFIG`: Invalid configuration
- `ALREADY_EXISTS`: Resource already exists
- `OPERATION_FAILED`: General operation failure
- `UNSUPPORTED_PROJECT_TYPE`: Unsupported project type

### 3. Repository State Machine

Tracks repository processing through these states:
- `PENDING`: Initial state
- `FETCHING`: Fetching from GitHub
- `CLONING`: Cloning repository
- `CLONED`: Successfully cloned
- `DETECTING`: Detecting project type
- `BUILDING`: Building/installing dependencies
- `BUILD_SUCCESS`: Build successful
- `BUILD_FAILED`: Build failed
- `CLONE_FAILED`: Clone failed
- `SKIPPED`: Skipped (tool not available)
- `ERROR`: General error

### 4. Pydantic Configuration

Type-safe configuration with validation:

```python
from core.models.config import AppConfig

# Load from file
config = AppConfig.load_from_file(Path('config.json'))

# Access settings
print(config.agent_settings.max_repos_per_run)
print(config.trending_settings.since)

# Save to file
config.save_to_file(Path('config.json'))
```

Configuration structure:
```json
{
  "agent_settings": {
    "workspace_directory": null,
    "max_repos_per_run": 2,
    "timeout_seconds": 600,
    "cleanup_after_test": false
  },
  "trending_settings": {
    "language": null,
    "since": "daily",
    "keywords": ["llm", "ai", "ml"],
    "min_stars": 0
  },
  "project_types_to_process": {
    "nodejs": true,
    "python": true,
    "docker": true,
    "go": true,
    "rust": true
  },
  "notifications": {
    "enabled": false,
    "notify_on_success": true,
    "notify_on_failure": true
  }
}
```

### 5. Service Layer

Clean separation of concerns:

#### TrendingService
Fetch trending repositories:
```python
from core.services.trending_service import TrendingService

service = TrendingService(language='python', since='daily')
response = service.fetch(keywords=['ai', 'ml'], limit=10)

if response.success:
    repos = response.data['repos']
    print(f"Found {response.data['count']} repositories")
```

#### CloneService
Idempotent clone operations:
```python
from core.services.clone_service import CloneService

service = CloneService(workspace=Path('/workspace'))

# Clone (idempotent - won't fail if exists)
response = service.clone(
    repo_url='https://github.com/owner/repo',
    repo_name='owner/repo',
    force=False
)

if response.success:
    action = response.data['action']  # 'cloned' or 'already_exists'
    path = response.data['repo_path']
```

#### BuildService
Detect and build projects:
```python
from core.services.build_service import BuildService

service = BuildService()

# Detect project type
response = service.detect_project_type(repo_path)
project_type = response.data['type']  # nodejs, python, go, rust, docker

# Build project
response = service.build(repo_path, project_type, timeout=600)
if response.success:
    if response.data['skipped']:
        print(f"Skipped: {response.data['reason']}")
    else:
        print("Build successful!")
```

#### ProcessorService
Main orchestrator:
```python
from core.services.processor_service import ProcessorService

processor = ProcessorService(workspace=Path('/workspace'), timeout=600)

# Process trending repos
response = processor.process_trending(
    language='python',
    since='daily',
    limit=5,
    keywords=['ai', 'ml']
)

if response.success:
    summary = response.data['summary']
    print(f"Processed: {summary['processed']}")
    print(f"Successful: {summary['successful']}")
    print(f"Failed: {summary['failed']}")
```

## CLI Usage

### New CLI with Structured Output

```bash
# JSON output for AI agents
python agent.py --format json --limit 5

# Pretty output for humans (default)
python agent.py --format pretty --limit 5

# Filter by language
python agent.py --language python --since weekly

# Use custom config
python agent.py --config custom-config.json
```

### Legacy Mode (Backward Compatible)

```bash
# Run without arguments (uses legacy mode)
python agent.py

# Explicit legacy mode
python agent.py --legacy --repos-file trending_repos.json
```

## Cross-Platform Support

The refactoring includes full cross-platform support:

### Workspace Paths
- **Windows**: `%LOCALAPPDATA%\github-trending-workspace`
- **Unix/Linux/Mac**: `~/.github-trending-workspace`

### Virtual Environment
- **Windows**: `venv\Scripts\pip.exe`
- **Unix/Linux/Mac**: `venv/bin/pip`

## Code Examples

### Using AgentResponse

```python
from core.models.response import AgentResponse, ErrorCode

# Success
response = AgentResponse.ok(
    data={'repos': [...]},
    duration_ms=1500
)

# Error
response = AgentResponse.error(
    code=ErrorCode.TIMEOUT,
    message='Operation timed out after 300 seconds',
    duration_ms=300000
)

# Convert to dict for JSON serialization
json_data = response.to_dict()
```

### State Tracking

```python
from core.models.state import RepoStateTracker, RepoState

tracker = RepoStateTracker()

# Track transitions
tracker.transition('owner/repo', RepoState.PENDING)
tracker.transition('owner/repo', RepoState.CLONING)
tracker.transition('owner/repo', RepoState.BUILD_SUCCESS)

# Get current state
state = tracker.get_state('owner/repo')

# Get history
history = tracker.get_history('owner/repo')
for transition in history:
    print(f"{transition.from_state} -> {transition.to_state}")
```

### Complete Workflow

```python
from pathlib import Path
from core.models.config import AppConfig
from core.services.processor_service import ProcessorService

# Load config
config = AppConfig.load_from_file(Path('config.json'))

# Get workspace
workspace = config.agent_settings.get_workspace_path()

# Process repos
processor = ProcessorService(
    workspace=workspace,
    timeout=config.agent_settings.timeout_seconds
)

response = processor.process_trending(
    language=config.trending_settings.language,
    since=config.trending_settings.since,
    limit=config.agent_settings.max_repos_per_run,
    keywords=config.trending_settings.keywords
)

# Handle response
if response.success:
    print(f"Duration: {response.metadata.duration_ms}ms")
    print(f"Processed: {response.data['summary']['processed']}")
else:
    print(f"Error: {response.error_code.value}")
    print(f"Message: {response.error_message}")
```

## Testing

Run tests:
```bash
# All tests
python -m unittest discover tests

# Specific test file
python -m unittest tests.test_core_models

# Verbose output
python -m unittest tests.test_core_models -v
```

## Architecture

```
core/
├── __init__.py
├── models/
│   ├── __init__.py
│   ├── response.py      # AgentResponse, ErrorCode, ResponseMetadata
│   ├── state.py         # RepoState, StateTransition, RepoStateTracker
│   ├── config.py        # Pydantic configuration models
│   └── repo.py          # Repository, ProcessedRepository, Contributor
└── services/
    ├── __init__.py
    ├── trending_service.py   # Fetch trending repos
    ├── clone_service.py      # Clone operations
    ├── build_service.py      # Build/detect projects
    └── processor_service.py  # Main orchestrator
```

## Migration Guide

### For Existing Code

The refactoring maintains backward compatibility. Existing code continues to work:

```python
# Old way (still works)
agent = GitHubTrendingAgent()
agent.run('trending_repos.json')

# New way
agent = GitHubTrendingAgent()
response = agent.process_trending_with_services(
    limit=5,
    output_format='json'
)
```

### For New Code

Use the service layer directly:

```python
from core.services.processor_service import ProcessorService

processor = ProcessorService(workspace, timeout=600)
response = processor.process_trending(language='python', limit=10)
```

## Benefits

1. **AI-Friendly**: Consistent JSON structure for LLM parsing
2. **Type-Safe**: Pydantic validation prevents configuration errors
3. **Testable**: Service layer enables unit testing
4. **Maintainable**: Clear separation of concerns
5. **Cross-Platform**: Works on Windows, Linux, and macOS
6. **Backward Compatible**: Existing workflows continue to work
7. **Idempotent**: Safe to retry operations
8. **Observable**: State tracking and detailed metadata
