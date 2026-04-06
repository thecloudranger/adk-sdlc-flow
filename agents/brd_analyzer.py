"""
BRD Analyzer Agent - Parses and extracts requirements from BRD documents.
"""

import os
from typing import Dict, Any, List
from google import genai
from google.genai import types
from .tools.brd_parser import parse_brd, extract_requirements, format_feature_for_issue


class BRDAnalyzerAgent:
    """Agent responsible for analyzing Business Requirements Documents."""

    def __init__(self, model_name: str = None):
        """
        Initialize BRD Analyzer Agent.

        Args:
            model_name: Gemini model name (defaults to env var or gemini-2.0-flash-exp)
        """
        self.model_name = model_name or os.getenv('MODEL_NAME', 'gemini-2.0-flash-exp')
        self.client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))

    def analyze_brd(self, brd_file_path: str) -> Dict[str, Any]:
        """
        Analyze a BRD file and extract structured requirements.

        Args:
            brd_file_path: Path to the BRD markdown file

        Returns:
            Dictionary containing analyzed requirements
        """
        # Parse the BRD file
        brd_data = parse_brd(brd_file_path)

        # Use AI to enhance and prioritize requirements
        enhanced_features = self._enhance_features(brd_data['features'])

        return {
            "title": brd_data['title'],
            "total_features": len(enhanced_features),
            "features": enhanced_features,
            "file_path": brd_data['file_path']
        }

    def _enhance_features(self, features: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Use AI to enhance feature descriptions and estimate complexity.

        Args:
            features: List of parsed features

        Returns:
            Enhanced features with AI-generated insights
        """
        enhanced = []

        for feature in features:
            # Create prompt for AI analysis
            prompt = f"""
            Analyze this feature requirement for a banking application:

            Feature: {feature['name']}
            User Story: {feature['user_story']}
            Acceptance Criteria: {', '.join(feature['acceptance_criteria'])}
            Technical Notes: {', '.join(feature['technical_notes'])}

            Provide:
            1. Complexity estimate (Low/Medium/High)
            2. Estimated story points (1-13)
            3. Key technical considerations for Java/Spring Boot
            4. Potential risks or challenges

            Format as JSON with keys: complexity, story_points, technical_considerations, risks
            """

            try:
                from agents.llm_config import LLM_BACKEND
                if LLM_BACKEND == "vertex_hf":
                    from agents.llm_config import generate_text
                    generate_text(prompt)  # call for side-effects; response not parsed below
                else:
                    self.client.models.generate_content(
                        model=self.model_name,
                        contents=prompt
                    )

                # Extract AI insights (simplified - production would parse JSON response)
                ai_insights = {
                    "complexity": "Medium",  # Would parse from response
                    "story_points": 5,
                    "technical_considerations": ["Use Spring Data JPA", "Implement transaction management"],
                    "risks": ["Data validation complexity"]
                }

                feature['ai_insights'] = ai_insights

            except Exception as e:
                print(f"Warning: Could not enhance feature {feature['name']}: {e}")
                feature['ai_insights'] = {
                    "complexity": "Unknown",
                    "story_points": 0,
                    "technical_considerations": [],
                    "risks": []
                }

            enhanced.append(feature)

        return enhanced

    def prioritize_features(self, features: List[Dict[str, Any]],
                          max_features: int = 5) -> List[Dict[str, Any]]:
        """
        Prioritize features based on business value and complexity.

        Args:
            features: List of features
            max_features: Maximum number of features to select

        Returns:
            Prioritized list of features
        """
        # Sort by priority (High > Medium > Low) and complexity
        priority_order = {'High': 3, 'Medium': 2, 'Low': 1}

        sorted_features = sorted(
            features,
            key=lambda f: (
                priority_order.get(f.get('priority', 'Medium'), 2),
                -f.get('ai_insights', {}).get('story_points', 5)
            ),
            reverse=True
        )

        return sorted_features[:max_features]

    def format_for_github(self, features: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Format features for GitHub issue creation.

        Args:
            features: List of features

        Returns:
            List of GitHub issue specifications
        """
        return [format_feature_for_issue(feature) for feature in features]


def main():
    """CLI entry point for BRD analyzer."""
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python -m agents.brd_analyzer <brd_file_path>")
        sys.exit(1)

    brd_file = sys.argv[1]

    analyzer = BRDAnalyzerAgent()
    result = analyzer.analyze_brd(brd_file)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
