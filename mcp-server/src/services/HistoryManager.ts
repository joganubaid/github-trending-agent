import fs from 'fs-extra';
import path from 'path';
import { subHours, parseISO } from 'date-fns';
import { logger } from '../utils/logger.js';

export interface DeploymentError {
  phase: string;
  message: string;
  suggestion: string;
}

export interface DeploymentLog {
  phase: string;
  message: string;
}

export interface DeploymentResult {
  repoName: string;
  status: 'success' | 'error' | 'pending';
  method: string;
  timestamp: string;
  logs: DeploymentLog[];
  errors: DeploymentError[];
  port?: number;
  envVarsUsed?: string[];
}

export class HistoryManager {
  private historyFile: string;
  private history: DeploymentResult[];

  constructor() {
    this.historyFile = path.join('C:\\github-trending-workspace', 'history.json');
    this.history = this.loadHistory();
  }

  private loadHistory(): DeploymentResult[] {
    try {
      if (fs.existsSync(this.historyFile)) {
        return fs.readJsonSync(this.historyFile);
      }
    } catch (error) {
      logger.error('Failed to load history', error);
    }
    return [];
  }

  private saveHistory(): void {
    try {
      fs.ensureDirSync(path.dirname(this.historyFile));
      fs.writeJsonSync(this.historyFile, this.history, { spaces: 2 });
    } catch (error) {
      logger.error('Failed to save history', error);
    }
  }

  addEntry(result: DeploymentResult): void {
    this.history.unshift(result); // Add to beginning
    
    // Keep only last 100 entries
    if (this.history.length > 100) {
      this.history = this.history.slice(0, 100);
    }
    
    this.saveHistory();
    logger.info(`Added history entry for ${result.repoName}`);
  }

  getHistory(limit: number = 50, status: string = 'all'): DeploymentResult[] {
    let filtered = this.history;

    if (status !== 'all') {
      filtered = filtered.filter(entry => entry.status === status);
    }

    return filtered.slice(0, limit);
  }

  filterNewRepos(repos: any[], hoursAgo: number = 48): any[] {
    const cutoffTime = subHours(new Date(), hoursAgo);
    const seenRepos = new Set(
      this.history
        .filter(entry => parseISO(entry.timestamp) > cutoffTime)
        .map(entry => entry.repoName)
    );

    return repos.filter(repo => {
      const repoName = repo.name || repo.url?.split('/').slice(-2).join('/');
      return !seenRepos.has(repoName);
    });
  }

  getStats() {
    const total = this.history.length;
    const successful = this.history.filter(e => e.status === 'success').length;
    const failed = this.history.filter(e => e.status === 'error').length;

    const methodCounts = this.history.reduce((acc, entry) => {
      acc[entry.method] = (acc[entry.method] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);

    return {
      total,
      successful,
      failed,
      successRate: total > 0 ? (successful / total * 100).toFixed(1) : '0',
      methodCounts,
    };
  }
}
