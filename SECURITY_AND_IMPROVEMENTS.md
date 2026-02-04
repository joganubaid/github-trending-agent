# Security and Improvements Guide

This document describes the security improvements and enhancements made to the GitHub Trending Agent.

## Security Fixes

### 1. Command Injection Prevention

All repository URLs are now validated before being passed to subprocess commands:

```python
from utils.validation import validate_github_url, validate_repo_name

# URL must match: https://github.com/{owner}/{repo} or https://github.com/{owner}/{repo}.git
if not validate_github_url(repo_url):
    logger.error(f"Invalid GitHub URL: {repo_url}")
    return None

# Repository names must match: {owner}/{repo} with alphanumeric, hyphens, underscores, dots
if not validate_repo_name(repo_name):
    logger.error(f"Invalid repository name: {repo_name}")
    return None
```

### 2. Path Traversal Prevention

Repository names are sanitized before being used in file paths:

```python
from utils.validation import sanitize_path_component

# Removes path separators and dangerous characters
safe_name = sanitize_path_component(repo_name)
repo_path = workspace / safe_name
```

### 3. Input Validation

All URLs from scraped data are validated:

```python
if not validate_github_url(repo_url):
    logger.warning(f"Invalid URL from scraping: {repo_url}")
    continue
```

### 4. Proper Exception Handling

Replaced bare `except:` with specific exception types:

```python
# Before: except:
# After:
except (subprocess.SubprocessError, FileNotFoundError, OSError) as e:
    logger.debug(f"Error: {e}")
```

## Cross-Platform Support

### Platform-Specific Paths

Use `utils.platform` for cross-platform compatibility:

```python
from utils.platform import get_pip_path, get_default_workspace

# Automatically uses Scripts/pip.exe on Windows, bin/pip on Unix
pip_path = get_pip_path(venv_path)

# Uses appropriate workspace location per platform
workspace = get_default_workspace()
# Windows: %LOCALAPPDATA%/github-trending-workspace
# Unix: ~/.github-trending-workspace
```

### Configuration

The `config.json` now uses `null` for workspace_directory, which triggers automatic platform detection:

```json
{
  "agent_settings": {
    "workspace_directory": null,  // Auto-detect platform-specific path
    ...
  }
}
```

## Web Scraping Improvements

### GitHub API Fallback

If HTML scraping fails, the system automatically falls back to GitHub's REST API:

```python
try:
    repos = self._parse_trending(response.content)
    if not repos:
        return self._fetch_api_fallback(language, since, min_stars)
except Exception as e:
    logger.error(f"Scraping failed: {e}")
    return self._fetch_api_fallback(language, since, min_stars)
```

### Rate Limiting

Implements delays between requests to respect GitHub's rate limits:

```python
# 1-2 second delay between requests
time.sleep(self.rate_limit_delay)

# Checks rate limit headers
if 'X-RateLimit-Remaining' in response.headers:
    remaining = int(response.headers['X-RateLimit-Remaining'])
    if remaining < 10:
        time.sleep(self.rate_limit_delay * 2)
```

### Retry Logic with Exponential Backoff

Failed requests are retried with exponential backoff:

```python
for attempt in range(self.max_retries):
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        return response
    except requests.RequestException as e:
        if attempt < self.max_retries - 1:
            delay = self.retry_delay * (2 ** attempt)  # 2s, 4s, 8s
            time.sleep(delay)
```

### GitHub Token Support

Set the `GITHUB_TOKEN` environment variable for higher API rate limits:

```bash
export GITHUB_TOKEN=your_github_token
```

## Logging

### Configuration

Logging is now centralized and configurable via environment variable:

```bash
# Set log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
export LOG_LEVEL=INFO
```

### Log Files

Logs are written to `logs/agent.log` and console simultaneously:

```python
logging.basicConfig(
    level=getattr(logging, log_level, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'agent.log'),
        logging.StreamHandler()
    ]
)
```

## Testing

### Running Tests

```bash
# Run all tests
python -m unittest discover -s tests

# Run specific test file
python -m unittest tests.test_validation -v

# Run with coverage (requires pytest and pytest-cov)
pytest tests/ -v --cov=. --cov-report=term
```

### Test Structure

- `tests/test_validation.py` - URL and input validation tests
- `tests/test_agent.py` - GitHubTrendingAgent tests
- `tests/test_fetch_trending.py` - TrendingFetcher tests

## CI/CD

### GitHub Actions Workflow

The `.github/workflows/ci.yml` runs on every push and pull request:

1. **Linting** - Checks code quality with flake8
2. **Unit Tests** - Runs all tests with coverage reporting
3. **Security Scan** - Scans for vulnerabilities with Bandit and Safety

### Dependabot

Automatic dependency updates are configured in `.github/dependabot.yml`:

- Weekly updates for pip packages
- Weekly updates for GitHub Actions

## Migration Guide

### For Existing Users

1. **Update your code** to use the new imports:
   ```python
   from utils.validation import validate_github_url
   from utils.platform import get_default_workspace
   ```

2. **Update config.json**:
   ```json
   {
     "agent_settings": {
       "workspace_directory": null  // Let system auto-detect
     }
   }
   ```

3. **Set environment variables** (optional):
   ```bash
   export LOG_LEVEL=INFO
   export GITHUB_TOKEN=your_token  # For higher API rate limits
   ```

4. **Install new dependencies** (if any were added):
   ```bash
   pip install -r requirements.txt
   ```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) | `INFO` |
| `GITHUB_TOKEN` | GitHub personal access token for API authentication | None |

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
