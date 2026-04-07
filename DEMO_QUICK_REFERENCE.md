# Demo Quick Reference

## New Machine Setup (once per machine)

```bash
# 1. Copy and fill in credentials
cp .env.example .env
# Required: GITHUB_TOKEN, GITHUB_REPO, GOOGLE_API_KEY
# Required for commits: GIT_USER_NAME, GIT_USER_EMAIL
#   e.g. GIT_USER_NAME=Demo User
#        GIT_USER_EMAIL=demo@example.com
# (These are set per-repo automatically — no global git config needed)

# 2. Install dependencies
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. Verify the banking app builds
cd banking-app && mvn test -q && cd ..
```

---

## Before Every Demo

```bash
cd banking-app && gh pr list    # no open PRs?
git branch | grep feature       # no stale branches?
git branch --show-current       # on main?
mvn test -q                     # tests green?
cd ..
```

Full reset if needed: `./reset_demo.sh`

---

## Running the Demo

### ADK Playground (recommended — shows multi-agent graph)

```bash
source venv/bin/activate
adk web .
# Open http://localhost:8000, select "agents"
```

Chat prompts in order:
1. `Analyze the BRD` — safe, read-only
2. `List open GitHub issues` — confirms GitHub auth
3. `What's the current git status?` — confirms git state
4. `Run the full pipeline for 1 feature` — full end-to-end (confirm when prompted)

### CLI (faster, good for live terminal demo)

```bash
source venv/bin/activate

# 1 feature (~2 min)
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 1

# 2 features (~4 min)
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 2
```

---

## What to Highlight

- BRD parsed → GitHub issue created with labels
- Feature branch created from main
- Java code generated and written to `src/`
- Compilation checked; errors auto-fixed by AI (up to 3 attempts)
- Full Maven test suite runs before any commit
- Only `src/` staged — no `target/`, no `.class` files
- Commit references the issue number
- Push to `feature/<tag>` branch

---

## After the Demo

```bash
# Check results
gh pr list -R thecloudranger/simple-bank-app
git -C banking-app log --oneline -5
git -C banking-app branch -a | grep feature

# Reset for next run
./reset_demo.sh
```

---

## Quick Status Check

```bash
echo "Branch: $(git -C banking-app branch --show-current)" && \
echo "Feature branches: $(git -C banking-app branch -a | grep -c feature || echo 0)" && \
echo "Open PRs: $(gh pr list -R thecloudranger/simple-bank-app --json number --jq 'length')"
```

## Custom BRD Demo

```bash
cat > brds/demo_custom.md << 'EOF'
# Custom Demo

## Feature 1: Account Balance API

**Priority:** High
**Feature Tag:** balance-api

### User Story
As a mobile app, I want to fetch account balance via REST API.

### Acceptance Criteria
- GET /api/accounts/{id}/balance returns JSON with balance
- Returns 404 if account not found

### Technical Notes
- Add endpoint to AccountController
- Use AccountRepository to fetch balance
EOF

python -m agents.orchestrator --brd brds/demo_custom.md --max-issues 1
```
