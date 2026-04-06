"""
GitHub API tool for managing issues and repositories.
"""

import os
from typing import List, Dict, Any, Optional
from github import Github, GithubException
from github.Issue import Issue
from github.Repository import Repository


class GitHubAPI:
    """Wrapper for GitHub API operations."""

    def __init__(self, token: Optional[str] = None, repo_name: Optional[str] = None):
        """
        Initialize GitHub API client.

        Args:
            token: GitHub personal access token (or use GITHUB_TOKEN env var)
            repo_name: Repository name in format 'owner/repo' (or use GITHUB_REPO env var)
        """
        self.token = token or os.getenv('GITHUB_TOKEN')
        self.repo_name = repo_name or os.getenv('GITHUB_REPO')

        if not self.token:
            raise ValueError("GitHub token not provided. Set GITHUB_TOKEN environment variable.")

        if not self.repo_name:
            raise ValueError("GitHub repository not provided. Set GITHUB_REPO environment variable.")

        self.client = Github(self.token)
        self.repo: Repository = self.client.get_repo(self.repo_name)

    def create_issue(self, title: str, body: str, labels: List[str] = None,
                    assignees: List[str] = None) -> Issue:
        """
        Create a new GitHub issue.

        Args:
            title: Issue title
            body: Issue description/body
            labels: List of label names
            assignees: List of GitHub usernames to assign

        Returns:
            Created Issue object
        """
        try:
            issue = self.repo.create_issue(
                title=title,
                body=body,
                labels=labels or [],
                assignees=assignees or []
            )
            return issue
        except GithubException as e:
            raise Exception(f"Failed to create issue: {e.data.get('message', str(e))}")

    def get_issue(self, issue_number: int) -> Issue:
        """
        Get an issue by number.

        Args:
            issue_number: Issue number

        Returns:
            Issue object
        """
        try:
            return self.repo.get_issue(issue_number)
        except GithubException as e:
            raise Exception(f"Failed to get issue #{issue_number}: {e.data.get('message', str(e))}")

    def list_open_issues(self, labels: List[str] = None, limit: int = 30) -> List[Issue]:
        """
        List open issues, optionally filtered by labels.

        Args:
            labels: Filter by labels
            limit: Maximum number of issues to return

        Returns:
            List of Issue objects
        """
        try:
            issues = self.repo.get_issues(state='open', labels=labels or [])
            return list(issues[:limit])
        except GithubException as e:
            raise Exception(f"Failed to list issues: {e.data.get('message', str(e))}")

    def get_issues_by_feature_tag(self, feature_tag: str) -> List[Issue]:
        """
        Get all open issues with a specific feature tag.

        Args:
            feature_tag: Feature tag (e.g., 'account-management')

        Returns:
            List of Issue objects
        """
        label = f"feature:{feature_tag}"
        return self.list_open_issues(labels=[label])

    def add_comment(self, issue_number: int, comment: str) -> None:
        """
        Add a comment to an issue.

        Args:
            issue_number: Issue number
            comment: Comment text
        """
        try:
            issue = self.get_issue(issue_number)
            issue.create_comment(comment)
        except GithubException as e:
            raise Exception(f"Failed to add comment: {e.data.get('message', str(e))}")

    def close_issue(self, issue_number: int, comment: Optional[str] = None) -> None:
        """
        Close an issue.

        Args:
            issue_number: Issue number
            comment: Optional closing comment
        """
        try:
            issue = self.get_issue(issue_number)
            if comment:
                issue.create_comment(comment)
            issue.edit(state='closed')
        except GithubException as e:
            raise Exception(f"Failed to close issue: {e.data.get('message', str(e))}")

    def create_label(self, name: str, color: str, description: str = "") -> None:
        """
        Create a label if it doesn't exist.

        Args:
            name: Label name
            color: Hex color code (without #)
            description: Label description
        """
        try:
            self.repo.create_label(name=name, color=color, description=description)
        except GithubException as e:
            # Label might already exist
            if e.status != 422:
                raise Exception(f"Failed to create label: {e.data.get('message', str(e))}")

    def ensure_labels(self) -> None:
        """Ensure required labels exist in the repository."""
        labels_to_create = [
            ("automated", "0E8A16", "Created by automated agents"),
            ("adk-generated", "1D76DB", "Generated by ADK agents"),
            ("priority:high", "D73A4A", "High priority"),
            ("priority:medium", "FFA500", "Medium priority"),
            ("priority:low", "0E8A16", "Low priority"),
        ]

        for name, color, description in labels_to_create:
            try:
                self.create_label(name, color, description)
            except Exception:
                # Label already exists, skip
                pass

    def format_issue_info(self, issue: Issue) -> Dict[str, Any]:
        """
        Format issue information into a dictionary.

        Args:
            issue: Issue object

        Returns:
            Dictionary with issue details
        """
        return {
            "number": issue.number,
            "title": issue.title,
            "body": issue.body,
            "state": issue.state,
            "labels": [label.name for label in issue.labels],
            "assignees": [assignee.login for assignee in issue.assignees],
            "created_at": issue.created_at.isoformat() if issue.created_at else None,
            "updated_at": issue.updated_at.isoformat() if issue.updated_at else None,
            "url": issue.html_url
        }
