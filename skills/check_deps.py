#!/usr/bin/env python3
"""
CLI Skill: Check and setup dependencies
Detects missing runtimes and provides install commands

Usage:
    python check_deps.py              # Full setup report
    python check_deps.py --for nodejs # Check for Node.js project
    python check_deps.py --install go # Get Go install command

Output formats: json, summary
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "api"))

from services.dependencies import DependencyService


def main():
    parser = argparse.ArgumentParser(description="Check and setup dependencies")
    parser.add_argument("--for", "-f", dest="project_type", 
                        help="Check deps for project type (nodejs, python-fastapi, docker, go, rust)")
    parser.add_argument("--check", "-c", help="Check specific dependency (node, python, go, rust, docker)")
    parser.add_argument("--install", "-i", help="Get install command for dependency")
    parser.add_argument("--format", choices=["json", "summary"], default="summary", help="Output format")
    
    args = parser.parse_args()
    
    service = DependencyService()
    
    # Check specific dependency
    if args.check:
        result = service.check_dependency(args.check)
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            if result.get("installed"):
                print(f"✅ {result['name']} v{result.get('version', '?')} - Installed")
                if not result.get("meets_minimum", True):
                    print(f"   ⚠️ Minimum required: {result.get('min_version')}")
            else:
                print(f"❌ {result.get('name', args.check)} - Not installed")
                print(f"   Error: {result.get('error')}")
        return
    
    # Get install instructions
    if args.install:
        result = service.auto_install(args.install)
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            if result.get("status") == "ready":
                print(f"📦 Install {result['name']} using {result['method']}:")
                print(f"   {result['command']}")
            elif result.get("status") == "manual_required":
                print(f"📦 {result['name']} requires manual installation:")
                print(f"   {result['url']}")
            else:
                print(f"❌ Error: {result.get('error') or result.get('message')}")
        return
    
    # Check for project type
    if args.project_type:
        result = service.check_for_project(args.project_type)
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            print(f"📦 Dependencies for {args.project_type}:\n")
            for name, status in result["dependencies"].items():
                if status.get("installed") and status.get("meets_minimum", True):
                    print(f"   ✅ {status['name']} v{status.get('version', '?')}")
                elif status.get("installed"):
                    print(f"   ⚠️ {status['name']} v{status.get('version')} (need {status.get('min_version')})")
                else:
                    print(f"   ❌ {status.get('name', name)} - Missing")
                    install = service.auto_install(name)
                    if install.get("command"):
                        print(f"      Install: {install['command']}")
            
            print()
            if result["all_satisfied"]:
                print("✅ All dependencies satisfied!")
            else:
                print("❌ Some dependencies are missing. Install them first.")
        return
    
    # Full setup report (default)
    report = service.get_setup_report()
    
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("=" * 50)
        print("🔧 DEPENDENCY CHECK REPORT")
        print("=" * 50)
        print(f"Platform: {report['platform']}")
        print(f"Recommended installer: {report['recommended_installer']}")
        print()
        
        print(f"Summary: ✅ {report['summary']['ok']} OK | ❌ {report['summary']['missing']} Missing | ⚠️ {report['summary']['outdated']} Outdated")
        print()
        
        if report['ok']:
            print("✅ Installed:")
            for dep in report['ok']:
                print(f"   • {dep['display_name']} v{dep.get('version', '?')}")
            print()
        
        if report['missing']:
            print("❌ Missing:")
            for dep in report['missing']:
                print(f"   • {dep['display_name']}")
                install = dep.get('install', {})
                cmds = install.get('commands', {})
                recommended = install.get('recommended', 'manual')
                if recommended in cmds:
                    print(f"     Install: {cmds[recommended]}")
            print()
        
        if report['outdated']:
            print("⚠️ Outdated:")
            for dep in report['outdated']:
                print(f"   • {dep['display_name']} v{dep['current']} (need {dep['required']})")
            print()
        
        print("=" * 50)
        print("Run 'python check_deps.py --install <name>' for install commands")


if __name__ == "__main__":
    main()
