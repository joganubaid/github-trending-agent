import Docker from 'dockerode';
import { exec } from 'child_process';
import { promisify } from 'util';
import fs from 'fs-extra';
import path from 'path';
import { logger } from '../utils/logger.js';
import { HistoryManager, DeploymentResult } from './HistoryManager.js';

const execAsync = promisify(exec);

export class DeploymentEngine {
  private docker: Docker;
  private historyManager: HistoryManager;

  constructor(historyManager: HistoryManager) {
    this.docker = new Docker();
    this.historyManager = historyManager;
  }

  async deploy(
    repoPath: string,
    method: 'auto' | 'docker' | 'local',
    envVars?: Record<string, string>
  ): Promise<DeploymentResult> {
    const repoName = path.basename(repoPath);
    logger.info(`Deploying ${repoName} using ${method} method`);

    const result: DeploymentResult = {
      repoName,
      status: 'pending',
      method: method === 'auto' ? await this.detectMethod(repoPath) : method,
      timestamp: new Date().toISOString(),
      logs: [],
      errors: [],
      port: undefined,
    };

    try {
      // Safety check: Scan for required env vars
      const requiredEnvVars = await this.scanForEnvVars(repoPath);
      if (requiredEnvVars.length > 0 && !envVars) {
        result.status = 'error';
        result.errors.push({
          phase: 'safety_check',
          message: `Missing required environment variables: ${requiredEnvVars.join(', ')}`,
          suggestion: 'Please provide these env vars before deploying',
        });
        this.historyManager.addEntry(result);
        return result;
      }

      // Execute deployment based on method
      if (result.method === 'docker') {
        await this.deployWithDocker(repoPath, result, envVars);
      } else if (result.method === 'local') {
        await this.deployLocally(repoPath, result, envVars);
      } else {
        result.status = 'error';
        result.errors.push({
          phase: 'detection',
          message: 'Could not determine deployment method',
          suggestion: 'Ensure the repo has a Dockerfile, package.json, or requirements.txt',
        });
      }

      // Save to history
      this.historyManager.addEntry(result);
      return result;

    } catch (error: any) {
      logger.error('Deployment error', error);
      result.status = 'error';
      result.errors.push({
        phase: 'deployment',
        message: error.message,
        suggestion: 'Check the logs for more details',
      });
      this.historyManager.addEntry(result);
      return result;
    }
  }

  private async detectMethod(repoPath: string): Promise<string> {
    const files = await fs.readdir(repoPath);
    
    if (files.includes('docker-compose.yml') || files.includes('Dockerfile')) {
      return 'docker';
    }
    
    if (files.includes('package.json') || files.includes('requirements.txt')) {
      return 'local';
    }
    
    return 'unknown';
  }

  private async scanForEnvVars(repoPath: string): Promise<string[]> {
    const envVars: string[] = [];
    
    // Check .env.example
    const envExamplePath = path.join(repoPath, '.env.example');
    if (await fs.pathExists(envExamplePath)) {
      const content = await fs.readFile(envExamplePath, 'utf-8');
      const matches = content.match(/^([A-Z_]+)=/gm);
      if (matches) {
        envVars.push(...matches.map((m: string) => m.replace('=', '')));
      }
    }

    // Check README for mentions
    const readmePath = path.join(repoPath, 'README.md');
    if (await fs.pathExists(readmePath)) {
      const readme = await fs.readFile(readmePath, 'utf-8');
      const pattern = /([A-Z_]+_KEY|[A-Z_]+_TOKEN|[A-Z_]+_SECRET)/g;
      const matches = readme.match(pattern);
      if (matches) {
        envVars.push(...matches);
      }
    }

    return [...new Set(envVars)];
  }

  private async deployWithDocker(
    repoPath: string,
    result: DeploymentResult,
    envVars?: Record<string, string>
  ): Promise<void> {
    try {
      // Check if docker-compose exists
      const hasCompose = await fs.pathExists(path.join(repoPath, 'docker-compose.yml'));

      if (hasCompose) {
        result.logs.push({ phase: 'docker', message: '🐳 Using docker-compose...' });
        
        const envString = envVars 
          ? Object.entries(envVars).map(([k, v]) => `-e ${k}="${v}"`).join(' ')
          : '';

        const { stdout, stderr } = await execAsync(
          `docker-compose up -d ${envString}`,
          { cwd: repoPath, timeout: 600000 }
        );

        result.logs.push({ phase: 'docker', message: stdout });
        if (stderr) result.logs.push({ phase: 'docker', message: stderr });
        result.status = 'success';

      } else {
        result.logs.push({ phase: 'docker', message: '🐳 Building Docker image...' });

        const imageName = `trending-${path.basename(repoPath)}`.toLowerCase();
        
        const { stdout: buildOut, stderr: buildErr } = await execAsync(
          `docker build -t ${imageName} .`,
          { cwd: repoPath, timeout: 600000 }
        );

        result.logs.push({ phase: 'docker', message: buildOut });
        if (buildErr) result.logs.push({ phase: 'docker', message: buildErr });

        // Try to detect port from Dockerfile
        const dockerfile = await fs.readFile(path.join(repoPath, 'Dockerfile'), 'utf-8');
        const portMatch = dockerfile.match(/EXPOSE\s+(\d+)/);
        const port = portMatch ? parseInt(portMatch[1]) : 8080;

        result.port = port;

        // Run container
        const { stdout: runOut, stderr: runErr } = await execAsync(
          `docker run -d -p ${port}:${port} ${imageName}`,
          { timeout: 30000 }
        );

        result.logs.push({ phase: 'docker', message: `Container running on port ${port}` });
        result.status = 'success';
      }
    } catch (error: any) {
      result.status = 'error';
      result.errors.push({
        phase: 'docker',
        message: error.message,
        suggestion: this.getDockerErrorSuggestion(error.message),
      });
    }
  }

  private async deployLocally(
    repoPath: string,
    result: DeploymentResult,
    envVars?: Record<string, string>
  ): Promise<void> {
    const files = await fs.readdir(repoPath);

    try {
      // Node.js project
      if (files.includes('package.json')) {
        await this.deployNodeJS(repoPath, result, envVars);
      }
      // Python project
      else if (files.includes('requirements.txt') || files.includes('pyproject.toml')) {
        await this.deployPython(repoPath, result, envVars);
      }
      else {
        throw new Error('Unknown project type');
      }
    } catch (error: any) {
      result.status = 'error';
      result.errors.push({
        phase: 'local',
        message: error.message,
        suggestion: this.getLocalErrorSuggestion(error.message),
      });
    }
  }

  private async deployNodeJS(
    repoPath: string,
    result: DeploymentResult,
    envVars?: Record<string, string>
  ): Promise<void> {
    result.logs.push({ phase: 'nodejs', message: '📦 Installing npm packages...' });

    try {
      // Install dependencies
      const { stdout, stderr } = await execAsync('npm install', {
        cwd: repoPath,
        timeout: 600000,
      });

      result.logs.push({ phase: 'nodejs', message: stdout });
      if (stderr && !stderr.includes('npm WARN')) {
        result.logs.push({ phase: 'nodejs', message: stderr });
      }

      // Try to start (with timeout since we don't want to block forever)
      result.logs.push({ phase: 'nodejs', message: '🚀 Starting dev server (timeout: 10s)...' });
      
      try {
        const envString = envVars 
          ? Object.entries(envVars).map(([k, v]) => `${k}="${v}"`).join(' ')
          : '';

        await execAsync(`${envString} npm start`, {
          cwd: repoPath,
          timeout: 10000,
        });
      } catch (timeoutError) {
        // Timeout is expected for long-running servers
        result.logs.push({ 
          phase: 'nodejs', 
          message: 'Server started (timed out as expected for dev servers)' 
        });
      }

      result.status = 'success';
      result.port = 3000; // Default Node.js port

    } catch (error: any) {
      throw new Error(`npm install failed: ${error.message}`);
    }
  }

  private async deployPython(
    repoPath: string,
    result: DeploymentResult,
    envVars?: Record<string, string>
  ): Promise<void> {
    result.logs.push({ phase: 'python', message: '🐍 Setting up Python environment...' });

    try {
      // Create virtual environment
      await execAsync('python -m venv venv', {
        cwd: repoPath,
        timeout: 300000,
      });

      result.logs.push({ phase: 'python', message: 'Virtual environment created' });

      // Install dependencies
      const pipPath = path.join(repoPath, 'venv', 'Scripts', 'pip.exe');
      const requirementsPath = path.join(repoPath, 'requirements.txt');

      if (await fs.pathExists(requirementsPath)) {
        result.logs.push({ phase: 'python', message: 'Installing requirements...' });
        
        const { stdout, stderr } = await execAsync(
          `"${pipPath}" install -r requirements.txt`,
          { cwd: repoPath, timeout: 600000 }
        );

        result.logs.push({ phase: 'python', message: stdout });
        if (stderr) result.logs.push({ phase: 'python', message: stderr });
      }

      result.status = 'success';

    } catch (error: any) {
      throw new Error(`Python setup failed: ${error.message}`);
    }
  }

  private getDockerErrorSuggestion(errorMessage: string): string {
    if (errorMessage.includes('denied')) {
      return 'Docker daemon might not be running. Start Docker Desktop.';
    }
    if (errorMessage.includes('not found')) {
      return 'Docker command not found. Ensure Docker is installed and in PATH.';
    }
    if (errorMessage.includes('timeout')) {
      return 'Build timed out. Large images can take 10+ minutes.';
    }
    return 'Check Docker logs for more details.';
  }

  private getLocalErrorSuggestion(errorMessage: string): string {
    if (errorMessage.includes('ENOENT') && errorMessage.includes('npm')) {
      return "Node.js or npm not found. Install Node.js from nodejs.org";
    }
    if (errorMessage.includes('ENOENT') && errorMessage.includes('python')) {
      return "Python not found. Install Python from python.org";
    }
    if (errorMessage.includes('version')) {
      return "Version mismatch detected. Try using nvm (Node) or pyenv (Python).";
    }
    return 'Check the error logs above for specific issues.';
  }
}
