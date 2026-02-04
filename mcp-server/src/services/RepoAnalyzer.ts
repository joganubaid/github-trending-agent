import axios from 'axios';
import simpleGit from 'simple-git';
import fs from 'fs-extra';
import path from 'path';
import { logger } from '../utils/logger.js';

export interface NewDevGuide {
  repoName: string;
  whatItDoes: string;
  hardwareRequirements: string;
  riskLevel: 'low' | 'medium' | 'high';
  setupMethod: 'docker' | 'nodejs' | 'python' | 'go' | 'rust' | 'unknown';
  estimatedSetupTime: string;
  requiredEnvVars: string[];
  portUsed?: number;
  technicalDetails: {
    hasDocker: boolean;
    hasDockerCompose: boolean;
    hasPackageJson: boolean;
    hasRequirements: boolean;
    detectedLanguages: string[];
  };
}

export class RepoAnalyzer {
  private workspaceDir = 'C:\\github-trending-workspace';
  private ollamaUrl = 'http://localhost:11434';

  async analyze(repoUrl: string, useLocalLLM: boolean = true): Promise<NewDevGuide> {
    logger.info(`Analyzing repo: ${repoUrl}`);

    // Clone repo to temp directory
    const repoName = this.extractRepoName(repoUrl);
    const tempPath = path.join(this.workspaceDir, 'temp', repoName);

    try {
      // Clean up if exists
      await fs.remove(tempPath);
      await fs.ensureDir(tempPath);

      // Clone repository
      const git = simpleGit();
      await git.clone(repoUrl, tempPath, ['--depth', '1']);

      // Analyze file structure
      const technicalDetails = await this.analyzeStructure(tempPath);

      // Read README
      const readme = await this.readReadme(tempPath);

      // Generate guide using LLM or rules
      let guide: NewDevGuide;
      if (useLocalLLM) {
        guide = await this.generateGuideWithLLM(repoName, readme, technicalDetails);
      } else {
        guide = await this.generateGuideWithRules(repoName, readme, technicalDetails);
      }

      return guide;
    } catch (error) {
      logger.error('Error analyzing repo', error);
      throw error;
    } finally {
      // Clean up temp directory
      await fs.remove(tempPath).catch(() => {});
    }
  }

  private extractRepoName(url: string): string {
    const match = url.match(/github\.com\/(.+?)$/);
    return match ? match[1].replace('/', '_') : 'unknown';
  }

  private async analyzeStructure(repoPath: string) {
    const files = await fs.readdir(repoPath);
    const fileSet = new Set(files);

    const details = {
      hasDocker: fileSet.has('Dockerfile'),
      hasDockerCompose: fileSet.has('docker-compose.yml') || fileSet.has('docker-compose.yaml'),
      hasPackageJson: fileSet.has('package.json'),
      hasRequirements: fileSet.has('requirements.txt') || fileSet.has('pyproject.toml'),
      detectedLanguages: [] as string[],
    };

    // Detect languages
    if (details.hasPackageJson) details.detectedLanguages.push('JavaScript/TypeScript');
    if (details.hasRequirements) details.detectedLanguages.push('Python');
    if (fileSet.has('go.mod')) details.detectedLanguages.push('Go');
    if (fileSet.has('Cargo.toml')) details.detectedLanguages.push('Rust');

    return details;
  }

  private async readReadme(repoPath: string): Promise<string> {
    const readmeFiles = ['README.md', 'README.MD', 'readme.md', 'Readme.md'];
    
    for (const file of readmeFiles) {
      const readmePath = path.join(repoPath, file);
      if (await fs.pathExists(readmePath)) {
        return await fs.readFile(readmePath, 'utf-8');
      }
    }

    return 'No README found';
  }

  private async generateGuideWithLLM(
    repoName: string,
    readme: string,
    technical: any
  ): Promise<NewDevGuide> {
    try {
      // Check if Ollama is running
      await axios.get(`${this.ollamaUrl}/api/tags`);

      const prompt = `You are analyzing a GitHub repository for a new developer.

Repository: ${repoName}
Technical Info: ${JSON.stringify(technical)}

README (first 2000 chars):
${readme.substring(0, 2000)}

Please analyze this repo and provide:
1. What it does (2-3 sentences, beginner-friendly)
2. Hardware requirements (RAM, CPU, GPU if needed)
3. Risk level (low/medium/high based on system access, network calls, etc.)
4. Estimated setup time (e.g., "5-10 minutes")
5. Required environment variables (list any API keys or secrets mentioned)
6. Port it uses (if it's a web service)

Respond ONLY with valid JSON in this exact format:
{
  "whatItDoes": "...",
  "hardwareRequirements": "...",
  "riskLevel": "low|medium|high",
  "estimatedSetupTime": "...",
  "requiredEnvVars": ["KEY1", "KEY2"],
  "portUsed": 3000
}`;

      const response = await axios.post(`${this.ollamaUrl}/api/generate`, {
        model: 'llama3',
        prompt,
        stream: false,
      });

      const llmResponse = JSON.parse(response.data.response);

      return {
        repoName,
        whatItDoes: llmResponse.whatItDoes,
        hardwareRequirements: llmResponse.hardwareRequirements,
        riskLevel: llmResponse.riskLevel,
        setupMethod: this.detectSetupMethod(technical),
        estimatedSetupTime: llmResponse.estimatedSetupTime,
        requiredEnvVars: llmResponse.requiredEnvVars || [],
        portUsed: llmResponse.portUsed,
        technicalDetails: technical,
      };
    } catch (error) {
      logger.warn('Ollama not available, falling back to rule-based analysis', error);
      return this.generateGuideWithRules(repoName, readme, technical);
    }
  }

  private async generateGuideWithRules(
    repoName: string,
    readme: string,
    technical: any
  ): Promise<NewDevGuide> {
    // Rule-based analysis when LLM is not available
    const firstPara = readme.split('\n\n')[0] || 'A GitHub project';
    
    // Detect risk level based on keywords
    const riskKeywords = {
      high: ['root', 'sudo', 'admin', 'system32', 'kernel', 'driver'],
      medium: ['network', 'server', 'api', 'database', 'auth'],
    };

    let riskLevel: 'low' | 'medium' | 'high' = 'low';
    const readmeLower = readme.toLowerCase();
    
    if (riskKeywords.high.some(k => readmeLower.includes(k))) {
      riskLevel = 'high';
    } else if (riskKeywords.medium.some(k => readmeLower.includes(k))) {
      riskLevel = 'medium';
    }

    // Detect environment variables
    const envVarPattern = /([A-Z_]+_KEY|[A-Z_]+_TOKEN|[A-Z_]+_SECRET|API_KEY)/g;
    const envVars = [...new Set(readme.match(envVarPattern) || [])];

    // Detect port
    const portMatch = readme.match(/port[:\s]+(\d{4,5})/i) || 
                     readme.match(/localhost:(\d{4,5})/i);
    const port = portMatch ? parseInt(portMatch[1]) : undefined;

    return {
      repoName,
      whatItDoes: firstPara.substring(0, 200),
      hardwareRequirements: technical.detectedLanguages.includes('Python') 
        ? '4GB RAM, modern CPU' 
        : '2GB RAM, modern CPU',
      riskLevel,
      setupMethod: this.detectSetupMethod(technical),
      estimatedSetupTime: technical.hasDocker ? '5-10 minutes' : '10-15 minutes',
      requiredEnvVars: envVars,
      portUsed: port,
      technicalDetails: technical,
    };
  }

  private detectSetupMethod(technical: any): NewDevGuide['setupMethod'] {
    if (technical.hasDockerCompose || technical.hasDocker) return 'docker';
    if (technical.hasPackageJson) return 'nodejs';
    if (technical.hasRequirements) return 'python';
    if (technical.detectedLanguages.includes('Go')) return 'go';
    if (technical.detectedLanguages.includes('Rust')) return 'rust';
    return 'unknown';
  }
}
