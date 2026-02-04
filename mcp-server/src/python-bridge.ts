/**
 * Bridge to call Python core services from TypeScript
 */

import { spawn } from 'child_process';
import { AgentResponse } from './types/response.js';
import * as path from 'path';
import { fileURLToPath } from 'url';
import { dirname } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

export class PythonBridge {
  private pythonPath: string;
  private corePath: string;

  constructor(pythonPath = 'python', corePath?: string) {
    this.pythonPath = pythonPath;
    // Default to parent directory of mcp-server (repository root)
    this.corePath = corePath || path.resolve(__dirname, '..', '..', '..');
  }

  /**
   * Call a Python service method and return the AgentResponse
   */
  async callService(
    service: string,
    method: string,
    args: Record<string, any>,
    constructorArgs?: Record<string, any>
  ): Promise<AgentResponse> {
    return new Promise((resolve, reject) => {
      // Convert TypeScript args to Python kwargs format
      const argsJson = JSON.stringify(args);
      const constructorArgsStr = constructorArgs 
        ? this.formatConstructorArgs(constructorArgs)
        : this.getServiceConstructorArgs(service);
      
      const script = `
import sys
import json
sys.path.insert(0, '${this.corePath}')

try:
    from core.services.${service} import ${this.capitalize(service)}
    
    # Parse arguments
    args = json.loads('${argsJson.replace(/'/g, "\\'")}')
    
    # Create service instance
    service = ${this.capitalize(service)}(${constructorArgsStr})
    
    # Call method
    result = service.${method}(**args)
    
    # Convert to dict and print
    print(json.dumps(result.to_dict()))
except Exception as e:
    import traceback
    error_response = {
        "success": False,
        "error": {
            "code": "OPERATION_FAILED",
            "message": f"Python error: {str(e)}"
        },
        "data": None,
        "metadata": {
            "timestamp": "",
            "version": "1.0.0"
        }
    }
    print(json.dumps(error_response))
    sys.stderr.write(traceback.format_exc())
`;

      const process = spawn(this.pythonPath, ['-c', script]);
      let stdout = '';
      let stderr = '';

      process.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      process.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      process.on('close', (code) => {
        if (stdout.trim()) {
          try {
            const response = JSON.parse(stdout.trim());
            resolve(response);
          } catch (e) {
            reject(new Error(`Failed to parse Python response: ${stdout}\nStderr: ${stderr}`));
          }
        } else {
          reject(new Error(`Python process failed with code ${code}: ${stderr}`));
        }
      });

      process.on('error', (err) => {
        reject(new Error(`Failed to spawn Python process: ${err.message}`));
      });
    });
  }

  /**
   * Format constructor arguments as Python kwargs
   */
  private formatConstructorArgs(args: Record<string, any>): string {
    const parts = Object.entries(args).map(([key, value]) => {
      if (value === null) {
        return `${key}=None`;
      } else if (typeof value === 'string') {
        return `${key}='${value}'`;
      } else {
        return `${key}=${value}`;
      }
    });
    return parts.join(', ');
  }

  /**
   * Get constructor arguments for a service
   */
  private getServiceConstructorArgs(service: string): string {
    switch (service) {
      case 'trending_service':
        return '';  // TrendingService takes optional args
      case 'clone_service':
        return 'workspace="./repos"';
      case 'build_service':
        return '';
      case 'processor_service':
        return 'workspace="./repos"';
      default:
        return '';
    }
  }

  /**
   * Capitalize service name for Python class name
   * e.g., "trending_service" -> "TrendingService"
   */
  private capitalize(str: string): string {
    return str
      .split('_')
      .map(part => part.charAt(0).toUpperCase() + part.slice(1))
      .join('');
  }
}
