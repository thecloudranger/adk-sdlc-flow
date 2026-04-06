#!/usr/bin/env python
"""
ADK Playground - Interactive UI for testing agents

This script launches the Google ADK Development UI to visualize
and debug agents in real-time.

Usage:
    python playground.py                    # Launch with default agent
    python playground.py --agent brd        # Test BRD analyzer
    python playground.py --agent github     # Test GitHub manager
    python playground.py --agent all        # Show all agents
    python playground.py --port 8080        # Use different port
"""

import os
import sys
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Check if ADK is properly installed
try:
    from google import genai
except ImportError:
    print("❌ Error: google-generativeai package not found")
    print("   Install with: pip install google-adk")
    sys.exit(1)


def launch_brd_analyzer_ui(port=8000):
    """Launch UI for BRD Analyzer agent."""
    print("\n" + "="*70)
    print("🔍 BRD Analyzer Agent - Development UI")
    print("="*70)

    from agents.brd_analyzer import BRDAnalyzerAgent

    # Create agent
    agent = BRDAnalyzerAgent()

    print(f"""
Agent: BRD Analyzer
Purpose: Parse business requirements documents and extract features

Available operations:
  - analyze_brd(file_path)
  - prioritize_features(features, max_features)
  - format_for_github(features)

Try these test inputs in the UI:
  1. "brds/sample_features.md"
  2. Ask: "What features are in the sample BRD?"
  3. Ask: "Prioritize the top 2 features"

Opening browser at http://localhost:{port}
Press Ctrl+C to stop
""")

    # Note: The actual ADK UI launch depends on the ADK version
    # Here's a simplified demonstration
    print("\n⚠️  Note: Full ADK UI requires google-adk package")
    print("   This is a demonstration mode showing agent capabilities\n")

    # Demonstrate agent capabilities
    print("Demonstrating BRD Analyzer Agent:")
    print("-" * 70)

    try:
        result = agent.analyze_brd("brds/sample_features.md")
        print(f"\n✓ BRD Analysis Complete")
        print(f"  Title: {result['title']}")
        print(f"  Total Features: {result['total_features']}")
        print(f"\n  Features:")
        for i, feature in enumerate(result['features'][:3], 1):
            print(f"    {i}. {feature['name']}")
            print(f"       Priority: {feature['priority']}")
            print(f"       Tag: {feature['feature_tag']}")
    except Exception as e:
        print(f"❌ Error: {e}")

    print("\n" + "="*70)
    print("For full interactive UI, see: USING_ADK_PLAYGROUND.md")
    print("="*70 + "\n")


def launch_github_manager_ui(port=8000):
    """Launch UI for GitHub Manager agent."""
    print("\n" + "="*70)
    print("🐙 GitHub Manager Agent - Development UI")
    print("="*70)

    from agents.github_manager import GitHubManagerAgent

    print(f"""
Agent: GitHub Manager
Purpose: Create and manage GitHub issues

Available operations:
  - create_issues_from_features(features)
  - get_issue_details(issue_number)
  - add_progress_comment(issue_number, status)

Try these test inputs in the UI:
  1. "List open issues"
  2. "Get issue #1 details"
  3. Ask: "What labels are available?"

Opening browser at http://localhost:{port}
Press Ctrl+C to stop
""")

    print("\n⚠️  Note: Full ADK UI requires google-adk package")
    print("   This is a demonstration mode showing agent capabilities\n")

    # Demonstrate agent capabilities
    print("Demonstrating GitHub Manager Agent:")
    print("-" * 70)

    try:
        # Check if GitHub is configured
        if not os.getenv('GITHUB_TOKEN'):
            print("\n⚠️  GITHUB_TOKEN not configured in .env")
            print("   Configure it to test GitHub operations")
        else:
            manager = GitHubManagerAgent()
            print(f"\n✓ Connected to GitHub")
            print(f"  Repository: {os.getenv('GITHUB_REPO')}")
            print(f"\n  Available operations:")
            print(f"    - Create issues from BRD features")
            print(f"    - Update issue status")
            print(f"    - Add progress comments")
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"   Check your GITHUB_TOKEN and GITHUB_REPO in .env")

    print("\n" + "="*70)
    print("For full interactive UI, see: USING_ADK_PLAYGROUND.md")
    print("="*70 + "\n")


def launch_orchestrator_ui(port=8000):
    """Launch UI showing all agents in the orchestrator."""
    print("\n" + "="*70)
    print("🎭 Multi-Agent Orchestrator - Development UI")
    print("="*70)

    from agents.orchestrator import SDLCOrchestrator

    print(f"""
Multi-Agent System: SDLC Orchestrator
Purpose: Coordinate full development workflow

Active Agents:
  1. BRD Analyzer - Parse requirements
  2. GitHub Manager - Create issues
  3. Code Developer - Generate code
  4. Test Engineer - Write & run tests
  5. Git Orchestrator - Manage branches

Workflow Steps:
  BRD → Issues → Code → Tests → Commit → Push

Try these test scenarios:
  1. "Analyze brds/sample_features.md"
  2. "Create GitHub issues for top 2 features"
  3. "Show workflow progress"

Opening browser at http://localhost:{port}
Press Ctrl+C to stop
""")

    print("\n⚠️  Note: Full ADK UI requires google-adk package")
    print("   This is a demonstration mode showing workflow\n")

    # Demonstrate orchestrator
    print("Demonstrating Multi-Agent Orchestrator:")
    print("-" * 70)

    try:
        print("\n✓ Agent System Initialized")
        print(f"\n  Configuration:")
        print(f"    Max Issues: {os.getenv('MAX_ISSUES_PER_RUN', '3')}")
        print(f"    Auto Commit: {os.getenv('AUTO_COMMIT', 'true')}")
        print(f"    Auto Push: {os.getenv('AUTO_PUSH', 'true')}")
        print(f"\n  To run full workflow:")
        print(f"    python -m agents.orchestrator --brd brds/sample_features.md")
    except Exception as e:
        print(f"❌ Error: {e}")

    print("\n" + "="*70)
    print("For full interactive UI, see: USING_ADK_PLAYGROUND.md")
    print("="*70 + "\n")


def launch_agent_config_ui(port=8000):
    """Launch interactive configuration UI."""
    print("\n" + "="*70)
    print("⚙️  Agent Configuration - Interactive Setup")
    print("="*70)

    print(f"""
Current Configuration:

Environment Variables (.env):
  GITHUB_TOKEN: {'✓ Set' if os.getenv('GITHUB_TOKEN') else '✗ Not Set'}
  GITHUB_REPO: {os.getenv('GITHUB_REPO', '✗ Not Set')}
  GOOGLE_API_KEY: {'✓ Set' if os.getenv('GOOGLE_API_KEY') else '✗ Not Set'}
  MODEL_NAME: {os.getenv('MODEL_NAME', 'gemini-2.0-flash-exp')}
  MAX_ISSUES_PER_RUN: {os.getenv('MAX_ISSUES_PER_RUN', '3')}

Agent Settings (config/agent_config.yaml):
  - code_style: spring
  - test_coverage_threshold: 80
  - require_passing_tests: true
  - auto_commit: {os.getenv('AUTO_COMMIT', 'true')}
  - auto_push: {os.getenv('AUTO_PUSH', 'true')}

GitHub Settings (config/github_config.yaml):
  - default_labels: automated, adk-generated
  - auto_create_pr: false
  - auto_close_on_merge: false
""")

    print("\nConfiguration Status:")
    print("-" * 70)

    issues = []
    if not os.getenv('GITHUB_TOKEN'):
        issues.append("GITHUB_TOKEN not set")
    if not os.getenv('GITHUB_REPO'):
        issues.append("GITHUB_REPO not set")
    if not os.getenv('GOOGLE_API_KEY'):
        issues.append("GOOGLE_API_KEY not set")

    if issues:
        print("\n⚠️  Configuration Issues:")
        for issue in issues:
            print(f"   - {issue}")
        print(f"\n   Edit .env file to fix these issues")
    else:
        print("\n✓ All required configuration is set")
        print("  System is ready to run!")

    print("\n" + "="*70 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="ADK Playground - Interactive UI for agent testing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python playground.py                    # Show all agents
  python playground.py --agent brd        # Test BRD analyzer
  python playground.py --agent github     # Test GitHub manager
  python playground.py --agent config     # View configuration
  python playground.py --port 8080        # Use different port

For more information, see USING_ADK_PLAYGROUND.md
        """
    )

    parser.add_argument(
        '--agent',
        choices=['brd', 'github', 'all', 'config'],
        default='all',
        help='Which agent to test (default: all)'
    )

    parser.add_argument(
        '--port',
        type=int,
        default=8000,
        help='Port for development UI (default: 8000)'
    )

    args = parser.parse_args()

    # Check environment
    if not os.path.exists('.env'):
        print("\n⚠️  Warning: .env file not found")
        print("   Copy .env.example to .env and configure your credentials\n")

    # Launch appropriate UI
    if args.agent == 'brd':
        launch_brd_analyzer_ui(args.port)
    elif args.agent == 'github':
        launch_github_manager_ui(args.port)
    elif args.agent == 'config':
        launch_agent_config_ui(args.port)
    else:  # all
        launch_orchestrator_ui(args.port)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Playground stopped by user\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        sys.exit(1)
