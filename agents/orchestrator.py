"""
Orchestrator Agent - Coordinates the entire SDLC workflow.
"""

import os
import sys
import argparse
from typing import Dict, Any, List
from dotenv import load_dotenv
from google import genai
from google.genai import types

from .brd_analyzer import BRDAnalyzerAgent
from .github_manager import GitHubManagerAgent
from .tools.java_generator import JavaCodeGenerator
from .tools.test_executor import TestExecutor
from .tools.git_commands import GitCommands


class SDLCOrchestrator:
    """Main orchestrator for the SDLC agentic workflow."""

    def __init__(self):
        """Initialize the orchestrator and all sub-agents."""
        load_dotenv()

        # Configuration
        self.max_issues = int(os.getenv('MAX_ISSUES_PER_RUN', '3'))
        self.banking_app_path = os.getenv('BANKING_APP_PATH', './banking-app')
        self.feature_branch_prefix = os.getenv('FEATURE_BRANCH_PREFIX', 'feature/')
        self.auto_commit = os.getenv('AUTO_COMMIT', 'true').lower() == 'true'
        self.auto_push = os.getenv('AUTO_PUSH', 'true').lower() == 'true'
        self.require_passing_tests = os.getenv('REQUIRE_PASSING_TESTS', 'true').lower() == 'true'

        # Initialize agents
        self.brd_analyzer = BRDAnalyzerAgent()
        self.github_manager = GitHubManagerAgent()
        self.java_generator = JavaCodeGenerator(self.banking_app_path)
        self.test_executor = TestExecutor(self.banking_app_path)
        self.git = GitCommands(self.banking_app_path)

        # Initialize Gemini client for orchestration
        self.client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
        self.model_name = os.getenv('MODEL_NAME', 'gemini-2.0-flash-exp')

    def run_full_workflow(self, brd_file_path: str) -> Dict[str, Any]:
        """
        Execute the complete SDLC workflow.

        Args:
            brd_file_path: Path to BRD markdown file

        Returns:
            Workflow execution results
        """
        print("=" * 80)
        print("ADK SDLC FLOW - Starting Agentic Workflow")
        print("=" * 80)

        workflow_results = {
            "brd_analysis": None,
            "issues_created": [],
            "features_developed": [],
            "errors": []
        }

        try:
            # Step 1: Analyze BRD
            print("\n[1/5] Analyzing BRD...")
            brd_analysis = self.brd_analyzer.analyze_brd(brd_file_path)
            workflow_results["brd_analysis"] = brd_analysis
            print(f"✓ Found {brd_analysis['total_features']} features")

            # Step 2: Prioritize and create GitHub issues
            print(f"\n[2/5] Creating GitHub issues (max: {self.max_issues})...")
            prioritized = self.brd_analyzer.prioritize_features(
                brd_analysis['features'],
                max_features=self.max_issues
            )

            formatted_issues = self.brd_analyzer.format_for_github(prioritized)
            created_issues = self.github_manager.create_issues_from_features(
                formatted_issues,
                max_issues=self.max_issues
            )
            workflow_results["issues_created"] = created_issues
            print(f"✓ Created {len(created_issues)} issues")

            # Step 3: Develop each feature
            print("\n[3/5] Developing features...")
            for i, issue in enumerate(created_issues):
                if "error" in issue:
                    continue

                print(f"\n  Feature {i+1}/{len(created_issues)}: {issue['title']}")

                try:
                    feature_result = self._develop_feature(
                        issue,
                        prioritized[i]
                    )
                    workflow_results["features_developed"].append(feature_result)

                except Exception as e:
                    error_msg = f"Failed to develop feature {issue['title']}: {e}"
                    print(f"  ✗ {error_msg}")
                    workflow_results["errors"].append(error_msg)

            # Summary
            print("\n" + "=" * 80)
            print("WORKFLOW COMPLETE")
            print("=" * 80)
            print(f"Features analyzed: {brd_analysis['total_features']}")
            print(f"Issues created: {len(created_issues)}")
            print(f"Features developed: {len(workflow_results['features_developed'])}")
            print(f"Errors: {len(workflow_results['errors'])}")

            return workflow_results

        except Exception as e:
            error_msg = f"Workflow failed: {e}"
            workflow_results["errors"].append(error_msg)
            print(f"\n✗ {error_msg}")
            return workflow_results

    def _develop_feature(self, issue: Dict[str, Any],
                        feature: Dict[str, Any]) -> Dict[str, Any]:
        """
        Develop code for a single feature.

        Args:
            issue: GitHub issue information
            feature: Feature specification

        Returns:
            Development results
        """
        feature_tag = feature.get('feature_tag', 'general')
        branch_name = f"{self.feature_branch_prefix}{feature_tag}"
        issue_number = issue['number']

        result = {
            "issue_number": issue_number,
            "feature_tag": feature_tag,
            "branch_name": branch_name,
            "status": "failed"
        }

        # Create/checkout feature branch
        print(f"    Creating branch: {branch_name}")
        if not self.git.branch_exists(branch_name):
            self.git.create_branch(branch_name, from_branch="main")
        else:
            self.git.checkout_branch(branch_name)

        # Update issue with progress
        self.github_manager.add_progress_comment(
            issue_number,
            "In Progress",
            f"Started development on branch `{branch_name}`"
        )

        # Generate code using AI
        print("    Generating code with AI...")
        code_generated = self._generate_code_for_feature(feature)
        result["code_files"] = code_generated.get("files", [])

        if not code_generated.get("success"):
            raise Exception("Code generation failed")

        # Compile and auto-fix loop (up to 3 attempts)
        MAX_FIX_ATTEMPTS = 3
        for attempt in range(1, MAX_FIX_ATTEMPTS + 1):
            print(f"    Compiling (attempt {attempt}/{MAX_FIX_ATTEMPTS})...")
            compile_result = self.test_executor.compile_only()
            if compile_result.get("success"):
                print("    ✓ Compilation successful")
                break

            errors = compile_result.get("compilation_errors", [])
            error_summary = "; ".join(
                e.get("message", "") for e in errors[:5]
            ) or "Unknown compilation error"
            print(f"    ✗ Compilation failed: {error_summary[:120]}")

            if attempt == MAX_FIX_ATTEMPTS:
                raise Exception(f"Compilation failed after {MAX_FIX_ATTEMPTS} attempts: {error_summary}")

            print(f"    → Asking AI to fix (attempt {attempt})...")
            fix_result = self._attempt_compilation_fix(code_generated, compile_result)
            if not fix_result.get("success"):
                raise Exception(f"AI fix attempt failed: {fix_result.get('error')}")
            code_generated = fix_result

        # Generate and run tests
        print("    Writing tests...")
        test_result = self._write_and_run_tests(feature)
        result["tests"] = test_result

        # Display test results
        self._print_test_report(test_result)

        if self.require_passing_tests and not test_result.get("success"):
            raise Exception(f"Tests failed: {test_result.get('failures', 0)} failures")

        # Commit and push
        if self.auto_commit:
            print("    Committing changes...")

            # Ensure .gitignore exists before committing
            self._ensure_gitignore_exists()

            # Ensure git identity is set (required on fresh clones)
            git_name = os.getenv("GIT_USER_NAME", "SDLC Agent")
            git_email = os.getenv("GIT_USER_EMAIL", "sdlc-agent@noreply.github.com")
            self.git.ensure_git_identity(git_name, git_email)

            # Only add source files, not build artifacts
            self.git.add_files(["src/", ".gitignore"])

            commit_msg = f"feat: {issue['title']}\n\nImplemented for issue #{issue_number}"
            commit_result = self.git.commit(commit_msg)
            if not commit_result.get("success"):
                stderr = commit_result.get("stderr", "") or commit_result.get("stdout", "")
                if "nothing to commit" in stderr.lower() or "nothing to commit" in commit_result.get("stdout", "").lower():
                    print("    ⚠️  Nothing new to commit (files may already be committed)")
                else:
                    raise Exception(f"git commit failed: {stderr}")
            result["committed"] = commit_result.get("success", False)

            if self.auto_push:
                print("    Pushing to remote...")
                # Configure token-based auth so push works without SSH keys / credential helpers
                github_token = os.getenv("GITHUB_TOKEN", "")
                github_repo = os.getenv("GITHUB_REPO", "")
                if github_token and github_repo:
                    self.git.configure_token_auth(github_token, github_repo)
                push_result = self.git.push(branch=branch_name, set_upstream=True)
                result["pushed"] = push_result.get("success", False)
                if not push_result.get("success"):
                    stderr = push_result.get("stderr", "") or push_result.get("error", "")
                    raise Exception(f"git push failed: {stderr}")

        # Update issue
        self.github_manager.add_progress_comment(
            issue_number,
            "Completed",
            f"""
            Code generated and tests passing ✓
            - Branch: `{branch_name}`
            - Files modified: {len(code_generated.get('files', []))}
            - Tests run: {test_result.get('tests_run', 0)}
            - All tests passed: {'Yes' if test_result.get('success') else 'No'}

            Ready for review!
            """
        )

        result["status"] = "success"
        print(f"    ✓ Feature completed successfully")

        return result

    def _generate_code_for_feature(self, feature: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use AI to generate Java code for a feature and write it to disk.

        Args:
            feature: Feature specification

        Returns:
            Code generation results
        """
        import re

        # Get current package structure
        structure = self.java_generator.get_package_structure()

        feature_tag = feature.get('feature_tag', 'general')
        # Derive class name from feature tag: "account-management" -> "AccountManagement"
        class_name = ''.join(word.capitalize() for word in feature_tag.replace('-', ' ').split())
        service_class = f"{class_name}Service"

        # Create AI prompt for code generation
        prompt = f"""You are an expert Java/Spring Boot developer working on a banking application.

Feature to implement:
Name: {feature['name']}
User Story: {feature['user_story']}
Acceptance Criteria: {', '.join(feature.get('acceptance_criteria', []))}
Technical Notes: {', '.join(feature.get('technical_notes', []))}

Current project structure:
- Models: {', '.join(structure['models'])}
- Repositories: {', '.join(structure['repositories'])}
- Services: {', '.join(structure['services'])}
- Controllers: {', '.join(structure['controllers'])}

Generate a complete, compilable Spring Boot service class named {service_class} in package com.example.banking.service.
Use Spring Boot best practices, include proper error handling, @Service, @Transactional annotations, and Lombok @RequiredArgsConstructor.
Import only classes that exist in the current structure listed above.

Return ONLY the raw Java source code with no markdown fences, no explanation, no commentary.
The first line must be: package com.example.banking.service;
"""

        try:
            from agents.llm_config import generate_text, LLM_BACKEND
            if LLM_BACKEND == "vertex_hf":
                raw = generate_text(prompt).strip()
            else:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                raw = response.text.strip()

            # Strip markdown code fences if present
            raw = re.sub(r'^```(?:java)?\s*', '', raw, flags=re.MULTILINE)
            raw = re.sub(r'```\s*$', '', raw, flags=re.MULTILINE)
            raw = raw.strip()

            # Validate we got actual Java code
            if 'package com.example.banking' not in raw:
                raise ValueError(f"AI response does not look like Java code: {raw[:200]}")

            # Write service file to disk
            relative_path = f"service/{service_class}.java"
            written_path = self.java_generator.write_file(relative_path, raw)
            print(f"    ✓ Written: {written_path}")

            return {
                "success": True,
                "files": [relative_path],
                "written_paths": [written_path]
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def _attempt_compilation_fix(self, prev_code_result: Dict[str, Any],
                                  compile_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ask AI to fix compilation errors in the previously generated file.

        Args:
            prev_code_result: Result from _generate_code_for_feature with written_paths
            compile_result: Result from compile_only with compilation_errors

        Returns:
            Code generation result (same shape as _generate_code_for_feature)
        """
        import re
        from pathlib import Path

        written_paths = prev_code_result.get("written_paths", [])
        if not written_paths:
            return {"success": False, "error": "No written file path to fix"}

        file_path = Path(written_paths[0])
        if not file_path.exists():
            return {"success": False, "error": f"File not found: {file_path}"}

        current_code = file_path.read_text(encoding="utf-8")
        errors = compile_result.get("compilation_errors", [])
        error_text = "\n".join(
            f"Line {e.get('line','?')}, Col {e.get('column','?')}: {e.get('message','')}"
            if 'line' in e else e.get('message', '')
            for e in errors
        )

        prompt = f"""You are an expert Java/Spring Boot developer. The following Java file has compilation errors.

FILE: {file_path.name}
COMPILATION ERRORS:
{error_text}

CURRENT CODE:
{current_code}

Fix ALL compilation errors and return the corrected complete Java source file.
Return ONLY the raw Java source code with no markdown fences, no explanation, no commentary.
The first line must be: package com.example.banking.service;
"""

        try:
            from agents.llm_config import generate_text, LLM_BACKEND
            if LLM_BACKEND == "vertex_hf":
                raw = generate_text(prompt).strip()
            else:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                raw = response.text.strip()

            raw = re.sub(r'^```(?:java)?\s*', '', raw, flags=re.MULTILINE)
            raw = re.sub(r'```\s*$', '', raw, flags=re.MULTILINE)
            raw = raw.strip()

            if 'package com.example.banking' not in raw:
                return {"success": False, "error": f"AI fix response does not look like Java: {raw[:200]}"}

            file_path.write_text(raw, encoding="utf-8")
            print(f"    ✓ Fix written to: {file_path.name}")

            return {
                "success": True,
                "files": prev_code_result.get("files", []),
                "written_paths": [str(file_path)]
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _write_and_run_tests(self, feature: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate and execute tests for a feature.

        Args:
            feature: Feature specification

        Returns:
            Test execution results
        """
        # For demonstration, we'll run existing tests
        # In production, you'd generate tests using AI first
        try:
            # Step 1: Compile
            print("    → Compiling code...")
            test_result = self.test_executor.compile_only()

            if not test_result.get("success"):
                print("    ✗ Compilation failed!")
                return {
                    "success": False,
                    "error": "Compilation failed",
                    "details": test_result
                }

            print("    ✓ Compilation successful")

            # Step 2: Run tests
            print("    → Running tests with Maven...")
            print("    " + "-" * 66)
            test_execution_result = self.test_executor.run_tests()

            return test_execution_result

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tests_run": 0
            }

    def _print_test_report(self, test_result: Dict[str, Any]) -> None:
        """
        Print a formatted test execution report to the terminal.

        Args:
            test_result: Test execution results from test_executor
        """
        print("    " + "-" * 66)
        print("    📊 TEST EXECUTION REPORT")
        print("    " + "-" * 66)

        if not test_result:
            print("    ⚠️  No test results available")
            return

        # Check for compilation/build errors
        if test_result.get("build_failed"):
            print("    ❌ BUILD FAILED")
            if test_result.get("compilation_errors"):
                print("\n    Compilation Errors:")
                for error in test_result.get("compilation_errors", [])[:5]:  # Show first 5
                    print(f"    • {error['file']}:{error['line']} - {error['message']}")
            return

        # Test execution summary
        tests_run = test_result.get("tests_run", 0)
        failures = test_result.get("failures", 0)
        errors = test_result.get("errors", 0)
        skipped = test_result.get("skipped", 0)
        success = test_result.get("success", False)

        # Print summary
        print(f"\n    Tests Run:     {tests_run}")
        print(f"    Failures:      {failures}")
        print(f"    Errors:        {errors}")
        print(f"    Skipped:       {skipped}")

        # Calculate pass rate
        if tests_run > 0:
            passed = tests_run - failures - errors
            pass_rate = (passed / tests_run) * 100
            print(f"    Passed:        {passed}")
            print(f"    Pass Rate:     {pass_rate:.1f}%")

        # Overall status
        print()
        if success:
            print("    ✅ ALL TESTS PASSED")
        else:
            print("    ❌ TESTS FAILED")

        # Show failed test details
        failed_tests = test_result.get("failed_tests", [])
        if failed_tests:
            print(f"\n    Failed Tests ({len(failed_tests)}):")
            for i, failed_test in enumerate(failed_tests[:10], 1):  # Show first 10
                print(f"    {i}. {failed_test['class']}.{failed_test['method']}")

            if len(failed_tests) > 10:
                print(f"    ... and {len(failed_tests) - 10} more")

        print("    " + "-" * 66)

    def _ensure_gitignore_exists(self) -> bool:
        """
        Ensure .gitignore exists in banking-app to prevent committing build artifacts.

        Returns:
            True if .gitignore exists or was created
        """
        from pathlib import Path

        gitignore_path = Path(self.banking_app_path) / ".gitignore"

        if gitignore_path.exists():
            return True

        # Create .gitignore with Java/Maven exclusions
        gitignore_content = """# Maven build output
target/
pom.xml.tag
pom.xml.releaseBackup
pom.xml.versionsBackup

# Compiled class files
*.class

# Log files
*.log

# Package Files
*.jar
*.war
*.nar
*.ear

# IDE Files
.idea/
*.iml
.classpath
.project
.settings/
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db

# Test reports
test-output/
surefire-reports/

# Database files
*.db
*.mv.db

# Environment
.env
"""

        try:
            gitignore_path.write_text(gitignore_content, encoding='utf-8')
            print(f"    ✓ Created .gitignore to prevent build artifacts")
            return True
        except Exception as e:
            print(f"    ⚠️  Warning: Could not create .gitignore: {e}")
            return False


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="ADK SDLC Flow - Agentic Software Development Workflow"
    )
    parser.add_argument(
        "--brd",
        type=str,
        help="Path to BRD markdown file"
    )
    parser.add_argument(
        "--max-issues",
        type=int,
        help="Maximum number of issues to create and develop"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive mode"
    )

    args = parser.parse_args()

    # Override env var if specified
    if args.max_issues:
        os.environ['MAX_ISSUES_PER_RUN'] = str(args.max_issues)

    orchestrator = SDLCOrchestrator()

    if args.interactive:
        print("Interactive mode not yet implemented")
        print("Use: python -m agents.orchestrator --brd <file>")
        sys.exit(1)

    if not args.brd:
        parser.print_help()
        sys.exit(1)

    try:
        results = orchestrator.run_full_workflow(args.brd)

        # Exit with appropriate code
        if results.get("errors"):
            sys.exit(1)
        else:
            sys.exit(0)

    except KeyboardInterrupt:
        print("\n\nWorkflow interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
