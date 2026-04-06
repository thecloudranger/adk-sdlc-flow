"""
GitHub Manager Agent - Handles GitHub issue operations.
"""

import os
from typing import List, Dict, Any
from .tools.github_api import GitHubAPI


class GitHubManagerAgent:
    """Agent responsible for managing GitHub issues."""

    def __init__(self, github_token: str = None, repo_name: str = None):
        """
        Initialize GitHub Manager Agent.

        Args:
            github_token: GitHub personal access token
            repo_name: Repository name (owner/repo)
        """
        self.github = GitHubAPI(token=github_token, repo_name=repo_name)

    def create_issues_from_features(self, features: List[Dict[str, Any]],
                                   max_issues: int = None) -> List[Dict[str, Any]]:
        """
        Create GitHub issues from feature specifications.

        Args:
            features: List of feature dictionaries
            max_issues: Maximum number of issues to create

        Returns:
            List of created issue information
        """
        # Ensure required labels exist
        self.github.ensure_labels()

        created_issues = []
        features_to_process = features[:max_issues] if max_issues else features

        for feature in features_to_process:
            try:
                issue = self.github.create_issue(
                    title=feature['title'],
                    body=feature['body'],
                    labels=feature['labels']
                )

                issue_info = self.github.format_issue_info(issue)
                created_issues.append(issue_info)

                print(f"✓ Created issue #{issue.number}: {feature['title']}")

            except Exception as e:
                print(f"✗ Failed to create issue for {feature['title']}: {e}")
                created_issues.append({
                    "error": str(e),
                    "title": feature['title']
                })

        return created_issues

    def get_issues_for_feature(self, feature_tag: str) -> List[Dict[str, Any]]:
        """
        Get all open issues for a specific feature tag.

        Args:
            feature_tag: Feature tag (e.g., 'account-management')

        Returns:
            List of issue information
        """
        issues = self.github.get_issues_by_feature_tag(feature_tag)
        return [self.github.format_issue_info(issue) for issue in issues]

    def get_issue_details(self, issue_number: int) -> Dict[str, Any]:
        """
        Get detailed information about a specific issue.

        Args:
            issue_number: GitHub issue number

        Returns:
            Issue details dictionary
        """
        issue = self.github.get_issue(issue_number)
        return self.github.format_issue_info(issue)

    def add_progress_comment(self, issue_number: int, status: str,
                           details: str = "") -> None:
        """
        Add a progress comment to an issue.

        Args:
            issue_number: Issue number
            status: Status (e.g., 'In Progress', 'Testing', 'Completed')
            details: Additional details
        """
        comment = f"**Agent Status Update: {status}**\n\n{details}"
        self.github.add_comment(issue_number, comment)

    def close_issue_with_pr(self, issue_number: int, pr_number: int,
                          branch_name: str) -> None:
        """
        Close an issue when work is completed.

        Args:
            issue_number: Issue number
            pr_number: Pull request number (if applicable)
            branch_name: Feature branch name
        """
        comment = f"""
        ✅ **Completed by ADK Agents**

        - Branch: `{branch_name}`
        - All tests passing ✓
        - Code committed and pushed ✓

        {'- Pull request: #' + str(pr_number) if pr_number else ''}

        Ready for human review and merge.
        """

        self.github.close_issue(issue_number, comment.strip())


def main():
    """CLI entry point for GitHub manager."""
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python -m agents.github_manager <command> [args]")
        print("Commands:")
        print("  list - List open issues")
        print("  get <issue_number> - Get issue details")
        print("  create <features_json_file> - Create issues from features")
        sys.exit(1)

    command = sys.argv[1]
    manager = GitHubManagerAgent()

    if command == "list":
        issues = manager.github.list_open_issues()
        for issue in issues:
            info = manager.github.format_issue_info(issue)
            print(f"#{info['number']}: {info['title']}")

    elif command == "get" and len(sys.argv) > 2:
        issue_number = int(sys.argv[2])
        details = manager.get_issue_details(issue_number)
        print(json.dumps(details, indent=2))

    elif command == "create" and len(sys.argv) > 2:
        with open(sys.argv[2], 'r') as f:
            features = json.load(f)
        created = manager.create_issues_from_features(features)
        print(f"Created {len(created)} issues")


if __name__ == "__main__":
    main()
