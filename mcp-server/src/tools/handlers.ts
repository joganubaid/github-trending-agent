/**
 * Tool handlers that call Python core services via PythonBridge
 */

import { PythonBridge } from '../python-bridge.js';
import {
  AgentResponse,
  TrendingResponse,
  CloneResponse,
  ProjectInfo,
  BuildResponse,
  ProcessTrendingResponse,
  RepoStateResponse
} from '../types/response.js';
import * as path from 'path';

const bridge = new PythonBridge();

export async function handleFetchTrending(args: {
  language?: string;
  since?: string;
  limit?: number;
  min_stars?: number;
}): Promise<AgentResponse<TrendingResponse>> {
  // Pass language and since to the service constructor, then call fetch with limit
  return bridge.callService(
    'trending_service',
    'fetch',
    {
      keywords: null,
      limit: args.limit || 10
    },
    {
      language: args.language || null,
      since: args.since || 'daily'
    }
  );
}

export async function handleCloneRepo(args: {
  repo_url: string;
  repo_name: string;
  force?: boolean;
}): Promise<AgentResponse<CloneResponse>> {
  return bridge.callService('clone_service', 'clone', {
    repo_url: args.repo_url,
    repo_name: args.repo_name,
    force: args.force || false
  });
}

export async function handleAnalyzeRepo(args: {
  repo_name: string;
}): Promise<AgentResponse<ProjectInfo>> {
  // Get the repo path
  const repoPath = path.join('./repos', args.repo_name.replace('/', '_'));
  
  return bridge.callService('build_service', 'detect_project_type', {
    repo_path: repoPath
  });
}

export async function handleBuildRepo(args: {
  repo_name: string;
  project_type?: string;
}): Promise<AgentResponse<BuildResponse>> {
  // Get the repo path
  const repoPath = path.join('./repos', args.repo_name.replace('/', '_'));
  
  return bridge.callService('build_service', 'build', {
    repo_path: repoPath,
    project_type: args.project_type || 'auto'
  });
}

export async function handleGetRepoState(args: {
  repo_name: string;
}): Promise<AgentResponse<RepoStateResponse>> {
  return bridge.callService('processor_service', 'get_state', {
    repo_name: args.repo_name
  });
}

export async function handleProcessTrending(args: {
  language?: string;
  since?: string;
  limit?: number;
}): Promise<AgentResponse<ProcessTrendingResponse>> {
  return bridge.callService('processor_service', 'process_trending', {
    language: args.language || null,
    since: args.since || 'daily',
    limit: args.limit || 3,
    keywords: null,
    skip_existing: true
  });
}

export async function handleListAvailableTools(): Promise<AgentResponse> {
  return bridge.callService('build_service', 'get_available_tools', {});
}

export async function handleDeleteRepo(args: {
  repo_name: string;
}): Promise<AgentResponse<CloneResponse>> {
  return bridge.callService('clone_service', 'delete', {
    repo_name: args.repo_name
  });
}
