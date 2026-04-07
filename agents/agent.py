"""
Multi-agent SDLC orchestrator for the ADK playground.
Run with: adk web . (from project root), then select 'agents'.
"""

import os
import re
from dotenv import load_dotenv
from google.adk import Agent

load_dotenv()

from agents.llm_config import get_adk_model, generate_text, LLM_BACKEND
_MODEL = get_adk_model()

# ── BRD ANALYZER ─────────────────────────────────────────────────────────────

def parse_brd_file(brd_file_path: str) -> dict:
    """Parse a BRD markdown file and return raw features with user stories and acceptance criteria."""
    from agents.tools.brd_parser import parse_brd
    return parse_brd(brd_file_path)


def prioritize_features(brd_file_path: str, max_features: int = 1) -> dict:
    """Parse a BRD file, score each feature by priority and complexity, and return the top N."""
    from agents.brd_analyzer import BRDAnalyzerAgent
    analyzer = BRDAnalyzerAgent()
    analysis = analyzer.analyze_brd(brd_file_path)
    top = analyzer.prioritize_features(analysis["features"], max_features=max_features)
    formatted = analyzer.format_for_github(top)
    return {"prioritized_features": top, "github_ready": formatted}


brd_analyzer_agent = Agent(
    name="brd_analyzer",
    model=_MODEL,
    description="Parses BRD documents, extracts features, estimates complexity, and prioritizes work items.",
    instruction="""You are a senior business analyst for a Java Spring Boot banking application.
Your job is to read BRD markdown files, extract features with user stories and acceptance criteria,
estimate complexity, and rank features by business value.

The BRD file is at: brds/sample_features.md

Use parse_brd_file to read raw features, then prioritize_features to rank and prepare them.
Always report: feature name, priority, story points, feature_tag, and acceptance criteria summary.
""",
    tools=[parse_brd_file, prioritize_features],
)

# ── GITHUB MANAGER ────────────────────────────────────────────────────────────

def create_github_issue(title: str, body: str, labels: list[str]) -> dict:
    """Create a single GitHub issue with the given title, body, and labels."""
    from agents.tools.github_api import GitHubAPI
    gh = GitHubAPI()
    gh.ensure_labels()
    issue = gh.create_issue(title=title, body=body, labels=labels)
    return gh.format_issue_info(issue)


def list_open_issues() -> dict:
    """List all open issues in the repository tagged as adk-generated."""
    from agents.tools.github_api import GitHubAPI
    gh = GitHubAPI()
    issues = gh.list_open_issues(labels=["adk-generated"])
    return {"issues": [gh.format_issue_info(i) for i in issues]}


def add_issue_comment(issue_number: int, status: str, details: str) -> dict:
    """Add a progress comment to a GitHub issue."""
    from agents.tools.github_api import GitHubAPI
    gh = GitHubAPI()
    gh.add_comment(issue_number, f"**Agent Status: {status}**\n\n{details}")
    return {"success": True, "issue_number": issue_number}


github_manager_agent = Agent(
    name="github_manager",
    model=_MODEL,
    description="Creates and manages GitHub issues, tracks progress via comments.",
    instruction="""You are a GitHub project manager for an automated SDLC pipeline.
Your job is to create well-structured GitHub issues from feature specs and keep them updated.

Use create_github_issue to create issues with proper labels (automated, adk-generated, priority:high/medium/low, feature:<tag>).
Use list_open_issues to check existing work before creating duplicates.
Use add_issue_comment to update issue status as work progresses (In Progress, Testing, Completed).

Always confirm the issue number and URL after creation.
""",
    tools=[create_github_issue, list_open_issues, add_issue_comment],
)

# ── CODE DEVELOPER ────────────────────────────────────────────────────────────

def generate_and_write_java(feature_name: str, user_story: str,
                             acceptance_criteria: list[str], technical_notes: list[str],
                             feature_tag: str) -> dict:
    """
    Generate a Java Spring Boot service class for the feature using AI and write it to disk.
    Returns the file path written and whether it succeeded.
    """
    from agents.orchestrator import SDLCOrchestrator
    from pathlib import Path
    from google import genai

    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    model = _MODEL

    from agents.tools.java_generator import JavaCodeGenerator
    gen = JavaCodeGenerator("./banking-app")
    structure = gen.get_package_structure()

    class_name = "".join(w.capitalize() for w in feature_tag.replace("-", " ").split())
    service_class = f"{class_name}Service"

    prompt = f"""You are an expert Java/Spring Boot developer for a banking application.

Feature: {feature_name}
User Story: {user_story}
Acceptance Criteria: {', '.join(acceptance_criteria)}
Technical Notes: {', '.join(technical_notes)}

Existing classes — Models: {structure['models']}, Repositories: {structure['repositories']},
Services: {structure['services']}, Controllers: {structure['controllers']}

Generate a complete, compilable service class named {service_class} in package com.example.banking.service.
Use @Service, @RequiredArgsConstructor, @Transactional. Import only classes that exist above.
Return ONLY raw Java source. First line must be: package com.example.banking.service;"""

    if LLM_BACKEND == "vertex_hf":
        raw_text = generate_text(prompt)
    else:
        response = client.models.generate_content(model=model, contents=prompt)
        raw_text = response.text
    raw = re.sub(r'^```(?:java)?\s*', '', raw_text.strip(), flags=re.MULTILINE)
    raw = re.sub(r'```\s*$', '', raw, flags=re.MULTILINE).strip()

    if "package com.example.banking" not in raw:
        return {"success": False, "error": "Response does not look like Java code"}

    path = f"service/{service_class}.java"
    written = gen.write_file(path, raw)
    return {"success": True, "file": path, "written_path": written, "service_class": service_class}


def compile_project() -> dict:
    """Compile the banking-app Maven project and return success status plus any compilation errors."""
    from agents.tools.test_executor import TestExecutor
    result = TestExecutor("./banking-app").compile_only()
    errors = result.get("compilation_errors", [])
    return {
        "success": result.get("success", False),
        "error_count": len(errors),
        "errors": [
            f"Line {e.get('line','?')}: {e.get('message','')}" if "line" in e else e.get("message", "")
            for e in errors[:10]
        ]
    }


def fix_java_file(written_path: str, compilation_errors: list[str]) -> dict:
    """Send the broken Java file and its compilation errors to AI for a fix, then overwrite the file."""
    from pathlib import Path
    from google import genai

    path = Path(written_path)
    if not path.exists():
        return {"success": False, "error": f"File not found: {written_path}"}

    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    error_text = "\n".join(compilation_errors)

    prompt = f"""Fix ALL compilation errors in this Java file.

ERRORS:
{error_text}

CURRENT CODE:
{path.read_text(encoding='utf-8')}

Return ONLY corrected raw Java source. First line: package com.example.banking.service;"""

    if LLM_BACKEND == "vertex_hf":
        raw_text = generate_text(prompt)
    else:
        response = client.models.generate_content(model=_MODEL, contents=prompt)
        raw_text = response.text
    raw = re.sub(r'^```(?:java)?\s*', '', raw_text.strip(), flags=re.MULTILINE)
    raw = re.sub(r'```\s*$', '', raw, flags=re.MULTILINE).strip()

    if "package com.example.banking" not in raw:
        return {"success": False, "error": "Fix response does not look like Java"}

    path.write_text(raw, encoding="utf-8")
    return {"success": True, "written_path": str(path)}


code_developer_agent = Agent(
    name="code_developer",
    model=_MODEL,
    description="Generates Java Spring Boot service classes, compiles them, and iteratively fixes errors.",
    instruction="""You are a senior Java/Spring Boot developer for a banking application.

Workflow:
1. Call generate_and_write_java with the feature details to produce the service class.
2. Call compile_project to check for errors.
3. If compilation fails, call fix_java_file with the written_path and the list of error messages.
4. Re-compile. Repeat fix up to 3 times total before giving up.
5. Report the final file path and whether compilation succeeded.

Always report clearly: which file was written, how many fix attempts were needed, final compile status.
""",
    tools=[generate_and_write_java, compile_project, fix_java_file],
)

# ── TEST ENGINEER ─────────────────────────────────────────────────────────────

def run_tests() -> dict:
    """Run all Maven tests in the banking-app and return pass/fail counts and any failed test names."""
    from agents.tools.test_executor import TestExecutor
    result = TestExecutor("./banking-app").run_tests(verbose=False)
    return {
        "success": result.get("success", False),
        "tests_run": result.get("tests_run", 0),
        "passed": result.get("tests_run", 0) - result.get("failures", 0) - result.get("errors", 0),
        "failures": result.get("failures", 0),
        "errors": result.get("errors", 0),
        "skipped": result.get("skipped", 0),
        "failed_tests": result.get("failed_tests", []),
    }


test_engineer_agent = Agent(
    name="test_engineer",
    model=_MODEL,
    description="Runs Maven tests, reports results, and determines if the build is ready to commit.",
    instruction="""You are a QA engineer for a Java Spring Boot banking application.

Run run_tests and report:
- Total tests run, passed, failed, errors, skipped
- Pass rate as a percentage
- Names of any failing tests
- A clear PASS or FAIL verdict

Only declare PASS if failures=0 and errors=0.
If tests fail, summarise which tests failed and what the likely cause is.
""",
    tools=[run_tests],
)

# ── GIT OPS ───────────────────────────────────────────────────────────────────

def get_git_status() -> dict:
    """Return current branch, last commit message, and list of uncommitted changes."""
    from agents.tools.git_commands import GitCommands
    git = GitCommands("./banking-app")
    status = git.get_status()
    return {
        "branch": git.get_current_branch(),
        "last_commit": git.get_last_commit_message(),
        "staged": status.get("staged", []),
        "modified": status.get("modified", []),
        "untracked": status.get("untracked", []),
        "clean": status.get("clean", True),
    }


def create_feature_branch(feature_tag: str) -> dict:
    """Create or checkout a feature branch named feature/<feature_tag>."""
    from agents.tools.git_commands import GitCommands
    git = GitCommands("./banking-app")
    branch = f"feature/{feature_tag}"
    if git.branch_exists(branch):
        result = git.checkout_branch(branch)
    else:
        result = git.create_branch(branch, from_branch="main")
    return {"branch": branch, "success": result.get("success", False)}


def stage_and_commit(commit_message: str) -> dict:
    """Stage all source files (src/ only) and create a commit with the given message."""
    from agents.tools.git_commands import GitCommands
    git = GitCommands("./banking-app")
    git.add_files(["src/", ".gitignore"])
    result = git.commit(commit_message)
    return {"success": result.get("success", False), "output": result.get("stdout", "")}


def push_branch(feature_tag: str) -> dict:
    """Push the feature branch to origin."""
    from agents.tools.git_commands import GitCommands
    git = GitCommands("./banking-app")
    branch = f"feature/{feature_tag}"
    # Configure token-based HTTPS auth so push works without SSH keys
    github_token = os.getenv("GITHUB_TOKEN", "")
    github_repo = os.getenv("GITHUB_REPO", "")
    if github_token and github_repo:
        git.configure_token_auth(github_token, github_repo)
    result = git.push(branch=branch, set_upstream=True)
    if not result.get("success"):
        stderr = result.get("stderr", "") or result.get("error", "")
        return {"success": False, "branch": branch, "error": stderr}
    return {"success": True, "branch": branch}


git_ops_agent = Agent(
    name="git_ops",
    model=_MODEL,
    description="Manages Git branches, commits source changes, and pushes to remote.",
    instruction="""You are a Git automation engineer for the SDLC pipeline.

Workflow:
1. Call get_git_status to see the current state.
2. Call create_feature_branch with the feature_tag (e.g. 'account-management').
3. After code is generated and tests pass, call stage_and_commit with a conventional commit message
   like 'feat: <feature name>\\n\\nImplemented for issue #<number>'.
4. Call push_branch to push to origin.

Never commit if tests have not passed. Always confirm branch name and commit success.
""",
    tools=[get_git_status, create_feature_branch, stage_and_commit, push_branch],
)

# ── ROOT ORCHESTRATOR ─────────────────────────────────────────────────────────

root_agent = Agent(
    name="sdlc_orchestrator",
    model=_MODEL,
    description="Coordinates the full SDLC pipeline: BRD → Issues → Code → Tests → Commit → Push.",
    instruction="""You are the SDLC pipeline orchestrator for a Java Spring Boot banking application.
You coordinate five specialist sub-agents in sequence to deliver features end-to-end.

Pipeline:
1. brd_analyzer  — parse the BRD and identify the top feature to build
2. github_manager — create a GitHub issue for that feature; note the issue number
3. git_ops        — create the feature branch (get feature_tag from brd_analyzer output)
4. code_developer — generate the Java service class; iterate until it compiles
5. test_engineer  — run all tests; confirm PASS before proceeding
6. git_ops        — stage, commit (reference the issue number), and push
7. github_manager — add a completion comment to the issue

The BRD file is: brds/sample_features.md

Always confirm with the user before running the full pipeline end-to-end, as it creates GitHub
issues and pushes code. For exploration, delegate only to brd_analyzer first.

Report a clear summary at the end: issue number, branch, files created, test results, commit pushed.
""",
    sub_agents=[
        brd_analyzer_agent,
        github_manager_agent,
        code_developer_agent,
        test_engineer_agent,
        git_ops_agent,
    ],
)
