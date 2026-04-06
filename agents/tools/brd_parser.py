"""
BRD Parser tool for extracting requirements from markdown documents.
"""

import re
from typing import Dict, List, Any
from pathlib import Path


def parse_brd(file_path: str) -> Dict[str, Any]:
    """
    Parse a Business Requirements Document in markdown format.

    Args:
        file_path: Path to the BRD markdown file

    Returns:
        Dictionary containing parsed requirements
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"BRD file not found: {file_path}")

    content = path.read_text(encoding='utf-8')

    # Extract document title
    title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    title = title_match.group(1) if title_match else "Untitled BRD"

    # Extract features
    features = extract_requirements(content)

    return {
        "title": title,
        "file_path": str(path),
        "features": features,
        "total_features": len(features)
    }


def extract_requirements(content: str) -> List[Dict[str, Any]]:
    """
    Extract individual feature requirements from BRD content.

    Args:
        content: BRD markdown content

    Returns:
        List of feature dictionaries
    """
    features = []

    # Split by level-2 headers (## Feature X:)
    feature_pattern = r'##\s+Feature\s+\d+:\s+(.+?)(?=##\s+Feature\s+\d+:|$)'
    feature_matches = re.finditer(feature_pattern, content, re.DOTALL | re.IGNORECASE)

    for match in feature_matches:
        feature_text = match.group(0)
        feature_name_match = re.search(r'##\s+Feature\s+\d+:\s+(.+)', feature_text)
        feature_name = feature_name_match.group(1).strip() if feature_name_match else "Unknown Feature"

        # Extract priority
        priority_match = re.search(r'\*\*Priority:\*\*\s+(\w+)', feature_text, re.IGNORECASE)
        priority = priority_match.group(1) if priority_match else "Medium"

        # Extract feature tag
        tag_match = re.search(r'\*\*Feature Tag:\*\*\s+(.+)', feature_text, re.IGNORECASE)
        feature_tag = tag_match.group(1).strip() if tag_match else _generate_tag(feature_name)

        # Extract user story
        user_story_match = re.search(r'###\s+User Story\s*\n(.+?)(?=###|$)', feature_text, re.DOTALL | re.IGNORECASE)
        user_story = user_story_match.group(1).strip() if user_story_match else ""

        # Extract acceptance criteria
        ac_match = re.search(r'###\s+Acceptance Criteria\s*\n(.+?)(?=###|$)', feature_text, re.DOTALL | re.IGNORECASE)
        acceptance_criteria = []
        if ac_match:
            ac_text = ac_match.group(1)
            acceptance_criteria = [line.strip('- ').strip() for line in ac_text.split('\n') if line.strip().startswith('-')]

        # Extract technical notes
        tech_match = re.search(r'###\s+Technical Notes\s*\n(.+?)(?=###|$)', feature_text, re.DOTALL | re.IGNORECASE)
        technical_notes = []
        if tech_match:
            tech_text = tech_match.group(1)
            technical_notes = [line.strip('- ').strip() for line in tech_text.split('\n') if line.strip().startswith('-')]

        features.append({
            "name": feature_name,
            "priority": priority,
            "feature_tag": feature_tag,
            "user_story": user_story,
            "acceptance_criteria": acceptance_criteria,
            "technical_notes": technical_notes
        })

    return features


def _generate_tag(feature_name: str) -> str:
    """Generate a feature tag from feature name."""
    # Convert to lowercase, replace spaces with hyphens
    tag = feature_name.lower()
    tag = re.sub(r'[^a-z0-9\s-]', '', tag)
    tag = re.sub(r'\s+', '-', tag)
    return tag


def format_feature_for_issue(feature: Dict[str, Any]) -> Dict[str, str]:
    """
    Format a feature dictionary into GitHub issue format.

    Args:
        feature: Feature dictionary from extract_requirements

    Returns:
        Dictionary with title, body, and labels for GitHub issue
    """
    title = feature['name']

    body_parts = []

    # User Story
    if feature.get('user_story'):
        body_parts.append(f"## User Story\n\n{feature['user_story']}\n")

    # Acceptance Criteria
    if feature.get('acceptance_criteria'):
        body_parts.append("## Acceptance Criteria\n")
        for criterion in feature['acceptance_criteria']:
            body_parts.append(f"- [ ] {criterion}")
        body_parts.append("")

    # Technical Notes
    if feature.get('technical_notes'):
        body_parts.append("## Technical Notes\n")
        for note in feature['technical_notes']:
            body_parts.append(f"- {note}")
        body_parts.append("")

    body_parts.append(f"**Priority:** {feature.get('priority', 'Medium')}")
    body_parts.append(f"**Feature Tag:** {feature.get('feature_tag', 'general')}")

    body = "\n".join(body_parts)

    labels = [
        "automated",
        "adk-generated",
        f"priority:{feature.get('priority', 'medium').lower()}",
        f"feature:{feature.get('feature_tag', 'general')}"
    ]

    return {
        "title": title,
        "body": body,
        "labels": labels
    }
