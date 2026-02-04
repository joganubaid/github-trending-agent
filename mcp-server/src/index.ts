#!/usr/bin/env node
/**
 * GitHub Trending Agent - MCP Server
 * An intelligent agent that discovers, analyzes, and deploys trending repos
 * 
 * This version integrates with Python core services for all operations
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import { TOOL_SCHEMAS } from './tools/schemas.js';
import {
  handleFetchTrending,
  handleCloneRepo,
  handleAnalyzeRepo,
  handleBuildRepo,
  handleGetRepoState,
  handleProcessTrending,
  handleListAvailableTools,
  handleDeleteRepo
} from './tools/handlers.js';

class TrendingAgentServer {
  private server: Server;

  constructor() {
    this.server = new Server(
      {
        name: 'github-trending-agent',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
        },
      }
    );

    this.setupToolHandlers();
    this.setupErrorHandling();
  }

  private setupErrorHandling(): void {
    this.server.onerror = (error) => {
      console.error('[MCP Error]', error);
    };

    process.on('SIGINT', async () => {
      await this.server.close();
      process.exit(0);
    });
  }

  private setupToolHandlers(): void {
    // List available tools
    this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
      tools: TOOL_SCHEMAS,
    }));

    // Handle tool calls
    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      try {
        let result;

        switch (name) {
          case 'fetch_trending':
            result = await handleFetchTrending(args || {});
            break;

          case 'clone_repo':
            if (!args?.repo_url || !args?.repo_name) {
              return {
                content: [{
                  type: 'text',
                  text: JSON.stringify({
                    success: false,
                    error: {
                      code: 'INVALID_INPUT',
                      message: 'Missing required parameters: repo_url and repo_name'
                    },
                    data: null,
                    metadata: {
                      timestamp: new Date().toISOString(),
                      version: '1.0.0'
                    }
                  }, null, 2)
                }]
              };
            }
            result = await handleCloneRepo(args as { repo_url: string; repo_name: string; force?: boolean });
            break;

          case 'analyze_repo':
            if (!args?.repo_name) {
              return {
                content: [{
                  type: 'text',
                  text: JSON.stringify({
                    success: false,
                    error: {
                      code: 'INVALID_INPUT',
                      message: 'Missing required parameter: repo_name'
                    },
                    data: null,
                    metadata: {
                      timestamp: new Date().toISOString(),
                      version: '1.0.0'
                    }
                  }, null, 2)
                }]
              };
            }
            result = await handleAnalyzeRepo(args as { repo_name: string });
            break;

          case 'build_repo':
            if (!args?.repo_name) {
              return {
                content: [{
                  type: 'text',
                  text: JSON.stringify({
                    success: false,
                    error: {
                      code: 'INVALID_INPUT',
                      message: 'Missing required parameter: repo_name'
                    },
                    data: null,
                    metadata: {
                      timestamp: new Date().toISOString(),
                      version: '1.0.0'
                    }
                  }, null, 2)
                }]
              };
            }
            result = await handleBuildRepo(args as { repo_name: string; project_type?: string });
            break;

          case 'get_repo_state':
            if (!args?.repo_name) {
              return {
                content: [{
                  type: 'text',
                  text: JSON.stringify({
                    success: false,
                    error: {
                      code: 'INVALID_INPUT',
                      message: 'Missing required parameter: repo_name'
                    },
                    data: null,
                    metadata: {
                      timestamp: new Date().toISOString(),
                      version: '1.0.0'
                    }
                  }, null, 2)
                }]
              };
            }
            result = await handleGetRepoState(args as { repo_name: string });
            break;

          case 'process_trending':
            result = await handleProcessTrending(args || {});
            break;

          case 'list_available_tools':
            result = await handleListAvailableTools();
            break;

          case 'delete_repo':
            if (!args?.repo_name) {
              return {
                content: [{
                  type: 'text',
                  text: JSON.stringify({
                    success: false,
                    error: {
                      code: 'INVALID_INPUT',
                      message: 'Missing required parameter: repo_name'
                    },
                    data: null,
                    metadata: {
                      timestamp: new Date().toISOString(),
                      version: '1.0.0'
                    }
                  }, null, 2)
                }]
              };
            }
            result = await handleDeleteRepo(args as { repo_name: string });
            break;

          default:
            return {
              content: [{
                type: 'text',
                text: JSON.stringify({
                  success: false,
                  error: {
                    code: 'INVALID_INPUT',
                    message: `Unknown tool: ${name}`
                  },
                  data: null,
                  metadata: {
                    timestamp: new Date().toISOString(),
                    version: '1.0.0'
                  }
                }, null, 2)
              }]
            };
        }

        // Return the AgentResponse as formatted JSON
        return {
          content: [{
            type: 'text',
            text: JSON.stringify(result, null, 2)
          }]
        };

      } catch (error) {
        // Handle any unexpected errors
        const errorMessage = error instanceof Error ? error.message : String(error);
        return {
          content: [{
            type: 'text',
            text: JSON.stringify({
              success: false,
              error: {
                code: 'OPERATION_FAILED',
                message: `Tool execution failed: ${errorMessage}`
              },
              data: null,
              metadata: {
                timestamp: new Date().toISOString(),
                version: '1.0.0'
              }
            }, null, 2)
          }]
        };
      }
    });
  }

  async run(): Promise<void> {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('GitHub Trending Agent MCP server running on stdio');
  }
}

const server = new TrendingAgentServer();
server.run().catch(console.error);
