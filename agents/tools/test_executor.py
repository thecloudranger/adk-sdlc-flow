"""
Test executor tool for running Maven tests.
"""

import subprocess
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional


class TestExecutor:
    """Executor for running Maven tests."""

    def __init__(self, project_path: str = "./banking-app"):
        """
        Initialize test executor.

        Args:
            project_path: Path to the Maven project
        """
        self.project_path = Path(project_path)
        if not (self.project_path / "pom.xml").exists():
            raise ValueError(f"pom.xml not found in {project_path}")

    def run_tests(self, test_class: Optional[str] = None,
                 test_method: Optional[str] = None,
                 verbose: bool = True) -> Dict[str, Any]:
        """
        Run Maven tests.

        Args:
            test_class: Specific test class to run (e.g., 'CustomerServiceTest')
            test_method: Specific test method to run
            verbose: If True, stream output to terminal in real-time

        Returns:
            Dictionary containing test results
        """
        # Build Maven command
        cmd = ["mvn", "test", "-B"]  # -B for batch mode (non-interactive)

        if test_class:
            test_filter = f"com.example.banking.**{test_class}"
            if test_method:
                test_filter += f"#{test_method}"
            cmd.extend(["-Dtest=" + test_filter])

        # Run tests
        try:
            if verbose:
                # Stream output to terminal in real-time
                result = subprocess.run(
                    cmd,
                    cwd=self.project_path,
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minutes timeout
                )

                # Print relevant Maven output (filtered)
                self._print_maven_output(result.stdout)
            else:
                # Quiet mode - capture only
                result = subprocess.run(
                    cmd,
                    cwd=self.project_path,
                    capture_output=True,
                    text=True,
                    timeout=300
                )

            # Parse results
            return self._parse_test_output(result.stdout, result.stderr, result.returncode)

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Test execution timed out (5 minutes)",
                "tests_run": 0,
                "failures": 0,
                "errors": 1,
                "skipped": 0
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tests_run": 0,
                "failures": 0,
                "errors": 1,
                "skipped": 0
            }

    def _print_maven_output(self, output: str) -> None:
        """
        Print filtered Maven output to terminal.

        Shows relevant lines like:
        - Running tests
        - Test results
        - Build status

        Args:
            output: Maven stdout
        """
        important_lines = []

        for line in output.split('\n'):
            # Show test execution lines
            if any(keyword in line for keyword in [
                'Running ',
                'Tests run:',
                'BUILD SUCCESS',
                'BUILD FAILURE',
                '[INFO] ---',
                '[ERROR]',
                'T E S T S'
            ]):
                # Clean up Maven formatting
                clean_line = line.replace('[INFO] ', '').replace('[ERROR] ', '❌ ')
                important_lines.append(f"    {clean_line}")

        # Print the filtered output
        if important_lines:
            for line in important_lines:
                print(line)

    def _parse_test_output(self, stdout: str, stderr: str, return_code: int) -> Dict[str, Any]:
        """
        Parse Maven test output.

        Args:
            stdout: Standard output
            stderr: Standard error
            return_code: Process return code

        Returns:
            Dictionary with parsed results
        """
        result = {
            "success": return_code == 0,
            "tests_run": 0,
            "failures": 0,
            "errors": 0,
            "skipped": 0,
            "failed_tests": [],
            "output": stdout,
            "error_output": stderr
        }

        # Extract test summary
        # Looking for: "Tests run: X, Failures: Y, Errors: Z, Skipped: W"
        summary_pattern = r'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+)'
        summary_match = re.search(summary_pattern, stdout)

        if summary_match:
            result["tests_run"] = int(summary_match.group(1))
            result["failures"] = int(summary_match.group(2))
            result["errors"] = int(summary_match.group(3))
            result["skipped"] = int(summary_match.group(4))

        # Extract failed test names
        # Looking for: "[ERROR] testMethodName(com.example.ClassName)"
        failed_test_pattern = r'\[ERROR\]\s+(\w+)\(([\w.]+)\)'
        failed_tests = re.findall(failed_test_pattern, stdout)

        result["failed_tests"] = [
            {"method": method, "class": class_name}
            for method, class_name in failed_tests
        ]

        # Check if build failed
        if "BUILD FAILURE" in stdout:
            result["success"] = False
            result["build_failed"] = True

            # Try to extract compilation errors
            compile_error_pattern = r'\[ERROR\]\s+(.+\.java):\[(\d+),(\d+)\]\s+(.+)'
            compile_errors = re.findall(compile_error_pattern, stdout)

            if compile_errors:
                result["compilation_errors"] = [
                    {
                        "file": file,
                        "line": int(line),
                        "column": int(col),
                        "message": msg.strip()
                    }
                    for file, line, col, msg in compile_errors
                ]

        return result

    def run_specific_test(self, test_class: str, test_method: str = None) -> Dict[str, Any]:
        """
        Run a specific test class or method.

        Args:
            test_class: Test class name
            test_method: Optional test method name

        Returns:
            Test results dictionary
        """
        return self.run_tests(test_class=test_class, test_method=test_method)

    def compile_only(self) -> Dict[str, Any]:
        """
        Compile the project without running tests.

        Returns:
            Compilation results including parsed compilation errors.
        """
        cmd = ["mvn", "test-compile", "-B"]

        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=120
            )

            parsed = {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error_output": result.stderr
            }

            if result.returncode != 0:
                parsed["build_failed"] = True

                # Extract compilation errors: [ERROR] File.java:[line,col] message
                compile_error_pattern = r'\[ERROR\]\s+(.+\.java):\[(\d+),(\d+)\]\s+(.+)'
                compile_errors = re.findall(compile_error_pattern, result.stdout)

                if compile_errors:
                    parsed["compilation_errors"] = [
                        {
                            "file": file,
                            "line": int(line),
                            "column": int(col),
                            "message": msg.strip()
                        }
                        for file, line, col, msg in compile_errors
                    ]
                else:
                    # Fallback: grab [ERROR] lines from stdout + stderr
                    error_lines = [
                        l.strip() for l in (result.stdout + result.stderr).splitlines()
                        if '[ERROR]' in l and l.strip()
                    ]
                    parsed["compilation_errors"] = [{"message": l} for l in error_lines[:20]]

            return parsed

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def get_test_coverage(self) -> Dict[str, Any]:
        """
        Run tests with JaCoCo coverage report.

        Returns:
            Coverage information
        """
        cmd = ["mvn", "clean", "test", "jacoco:report", "-B"]

        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=300
            )

            coverage_file = self.project_path / "target" / "site" / "jacoco" / "index.html"

            return {
                "success": result.returncode == 0,
                "coverage_report": str(coverage_file) if coverage_file.exists() else None,
                "output": result.stdout
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
