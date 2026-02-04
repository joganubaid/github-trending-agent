# MCP Server - Core Services Integration

This MCP (Model Context Protocol) server provides AI-friendly access to the GitHub Trending Agent's core services. It uses structured `AgentResponse` format for all operations and integrates with Python core services via a TypeScript bridge.

## Architecture

### Components

1. **TypeScript Types** (`src/types/response.ts`)
   - Mirrors Python `AgentResponse` structure
   - Provides type safety for all tool responses
   - Includes error codes, metadata, and data types

2. **Python Bridge** (`src/python-bridge.ts`)
   - Executes Python core services from TypeScript
   - Handles service instantiation with constructor arguments
   - Returns structured `AgentResponse` objects

3. **Tool Schemas** (`src/tools/schemas.ts`)
   - Defines all available MCP tools
   - Provides JSON Schema for inputs
   - Documents tool capabilities

4. **Tool Handlers** (`src/tools/handlers.ts`)
   - Implements tool logic using Python bridge
   - Maps MCP tool calls to Python services
   - Handles parameter validation

5. **Main Server** (`src/index.ts`)
   - Registers tools with MCP SDK
   - Routes tool calls to handlers
   - Provides error handling

## Available Tools

### `fetch_trending`
Fetch trending GitHub repositories with filters.

**Parameters:**
- `language` (optional): Programming language filter (e.g., "python", "javascript")
- `since` (optional): Time period - "daily", "weekly", or "monthly" (default: "daily")
- `limit` (optional): Maximum repos to return, 1-100 (default: 10)
- `min_stars` (optional): Minimum star count filter (default: 0)

**Returns:** List of trending repositories with metadata.

### `clone_repo`
Clone a GitHub repository (idempotent operation).

**Parameters:**
- `repo_url` (required): Full GitHub repository URL
- `repo_name` (required): Repository name in "owner/repo" format
- `force` (optional): Force re-clone if exists (default: false)

**Returns:** Clone status (cloned, already_exists, or deleted).

### `analyze_repo`
Analyze a repository to detect project type and structure.

**Parameters:**
- `repo_name` (required): Repository name in "owner/repo" format

**Returns:** Project type, detected setup files, Docker availability.

### `build_repo`
Build/setup a repository based on its project type.

**Parameters:**
- `repo_name` (required): Repository name in "owner/repo" format
- `project_type` (optional): Project type - "nodejs", "python", "go", "rust", "docker", or "auto" (default: "auto")

**Returns:** Build status, output, and any errors.

### `get_repo_state`
Get the current processing state and history of a repository.

**Parameters:**
- `repo_name` (required): Repository name in "owner/repo" format

**Returns:** Current state, state history with timestamps.

### `process_trending`
Full pipeline: fetch, clone, analyze, and build trending repositories.

**Parameters:**
- `language` (optional): Programming language filter
- `since` (optional): Time period - "daily", "weekly", or "monthly" (default: "daily")
- `limit` (optional): Maximum repos to process, 1-10 (default: 3)

**Returns:** Comprehensive processing results including successes, failures, and summary.

### `list_available_tools`
List all build tools available on the system.

**Parameters:** None

**Returns:** List of available tools (npm, docker, cargo, go, python).

### `delete_repo`
Delete a cloned repository from the workspace.

**Parameters:**
- `repo_name` (required): Repository name in "owner/repo" format

**Returns:** Deletion status.

## Response Format

All tools return a consistent `AgentResponse` structure:

```json
{
  "success": true,
  "error": null,
  "data": { ... },
  "metadata": {
    "timestamp": "2026-02-04T07:36:00.283286",
    "duration_ms": 2189,
    "version": "1.0.0",
    "cache_hit": false
  }
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "CLONE_FAILED",
    "message": "Git clone failed: Permission denied"
  },
  "data": null,
  "metadata": {
    "timestamp": "2026-02-04T07:36:00.283286",
    "duration_ms": 500,
    "version": "1.0.0",
    "cache_hit": false
  }
}
```

## Error Codes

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

## Building and Running

### Prerequisites
- Node.js 20+
- Python 3.12+
- TypeScript 5+
- Python dependencies installed (`pip install -r ../requirements.txt`)

### Build
```bash
npm install
npm run build
```

### Run
```bash
npm start
```

### Test
```bash
npm test
```

## Development

### File Structure
```
mcp-server/
├── src/
│   ├── index.ts              # Main server
│   ├── python-bridge.ts      # Python integration
│   ├── types/
│   │   └── response.ts       # TypeScript types
│   ├── tools/
│   │   ├── schemas.ts        # Tool definitions
│   │   └── handlers.ts       # Tool implementations
│   └── __tests__/
│       └── tools.test.ts     # Integration tests
├── package.json
└── tsconfig.json
```

### Adding New Tools

1. Add type definitions in `src/types/response.ts`
2. Add tool schema in `src/tools/schemas.ts`
3. Add handler function in `src/tools/handlers.ts`
4. Register tool in `src/index.ts`
5. Add test in `src/__tests__/tools.test.ts`

### Python Bridge Usage

```typescript
import { PythonBridge } from './python-bridge.js';

const bridge = new PythonBridge();

// Call a service
const result = await bridge.callService(
  'build_service',           // Service name
  'get_available_tools',     // Method name
  {},                        // Method arguments
  {}                         // Optional constructor arguments
);
```

## Integration with Python Core Services

The MCP server uses the following Python services from `core/services/`:

- `TrendingService`: Fetch trending repositories
- `CloneService`: Clone and manage repositories
- `BuildService`: Detect and build projects
- `ProcessorService`: Orchestrate full processing pipeline

Each service returns `AgentResponse` objects that are automatically serialized to JSON and parsed by the TypeScript bridge.

## License

MIT
