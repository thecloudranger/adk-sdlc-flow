"""
Interactive Agent Demo with ADK Development Features

This module demonstrates how to use ADK's built-in development and debugging features.

The Google ADK provides several ways to monitor and debug agents:
1. Development UI (web-based)
2. CLI with verbose output
3. Logging and tracing
4. Agent evaluation tools
"""

import os
from typing import Dict, Any
from dotenv import load_dotenv
from google import genai

load_dotenv()


class InteractiveAgentDemo:
    """
    Demonstrates ADK development features for monitoring agents.

    Note: The exact API for the development UI may vary based on ADK version.
    This is based on the ADK documentation and examples.
    """

    def __init__(self):
        self.client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
        self.model_name = os.getenv('MODEL_NAME', 'gemini-2.0-flash-exp')

    def create_monitored_agent(self):
        """
        Create an agent with monitoring enabled.

        ADK agents can be configured with:
        - Verbose output
        - Execution tracing
        - Tool call logging
        - Performance metrics
        """

        # Example of creating an agent with ADK
        # Note: Actual API depends on google-adk package version

        agent_config = {
            "name": "BRD Analyzer Agent",
            "model": self.model_name,
            "instruction": """You are a business requirements analyst.
            Parse BRD documents and extract structured information.""",

            # Monitoring configuration
            "verbose": True,  # Enable verbose logging
            "trace_enabled": True,  # Enable execution tracing
            "log_level": "DEBUG",  # Detailed logging

            # Performance settings
            "temperature": 0.7,
            "max_output_tokens": 2048,
        }

        return agent_config

    def run_with_tracing(self, input_text: str) -> Dict[str, Any]:
        """
        Run an agent operation with full tracing enabled.

        This captures:
        - Input/output
        - Tool calls
        - LLM prompts and responses
        - Timing information
        - Token usage
        """

        print("\n" + "="*70)
        print("🔍 Running Agent with Tracing Enabled")
        print("="*70)

        # Create prompt for the model
        prompt = f"""Analyze this requirement and extract key information:

{input_text}

Provide:
1. Main feature name
2. Priority level
3. Estimated complexity
4. Key technical considerations
"""

        print(f"\n📝 Prompt sent to {self.model_name}:")
        print("-" * 70)
        print(prompt)
        print("-" * 70)

        try:
            # Make API call with monitoring
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )

            # Extract response
            result_text = response.text if hasattr(response, 'text') else str(response)

            print(f"\n✓ Response received:")
            print("-" * 70)
            print(result_text)
            print("-" * 70)

            # Show usage metadata (if available)
            if hasattr(response, 'usage_metadata'):
                print(f"\n📊 Token Usage:")
                print(f"   Input tokens: {response.usage_metadata.prompt_token_count}")
                print(f"   Output tokens: {response.usage_metadata.candidates_token_count}")
                print(f"   Total tokens: {response.usage_metadata.total_token_count}")

            return {
                "success": True,
                "response": result_text,
                "prompt": prompt
            }

        except Exception as e:
            print(f"\n❌ Error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def demonstrate_tool_monitoring(self):
        """
        Demonstrate monitoring tool calls.

        Shows how to track:
        - Tool invocations
        - Parameters passed
        - Results returned
        - Execution time
        """

        print("\n" + "="*70)
        print("🛠️  Tool Call Monitoring Demo")
        print("="*70)

        from agents.tools.brd_parser import parse_brd
        import time

        print("\n📌 Calling tool: parse_brd")
        print("   Input: brds/sample_features.md")

        start_time = time.time()

        try:
            result = parse_brd("brds/sample_features.md")
            duration = time.time() - start_time

            print(f"\n✓ Tool execution complete")
            print(f"   Duration: {duration:.3f}s")
            print(f"\n   Results:")
            print(f"   - Title: {result['title']}")
            print(f"   - Features found: {result['total_features']}")
            print(f"   - File: {result['file_path']}")

            return result

        except Exception as e:
            duration = time.time() - start_time
            print(f"\n❌ Tool execution failed")
            print(f"   Duration: {duration:.3f}s")
            print(f"   Error: {e}")

            return None

    def show_agent_state(self):
        """
        Display current agent configuration and state.

        Useful for debugging and understanding agent behavior.
        """

        print("\n" + "="*70)
        print("📋 Agent System State")
        print("="*70)

        state = {
            "Configuration": {
                "Model": os.getenv('MODEL_NAME', 'gemini-2.0-flash-exp'),
                "Max Issues": os.getenv('MAX_ISSUES_PER_RUN', '3'),
                "Auto Commit": os.getenv('AUTO_COMMIT', 'true'),
                "Auto Push": os.getenv('AUTO_PUSH', 'true'),
            },
            "Credentials": {
                "GitHub Token": "✓ Set" if os.getenv('GITHUB_TOKEN') else "✗ Not Set",
                "GitHub Repo": os.getenv('GITHUB_REPO', '✗ Not Set'),
                "Google API Key": "✓ Set" if os.getenv('GOOGLE_API_KEY') else "✗ Not Set",
            },
            "Paths": {
                "Banking App": os.getenv('BANKING_APP_PATH', './banking-app'),
                "BRD Directory": "brds/",
            }
        }

        for section, values in state.items():
            print(f"\n{section}:")
            for key, value in values.items():
                print(f"  {key:20s}: {value}")

        print("\n" + "="*70)

    def interactive_session(self):
        """
        Run an interactive session for testing agents.

        This allows manual testing and exploration of agent capabilities.
        """

        print("\n" + "="*70)
        print("🎮 Interactive Agent Session")
        print("="*70)
        print("\nCommands:")
        print("  analyze <file>  - Analyze a BRD file")
        print("  trace <text>    - Run with tracing on text")
        print("  tools           - Test tool monitoring")
        print("  state           - Show agent state")
        print("  help            - Show this help")
        print("  quit            - Exit session")
        print("\n" + "="*70)

        while True:
            try:
                user_input = input("\n> ").strip()

                if not user_input:
                    continue

                parts = user_input.split(maxsplit=1)
                command = parts[0].lower()

                if command == 'quit':
                    print("\n👋 Goodbye!\n")
                    break

                elif command == 'help':
                    print("\nAvailable commands:")
                    print("  analyze <file>  - Analyze a BRD file")
                    print("  trace <text>    - Run with tracing on text")
                    print("  tools           - Test tool monitoring")
                    print("  state           - Show agent state")
                    print("  quit            - Exit")

                elif command == 'analyze':
                    if len(parts) < 2:
                        print("Usage: analyze <file>")
                    else:
                        from agents.brd_analyzer import BRDAnalyzerAgent
                        agent = BRDAnalyzerAgent()
                        result = agent.analyze_brd(parts[1])
                        print(f"\n✓ Analyzed: {result['title']}")
                        print(f"  Features: {result['total_features']}")

                elif command == 'trace':
                    if len(parts) < 2:
                        print("Usage: trace <text>")
                    else:
                        self.run_with_tracing(parts[1])

                elif command == 'tools':
                    self.demonstrate_tool_monitoring()

                elif command == 'state':
                    self.show_agent_state()

                else:
                    print(f"Unknown command: {command}")
                    print("Type 'help' for available commands")

            except KeyboardInterrupt:
                print("\n\n👋 Session interrupted\n")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")


def main():
    """Run the interactive demo."""
    demo = InteractiveAgentDemo()

    print("\n" + "="*70)
    print("🚀 ADK Interactive Agent Demo")
    print("="*70)

    # Show current state
    demo.show_agent_state()

    # Demonstrate tool monitoring
    demo.demonstrate_tool_monitoring()

    # Ask if user wants interactive session
    print("\n" + "="*70)
    response = input("\nStart interactive session? (y/n): ").strip().lower()

    if response == 'y':
        demo.interactive_session()
    else:
        # Run a quick trace demo
        print("\n Running quick trace demo...")
        demo.run_with_tracing("""
        Feature: User Authentication
        Priority: High
        User Story: As a user, I want to log in securely
        """)

    print("\n" + "="*70)
    print("Demo complete!")
    print("\nFor full ADK UI features, see: USING_ADK_PLAYGROUND.md")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
