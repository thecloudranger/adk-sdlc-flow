"""
Git commands tool for managing Git operations.
"""

import subprocess
import os
from pathlib import Path
from typing import Dict, Any, List, Optional


class GitCommands:
    """Wrapper for Git command operations."""

    def __init__(self, repo_path: str = "./banking-app"):
        """
        Initialize Git commands.

        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        if not (self.repo_path / ".git").exists():
            # Try to initialize git if not present
            self._run_command(["git", "init"])

    def _run_command(self, cmd: List[str], check: bool = True) -> Dict[str, Any]:
        """
        Run a Git command.

        Args:
            cmd: Command and arguments as list
            check: Whether to check return code

        Returns:
            Dictionary with command result
        """
        try:
            result = subprocess.run(
                cmd,
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=check
            )

            return {
                "success": result.returncode == 0,
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
                "returncode": result.returncode
            }
        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "stdout": e.stdout.strip() if e.stdout else "",
                "stderr": e.stderr.strip() if e.stderr else "",
                "returncode": e.returncode,
                "error": str(e)
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "returncode": -1
            }

    def get_current_branch(self) -> str:
        """
        Get the current Git branch name.

        Returns:
            Branch name
        """
        result = self._run_command(["git", "rev-parse", "--abbrev-ref", "HEAD"])
        return result.get("stdout", "main")

    def create_branch(self, branch_name: str, from_branch: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a new branch.

        Args:
            branch_name: Name of the new branch
            from_branch: Base branch (defaults to current)

        Returns:
            Command result
        """
        if from_branch:
            # Create from specific branch
            self._run_command(["git", "checkout", from_branch])

        return self._run_command(["git", "checkout", "-b", branch_name])

    def checkout_branch(self, branch_name: str, create: bool = False) -> Dict[str, Any]:
        """
        Checkout a branch.

        Args:
            branch_name: Branch name
            create: Create if doesn't exist

        Returns:
            Command result
        """
        if create:
            return self._run_command(["git", "checkout", "-b", branch_name])
        return self._run_command(["git", "checkout", branch_name])

    def branch_exists(self, branch_name: str) -> bool:
        """
        Check if a branch exists.

        Args:
            branch_name: Branch name

        Returns:
            True if branch exists
        """
        result = self._run_command(["git", "rev-parse", "--verify", branch_name], check=False)
        return result.get("success", False)

    def add_files(self, files: List[str] = None) -> Dict[str, Any]:
        """
        Stage files for commit.

        Args:
            files: List of file paths (or None for all)

        Returns:
            Command result
        """
        if files:
            return self._run_command(["git", "add"] + files)
        return self._run_command(["git", "add", "."])

    def commit(self, message: str, author: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a Git commit.

        Args:
            message: Commit message
            author: Optional author string "Name <email>"

        Returns:
            Command result
        """
        cmd = ["git", "commit", "-m", message]
        if author:
            cmd.extend(["--author", author])

        return self._run_command(cmd)

    def push(self, branch: Optional[str] = None, set_upstream: bool = False,
            force: bool = False) -> Dict[str, Any]:
        """
        Push commits to remote.

        Args:
            branch: Branch name (defaults to current)
            set_upstream: Set upstream tracking
            force: Force push

        Returns:
            Command result
        """
        branch = branch or self.get_current_branch()

        cmd = ["git", "push"]
        if set_upstream:
            cmd.extend(["-u", "origin", branch])
        else:
            cmd.extend(["origin", branch])

        if force:
            cmd.append("--force")

        return self._run_command(cmd)

    def get_status(self) -> Dict[str, Any]:
        """
        Get Git status.

        Returns:
            Status information
        """
        result = self._run_command(["git", "status", "--porcelain"])

        if not result.get("success"):
            return result

        # Parse status
        lines = result.get("stdout", "").split("\n")
        modified = []
        untracked = []
        staged = []

        for line in lines:
            if not line:
                continue

            status = line[:2]
            file_path = line[3:].strip()

            if status[0] in ["M", "A", "D", "R", "C"]:
                staged.append(file_path)
            if status[1] == "M":
                modified.append(file_path)
            if status == "??":
                untracked.append(file_path)

        return {
            "success": True,
            "staged": staged,
            "modified": modified,
            "untracked": untracked,
            "clean": len(staged) == 0 and len(modified) == 0 and len(untracked) == 0
        }

    def get_diff(self, staged: bool = False) -> str:
        """
        Get Git diff.

        Args:
            staged: Show staged changes

        Returns:
            Diff output
        """
        cmd = ["git", "diff"]
        if staged:
            cmd.append("--staged")

        result = self._run_command(cmd)
        return result.get("stdout", "")

    def has_remote(self) -> bool:
        """
        Check if repository has a remote configured.

        Returns:
            True if remote exists
        """
        result = self._run_command(["git", "remote", "-v"])
        return bool(result.get("stdout"))

    def add_remote(self, remote_url: str, name: str = "origin") -> Dict[str, Any]:
        """
        Add a remote repository.

        Args:
            remote_url: URL of remote repository
            name: Remote name (default: origin)

        Returns:
            Command result
        """
        # Remove existing remote if present
        self._run_command(["git", "remote", "remove", name], check=False)

        return self._run_command(["git", "remote", "add", name, remote_url])

    def ensure_git_identity(self, name: str, email: str) -> None:
        """
        Configure git user.name and user.email locally if not already set.
        Uses repo-level config (not --global) so it doesn't affect other repos.

        Args:
            name: Committer name (e.g. "SDLC Agent")
            email: Committer email
        """
        current_name = self._run_command(["git", "config", "user.name"], check=False).get("stdout", "")
        current_email = self._run_command(["git", "config", "user.email"], check=False).get("stdout", "")
        if not current_name:
            self._run_command(["git", "config", "user.name", name])
        if not current_email:
            self._run_command(["git", "config", "user.email", email])

    def configure_token_auth(self, github_token: str, repo_name: str) -> Dict[str, Any]:
        """
        Configure origin remote to use token-based HTTPS authentication.
        This ensures git push works on machines without SSH keys or credential helpers.

        Args:
            github_token: GitHub personal access token
            repo_name: Repository in 'owner/repo' format

        Returns:
            Command result
        """
        authenticated_url = f"https://{github_token}@github.com/{repo_name}.git"
        # Remove existing origin, then add authenticated one
        self._run_command(["git", "remote", "remove", "origin"], check=False)
        return self._run_command(["git", "remote", "add", "origin", authenticated_url])

    def get_last_commit_message(self) -> str:
        """
        Get the last commit message.

        Returns:
            Commit message
        """
        result = self._run_command(["git", "log", "-1", "--pretty=%B"])
        return result.get("stdout", "")

    def tag_commit(self, tag_name: str, message: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a Git tag.

        Args:
            tag_name: Tag name
            message: Optional tag message

        Returns:
            Command result
        """
        cmd = ["git", "tag"]
        if message:
            cmd.extend(["-a", tag_name, "-m", message])
        else:
            cmd.append(tag_name)

        return self._run_command(cmd)
