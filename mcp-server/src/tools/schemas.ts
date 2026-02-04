/**
 * Tool schema definitions for MCP server
 */

import { Tool } from '@modelcontextprotocol/sdk/types.js';

export const TOOL_SCHEMAS: Tool[] = [
  {
    name: 'fetch_trending',
    description: 'Fetch trending GitHub repositories with optional filters. Returns structured response with repos list.',
    inputSchema: {
      type: 'object',
      properties: {
        language: {
          type: 'string',
          description: 'Programming language filter (e.g., python, javascript, rust)'
        },
        since: {
          type: 'string',
          enum: ['daily', 'weekly', 'monthly'],
          description: 'Time period for trending (default: daily)'
        },
        limit: {
          type: 'number',
          description: 'Maximum number of repos to return (1-100, default: 10)'
        },
        min_stars: {
          type: 'number',
          description: 'Minimum star count filter (default: 0)'
        }
      }
    }
  },
  {
    name: 'clone_repo',
    description: 'Clone a GitHub repository to local workspace. Idempotent - returns already_exists if repo exists.',
    inputSchema: {
      type: 'object',
      properties: {
        repo_url: {
          type: 'string',
          description: 'Full GitHub repository URL (https://github.com/owner/repo)'
        },
        repo_name: {
          type: 'string',
          description: 'Repository name in owner/repo format'
        },
        force: {
          type: 'boolean',
          description: 'Force re-clone even if repo exists (default: false)'
        }
      },
      required: ['repo_url', 'repo_name']
    }
  },
  {
    name: 'analyze_repo',
    description: 'Analyze a cloned repository to detect project type, dependencies, and structure.',
    inputSchema: {
      type: 'object',
      properties: {
        repo_name: {
          type: 'string',
          description: 'Repository name in owner/repo format'
        }
      },
      required: ['repo_name']
    }
  },
  {
    name: 'build_repo',
    description: 'Build or setup a cloned repository based on its detected project type.',
    inputSchema: {
      type: 'object',
      properties: {
        repo_name: {
          type: 'string',
          description: 'Repository name in owner/repo format'
        },
        project_type: {
          type: 'string',
          enum: ['nodejs', 'python', 'go', 'rust', 'docker', 'auto'],
          description: 'Project type to build as (auto = detect automatically, default: auto)'
        }
      },
      required: ['repo_name']
    }
  },
  {
    name: 'get_repo_state',
    description: 'Get the current processing state and history of a repository.',
    inputSchema: {
      type: 'object',
      properties: {
        repo_name: {
          type: 'string',
          description: 'Repository name in owner/repo format'
        }
      },
      required: ['repo_name']
    }
  },
  {
    name: 'process_trending',
    description: 'Full pipeline: fetch trending repos, clone them, detect type, and build. Returns comprehensive results.',
    inputSchema: {
      type: 'object',
      properties: {
        language: {
          type: 'string',
          description: 'Programming language filter'
        },
        since: {
          type: 'string',
          enum: ['daily', 'weekly', 'monthly'],
          description: 'Time period for trending (default: daily)'
        },
        limit: {
          type: 'number',
          description: 'Maximum repos to process (1-10, default: 3, keep low for performance)'
        }
      }
    }
  },
  {
    name: 'list_available_tools',
    description: 'List all available build tools on the system (npm, docker, cargo, go, python).',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  },
  {
    name: 'delete_repo',
    description: 'Delete a cloned repository from the workspace.',
    inputSchema: {
      type: 'object',
      properties: {
        repo_name: {
          type: 'string',
          description: 'Repository name in owner/repo format'
        }
      },
      required: ['repo_name']
    }
  }
];
