#!/usr/bin/env python3
"""
Example: Using the AI-Friendly Service Layer

This script demonstrates how to use the new service layer architecture
with structured responses.
"""

import json
from pathlib import Path
from core.models.config import AppConfig
from core.services.trending_service import TrendingService
from core.services.clone_service import CloneService
from core.services.build_service import BuildService
from core.models.response import ErrorCode


def example_trending_service():
    """Example: Fetch trending repositories"""
    print("\n" + "="*60)
    print("Example 1: Fetching Trending Repositories")
    print("="*60)
    
    service = TrendingService(language='python', since='daily')
    response = service.fetch(keywords=['ai', 'ml'], limit=3)
    
    if response.success:
        print(f"✅ Success! Found {response.data['count']} repositories")
        print(f"⏱️  Duration: {response.metadata.duration_ms}ms")
        
        for repo in response.data['repos'][:3]:
            print(f"\n  📦 {repo['name']}")
            print(f"     {repo['description'][:60]}...")
            print(f"     Language: {repo['language']}")
    else:
        print(f"❌ Error: {response.error_code.value}")
        print(f"   {response.error_message}")


def example_clone_service():
    """Example: Clone a repository (idempotent)"""
    print("\n" + "="*60)
    print("Example 2: Clone Service (Idempotent)")
    print("="*60)
    
    workspace = Path('/tmp/example-workspace')
    service = CloneService(workspace)
    
    # This is just a demo - we won't actually clone
    # Normally you would do:
    # response = service.clone(
    #     repo_url='https://github.com/owner/repo',
    #     repo_name='owner/repo'
    # )
    
    # Demonstrate the response format
    from core.models.response import AgentResponse
    
    # Simulate "already exists" response
    response = AgentResponse.ok(
        data={
            'action': 'already_exists',
            'repo_name': 'example/repo',
            'repo_path': str(workspace / 'example_repo'),
            'message': 'Repository already exists'
        },
        duration_ms=15
    )
    
    print(f"Response format:")
    print(json.dumps(response.to_dict(), indent=2))


def example_build_service():
    """Example: Detect project type and build"""
    print("\n" + "="*60)
    print("Example 3: Build Service - Available Tools")
    print("="*60)
    
    from core.models.response import AgentResponse
    
    service = BuildService()
    response = service.get_available_tools()
    
    if response.success:
        tools = response.data['tools']
        print(f"✅ Available build tools: {', '.join(tools)}")
        print(f"   Python: {response.data['python']}")
    
    # Demo: What detection would return
    print("\nExample project detection response:")
    demo_response = AgentResponse.ok(
        data={
            'type': 'nodejs',
            'setup_files': ['package.json'],
            'has_docker': True
        },
        duration_ms=5
    )
    print(json.dumps(demo_response.to_dict(), indent=2))


def example_config():
    """Example: Load and use configuration"""
    print("\n" + "="*60)
    print("Example 4: Type-Safe Configuration")
    print("="*60)
    
    try:
        config = AppConfig.load_from_file(Path('config.json'))
        
        print(f"✅ Config loaded successfully")
        print(f"\nAgent Settings:")
        print(f"  Max repos per run: {config.agent_settings.max_repos_per_run}")
        print(f"  Timeout: {config.agent_settings.timeout_seconds}s")
        print(f"  Workspace: {config.agent_settings.get_workspace_path()}")
        
        print(f"\nTrending Settings:")
        print(f"  Since: {config.trending_settings.since}")
        print(f"  Language: {config.trending_settings.language or 'All'}")
        print(f"  Keywords: {len(config.trending_settings.keywords)} keywords")
        
        print(f"\nProject Types:")
        types = config.project_types_to_process
        enabled = [name for name, enabled in types.model_dump().items() if enabled]
        print(f"  Enabled: {', '.join(enabled)}")
    
    except FileNotFoundError:
        print("⚠️  config.json not found - using defaults")


def example_error_handling():
    """Example: Error handling with structured responses"""
    print("\n" + "="*60)
    print("Example 5: Error Handling")
    print("="*60)
    
    from core.models.response import AgentResponse, ErrorCode
    
    # Simulate different error scenarios
    errors = [
        (ErrorCode.TIMEOUT, "Operation timed out after 300 seconds"),
        (ErrorCode.CLONE_FAILED, "Git clone failed: Permission denied"),
        (ErrorCode.BUILD_FAILED, "npm install failed: ENOENT"),
        (ErrorCode.RATE_LIMITED, "GitHub API rate limit exceeded")
    ]
    
    for error_code, message in errors:
        response = AgentResponse.error(
            code=error_code,
            message=message,
            duration_ms=100
        )
        
        print(f"\n{error_code.value}:")
        print(f"  Message: {response.error_message}")
        print(f"  Success: {response.success}")


if __name__ == '__main__':
    print("\n🤖 GitHub Trending Agent - Service Layer Examples")
    print("="*60)
    print("This demonstrates the new AI-friendly architecture")
    
    # Run examples
    example_config()
    example_trending_service()
    example_clone_service()
    example_build_service()
    example_error_handling()
    
    print("\n" + "="*60)
    print("✅ Examples completed!")
    print("\nFor more info, see: AI_FRIENDLY_ARCHITECTURE.md")
    print("="*60 + "\n")
