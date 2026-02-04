/**
 * TypeScript types matching Python core/models/response.py
 */

export enum ErrorCode {
  RATE_LIMITED = 'RATE_LIMITED',
  NETWORK_ERROR = 'NETWORK_ERROR',
  TIMEOUT = 'TIMEOUT',
  CLONE_FAILED = 'CLONE_FAILED',
  BUILD_FAILED = 'BUILD_FAILED',
  NOT_FOUND = 'NOT_FOUND',
  PERMISSION_DENIED = 'PERMISSION_DENIED',
  INVALID_URL = 'INVALID_URL',
  INVALID_INPUT = 'INVALID_INPUT',
  INVALID_CONFIG = 'INVALID_CONFIG',
  ALREADY_EXISTS = 'ALREADY_EXISTS',
  OPERATION_FAILED = 'OPERATION_FAILED',
  UNSUPPORTED_PROJECT_TYPE = 'UNSUPPORTED_PROJECT_TYPE'
}

export interface ResponseMetadata {
  timestamp: string;
  duration_ms?: number;
  version: string;
  cache_hit?: boolean;
}

export interface AgentError {
  code: string;
  message: string;
}

export interface AgentResponse<T = any> {
  success: boolean;
  error: AgentError | null;
  data: T | null;
  metadata: ResponseMetadata;
}

export interface Repository {
  name: string;
  url: string;
  description: string;
  language?: string;
  stars_today?: string;
  total_stars?: string;
  forks?: string;
  fetched_at: string;
}

export interface TrendingResponse {
  repos: Repository[];
  count: number;
  language?: string | null;
  since?: string;
  keywords?: string[] | null;
  filters_applied?: Record<string, any>;
}

export interface CloneResponse {
  action: 'cloned' | 'already_exists' | 'deleted';
  repo_name: string;
  repo_path: string;
  message: string;
}

export interface ProjectInfo {
  type: string;
  setup_files: string[];
  has_docker: boolean;
}

export interface BuildResponse {
  success: boolean;
  output?: string;
  skipped?: boolean;
  reason?: string;
}

export interface ProcessedRepo {
  name: string;
  url: string;
  description: string;
  language?: string;
  stars_today?: string;
  fetched_at: string;
  project_type: string;
  has_docker: boolean;
  state: string;
  setup_output?: string;
  errors?: string[];
}

export interface ProcessTrendingResponse {
  processed: ProcessedRepo[];
  failed: Array<{
    repo_name: string;
    error: string;
    stage: string;
  }>;
  skipped: string[];
  summary: {
    total_fetched: number;
    processed: number;
    failed: number;
    skipped: number;
    successful: number;
    build_failed: number;
  };
}

export interface RepoStateResponse {
  repo_name: string;
  current_state: string;
  history: Array<{
    state: string;
    timestamp: string;
    details?: string;
  }>;
}
