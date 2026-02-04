/**
 * Basic integration tests for MCP server tools
 * 
 * These tests verify that the Python bridge and tool handlers work correctly.
 */

import { PythonBridge } from '../python-bridge.js';
import {
  handleFetchTrending,
  handleListAvailableTools
} from '../tools/handlers.js';

/**
 * Test the PythonBridge can call Python services
 */
async function testPythonBridge() {
  console.log('Testing PythonBridge...');
  const bridge = new PythonBridge();
  
  try {
    const result = await bridge.callService('build_service', 'get_available_tools', {});
    
    if (!result.success) {
      throw new Error(`Expected success, got error: ${result.error?.message}`);
    }
    
    if (!result.data || !result.data.python) {
      throw new Error('Expected python to be available');
    }
    
    console.log('✓ PythonBridge test passed');
    return true;
  } catch (error) {
    console.error('✗ PythonBridge test failed:', error);
    return false;
  }
}

/**
 * Test the handleListAvailableTools handler
 */
async function testListAvailableTools() {
  console.log('Testing handleListAvailableTools...');
  
  try {
    const result = await handleListAvailableTools();
    
    if (!result.success) {
      throw new Error(`Expected success, got error: ${result.error?.message}`);
    }
    
    if (!result.data || typeof result.data !== 'object') {
      throw new Error('Expected data to be an object');
    }
    
    console.log('✓ handleListAvailableTools test passed');
    console.log('  Available tools:', result.data.tools);
    return true;
  } catch (error) {
    console.error('✗ handleListAvailableTools test failed:', error);
    return false;
  }
}

/**
 * Test the handleFetchTrending handler
 */
async function testFetchTrending() {
  console.log('Testing handleFetchTrending...');
  
  try {
    const result = await handleFetchTrending({ 
      language: 'python', 
      since: 'daily', 
      limit: 2 
    });
    
    if (!result.success) {
      throw new Error(`Expected success, got error: ${result.error?.message}`);
    }
    
    if (!result.data || !result.data.repos || !Array.isArray(result.data.repos)) {
      throw new Error('Expected data.repos to be an array');
    }
    
    console.log('✓ handleFetchTrending test passed');
    console.log(`  Fetched ${result.data.repos.length} repositories`);
    return true;
  } catch (error) {
    console.error('✗ handleFetchTrending test failed:', error);
    return false;
  }
}

/**
 * Run all tests
 */
async function runTests() {
  console.log('\n=== MCP Server Integration Tests ===\n');
  
  const results = await Promise.all([
    testPythonBridge(),
    testListAvailableTools(),
    testFetchTrending()
  ]);
  
  const passed = results.filter(r => r).length;
  const total = results.length;
  
  console.log(`\n=== Results: ${passed}/${total} tests passed ===\n`);
  
  if (passed < total) {
    process.exit(1);
  }
}

// Run tests if this file is executed directly
runTests().catch(console.error);
