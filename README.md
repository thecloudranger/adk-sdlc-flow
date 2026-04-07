# ADK SDLC Flow

An end-to-end agentic workflow using [Google ADK](https://google.github.io/adk-docs/) to automate the software development lifecycle for a Java/Spring Boot banking application.

The system reads a Business Requirements Document, creates GitHub issues, generates compilable Java code, runs tests, and commits + pushes to a feature branch — all driven by a multi-agent pipeline.

---

## Architecture

Five specialist sub-agents are coordinated by a root orchestrator:

```
sdlc_orchestrator
├── brd_analyzer     — parse BRD, extract features, estimate complexity
├── github_manager   — create issues, track progress via comments
├── code_developer   — generate Java service classes, compile, auto-fix errors
├── test_engineer    — run Maven tests, report pass/fail
└── git_ops          — branch, commit (src/ only), push
```

Each sub-agent has its own LLM instruction set and a small set of tools (plain Python functions). The orchestrator drives the sequence.

---

## Project Structure

```
adk-sdlc-flow/
├── agents/
│   ├── agent.py              # ADK root_agent + all 5 sub-agents (entry point for adk web)
│   ├── orchestrator.py       # CLI workflow coordinator
│   ├── brd_analyzer.py       # BRD parsing + AI enrichment
│   ├── github_manager.py     # GitHub issue management
│   └── tools/
│       ├── brd_parser.py
│       ├── github_api.py
│       ├── java_generator.py
│       ├── test_executor.py
│       └── git_commands.py
├── banking-app/              # Spring Boot target application (Java 17, Maven)
├── brds/
│   └── sample_features.md   # Sample BRD
├── config/
│   ├── agent_config.yaml
│   └── github_config.yaml
├── .env.example
├── requirements.txt
├── DEMO_QUICK_REFERENCE.md  # Commands for running and resetting demos
└── RESET_FOR_DEMO.md        # How to reset repo to clean state between demos
```

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.10+ |
| Java | 17+ |
| Maven | 3.8+ |
| Git | any |
| google-adk | 1.28+ (installed via requirements.txt) |

**Accounts needed:**
- GitHub personal access token with `repo` scope
- Google AI Studio API key (get one at [makersuite.google.com](https://makersuite.google.com/app/apikey))

---

## Setup

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd adk-sdlc-flow

# 2. Python environment
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Configure credentials
cp .env.example .env
# Edit .env — set GITHUB_TOKEN, GITHUB_REPO, GOOGLE_API_KEY
# Also set GIT_USER_NAME and GIT_USER_EMAIL (required on fresh clones — see note below)

# 4. Build the banking app and verify tests pass
cd banking-app && mvn clean test && cd ..
```

> **New machine / fresh clone note:** The pipeline commits to the `banking-app` git repo.
> On any machine where `git config user.name` is not already set you must either:
> - Set `GIT_USER_NAME` and `GIT_USER_EMAIL` in your `.env` file *(recommended — the agent picks them up automatically)*, or
> - Run once globally: `git config --global user.email "you@example.com" && git config --global user.name "Your Name"`
>
> The `GITHUB_TOKEN` in `.env` is also used for `git push` authentication, so no SSH key or credential helper is needed.

---

## Running the Workflow

### Option A — ADK Playground (recommended for exploration)

Launches the browser UI with the multi-agent graph view, trace panel, and live tool call inspection:

```bash
source venv/bin/activate
adk web .
# Open http://localhost:8000, select "agents"
```

**Suggested chat prompts (in order):**

| Prompt | What happens |
|--------|-------------|
| `Analyze the BRD` | `brd_analyzer` parses `brds/sample_features.md` |
| `List open GitHub issues` | `github_manager` checks existing issues |
| `What's the current git status?` | `git_ops` reports branch and last commit |
| `Run the full pipeline for 1 feature` | All 5 agents fire in sequence — confirm when asked |

### Option B — CLI (for automation / scripting)

```bash
source venv/bin/activate

# Full workflow, 1 feature
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 1

# Full workflow, up to 3 features
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 3
```

---

## What the Pipeline Does

1. **BRD Analysis** — reads `brds/sample_features.md`, extracts features, uses Gemini to estimate complexity and priority
2. **Issue Creation** — creates GitHub issues with `automated`, `adk-generated`, and `feature:<tag>` labels
3. **Branch** — creates `feature/<tag>` branch from main
4. **Code Generation** — generates a Spring Boot service class with Gemini; if it fails to compile, automatically sends the error back to Gemini and retries (up to 3 attempts)
5. **Tests** — runs the full Maven test suite; only proceeds if all tests pass
6. **Commit & Push** — stages `src/` only (never `target/` or `.class` files), commits with issue reference, pushes to remote
7. **Issue Update** — adds completion comment to the GitHub issue

Human review and PR creation remain manual by design.

---

## BRD Format

Place BRD files in `brds/`. Each feature block follows this structure:

```markdown
## Feature N: Name

**Priority:** High | Medium | Low
**Feature Tag:** kebab-case-tag

### User Story
As a [user], I want to [goal] so that [benefit].

### Acceptance Criteria
- Criterion 1
- Criterion 2

### Technical Notes
- Implementation note 1
```

---

## Configuration

**`.env`** — credentials and runtime behaviour:

```bash
GITHUB_TOKEN=ghp_...
GITHUB_REPO=owner/repo
GOOGLE_API_KEY=AIza...
MODEL_NAME=gemini-2.0-flash-exp
MAX_ISSUES_PER_RUN=3
AUTO_COMMIT=true
AUTO_PUSH=true
REQUIRE_PASSING_TESTS=true
BANKING_APP_PATH=./banking-app
```

**`config/agent_config.yaml`** — code style, test coverage threshold, branch prefix.

**`config/github_config.yaml`** — default labels, PR template, auto-close behaviour.

---

## Troubleshooting

**`git commit failed: Author identity unknown`**
The machine has no git identity configured. Two ways to fix:
1. Add to `.env` (preferred — no global changes):
   ```
   GIT_USER_NAME=Your Name
   GIT_USER_EMAIL=you@example.com
   ```
2. Or set globally once on the machine:
   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```

**`git push` succeeds in logs but nothing appears on GitHub**
The machine lacks git credentials. The pipeline uses `GITHUB_TOKEN` for push auth automatically — make sure both `GITHUB_TOKEN` and `GITHUB_REPO` are set in `.env`.

**GitHub auth fails**
- Verify `GITHUB_TOKEN` has `repo` scope
- Format of `GITHUB_REPO` must be `owner/repo`

**Google API errors**
- Keys start with `AIza` — check for copy/paste truncation
- Confirm billing is enabled on the GCP project

**Maven build fails**
```bash
cd banking-app
mvn clean install -DskipTests   # isolate compile vs test failures
java -version                    # must be 17+
```

**Build artifacts appear in commits**
```bash
cd banking-app
git rm -r --cached target/
git add src/ .gitignore
git commit -m "chore: remove build artifacts"
git push
```
This should not happen with the current setup (only `src/` is staged), but if it does this is the fix.

**ADK web shows wrong agent / 500 error**
- Make sure you select **agents** in the browser dropdown, not `brds` or `banking-app`
- Restart `adk web .` after any changes to `agents/agent.py`

---

## Extending the System

**Add a new sub-agent** — define tools as plain functions and an `Agent(...)` in `agents/agent.py`, then add it to `root_agent.sub_agents`.

**Add a new BRD** — drop a markdown file in `brds/` following the format above.

**Change the target application** — update `BANKING_APP_PATH` in `.env` and the package paths in `agents/tools/java_generator.py`.

---

## Roadmap

- [ ] Automatic PR creation after push
- [ ] Code review sub-agent
- [ ] Security scan integration (OWASP)
- [ ] Test generation (currently runs existing tests only)
- [ ] Parallel feature development
- [ ] CI/CD pipeline integration
- [ ] Multi-repository support

---

## Resources

- [Google ADK Documentation](https://google.github.io/adk-docs/)
- [Spring Boot Documentation](https://spring.io/projects/spring-boot)
- [GitHub REST API](https://docs.github.com/en/rest)
