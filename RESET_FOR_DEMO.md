# Reset Repository for Demo - Clean Slate Guide

This guide shows you how to clean up your GitHub repository and reset to initial state for running multiple demos.

## Current State Analysis

Your repository: `https://github.com/thecloudranger/simple-bank-app`

**Current situation:**
- ✓ Has `main` branch with initial banking app
- ✓ Has feature branches (e.g., `feature/transaction-processing`)
- ✓ Has open PRs that need review
- ✓ May have commits with build artifacts (need cleanup)

**Goal:** Reset to clean state for demo runs

## Option 1: Clean Slate (Recommended for Demos)

This completely resets your repo to the initial state.

### Step 1: Backup Current State (Optional)

If you want to keep current work:

```bash
cd simple-bank-app

# Create a backup branch
git checkout main
git pull
git checkout -b backup-before-reset
git push origin backup-before-reset

# Note: This preserves all your current work
```

### Step 2: Close All Open PRs

```bash
# List all open PRs
gh pr list

# Close each PR without merging
gh pr close 1  # Replace with actual PR numbers
gh pr close 2
gh pr close 3

# Or close all at once
gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {}
```

### Step 3: Delete All Feature Branches

```bash
# Delete remote feature branches
git push origin --delete feature/account-management
git push origin --delete feature/transaction-processing
git push origin --delete feature/account-transfer
git push origin --delete feature/interest-calculation

# Or delete all feature/* branches at once
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}

# Delete local feature branches
git branch | grep 'feature/' | xargs git branch -D
```

### Step 4: Reset Main Branch to Clean State

**Option A: Reset to Initial Commit (Nuclear)**

```bash
cd simple-bank-app
git checkout main
git pull

# Find your initial commit (when you first created the banking app)
git log --oneline --reverse

# Output example:
# abc1234 Initial banking application setup
# def5678 feat: Account Management Service
# ...

# Reset to initial commit
git reset --hard abc1234  # Use your actual initial commit hash

# Force push (WARNING: This deletes all subsequent commits)
git push origin main --force
```

**Option B: Keep Main, Just Clean Working Directory**

```bash
cd simple-bank-app
git checkout main
git pull

# Clean any uncommitted changes
git reset --hard HEAD
git clean -fdx  # Removes all untracked files

# Ensure .gitignore exists
cp /path/to/adk-sdlc-flow/banking-app/.gitignore .gitignore
git add .gitignore
git commit -m "chore: add .gitignore for clean demos"
git push origin main
```

### Step 5: Verify Clean State

```bash
# Should show clean working tree
git status

# Should show only main branch
git branch -a

# Should show no open PRs
gh pr list

# Should show only initial commits
git log --oneline
```

**Your repo is now ready for demos!** ✨

## Option 2: Archive and Start Fresh

If you want to completely start over:

### Step 1: Archive Old Repository

On GitHub:
1. Go to `https://github.com/thecloudranger/simple-bank-app`
2. Settings → General → Danger Zone
3. Click "Archive this repository"
4. Confirm

Or rename it:
1. Settings → General → Repository name
2. Rename to `simple-bank-app-old`

### Step 2: Create New Repository

```bash
# On GitHub, create new repo: simple-bank-app

cd adk-sdlc-flow/banking-app

# Initialize as new repo
rm -rf .git
git init
git add .
git commit -m "Initial banking application setup"

# Connect to new GitHub repo
git remote add origin https://github.com/thecloudranger/simple-bank-app.git
git branch -M main
git push -u origin main
```

### Step 3: Update ADK Configuration

```bash
cd adk-sdlc-flow

# Update .env
nano .env

# Ensure it points to new repo
GITHUB_REPO=thecloudranger/simple-bank-app
```

**Fresh start complete!** 🎉

## Option 3: Keep History, Clean Branches

If you want to keep commit history but clean up branches:

```bash
cd simple-bank-app

# 1. Checkout main
git checkout main
git pull

# 2. Close all PRs (don't merge)
gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {}

# 3. Delete all feature branches (local and remote)
git branch | grep 'feature/' | xargs git branch -D
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}

# 4. Clean working directory
git reset --hard HEAD
git clean -fdx

# 5. Ensure .gitignore exists
# (Copy from adk-sdlc-flow/banking-app/.gitignore)
```

**Result:** Clean `main` branch, no feature branches, ready for new demo runs.

## Demo Workflow Setup

After resetting, here's the recommended demo workflow:

### Pre-Demo Setup (One Time)

```bash
cd adk-sdlc-flow

# 1. Ensure .env is configured
cat .env
# Should have: GITHUB_TOKEN, GITHUB_REPO, GOOGLE_API_KEY

# 2. Ensure banking-app builds
cd banking-app
mvn clean test
cd ..

# 3. Verify GitHub connection
python -c "from agents.tools.github_api import GitHubAPI; gh = GitHubAPI(); print('✓ Connected to:', gh.repo.full_name)"

# 4. Verify agents work
python playground.py --agent config
```

### Running a Demo

```bash
# Demo Run 1: Process 2 features
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 2

# Result:
# - Creates 2 GitHub issues
# - Creates 2 feature branches
# - Commits code to branches
# - Shows test reports
# - PRs ready for review
```

### Between Demos (Quick Reset)

If you want to run multiple demos back-to-back:

```bash
cd simple-bank-app

# Quick cleanup script
cat > reset_demo.sh << 'EOF'
#!/bin/bash
echo "Cleaning up demo branches..."

# Close all PRs
gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {}

# Delete feature branches
git checkout main
git branch | grep 'feature/' | xargs git branch -D
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}

# Clean working directory
git reset --hard HEAD
git clean -fdx

echo "✓ Ready for next demo!"
EOF

chmod +x reset_demo.sh

# Run between demos
./reset_demo.sh
```

### Full Demo Cycle

```
1. Initial State
   └─ main branch (clean banking app)

2. Run Demo
   └─ python -m agents.orchestrator --brd brds/sample_features.md --max-issues 2
      ├─ Creates: feature/account-management
      ├─ Creates: feature/transaction-processing
      └─ Opens: 2 PRs

3. Review Results
   └─ Check PRs on GitHub
      └─ Show generated code, tests, commits

4. Reset for Next Demo
   └─ ./reset_demo.sh
      ├─ Closes PRs
      ├─ Deletes branches
      └─ Returns to clean state

5. Repeat
   └─ Ready for next demo run!
```

## Managing Multiple Demo Scenarios

### Scenario 1: Demo with 1 Feature

```bash
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 1
# Quick demo, shows one complete cycle
```

### Scenario 2: Demo with Different BRD

Create custom BRD:

```bash
cat > brds/demo_features.md << 'EOF'
# Banking Demo Features

## Feature 1: Account Balance Check

**Priority:** High
**Feature Tag:** balance-check

### User Story
As a customer, I want to check my account balance online.

### Acceptance Criteria
- Display current balance
- Show last transaction date
- Update in real-time

### Technical Notes
- Add getBalance() method to AccountService
- Create BalanceController endpoint
EOF

# Run with custom BRD
python -m agents.orchestrator --brd brds/demo_features.md --max-issues 1
```

### Scenario 3: Show Failure Case

Intentionally create a scenario where tests fail (for demo purposes):

```bash
# Modify test executor to simulate failure
# (For demo only - shows what happens when tests fail)

# Run demo - will show test failure and no commit
```

## Quick Reference: Reset Commands

### Nuclear Reset (Everything)

```bash
cd simple-bank-app
git checkout main
git reset --hard <initial-commit-hash>
git push origin main --force
gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {}
git branch | grep 'feature/' | xargs git branch -D
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}
```

### Soft Reset (Keep Main, Clean Branches)

```bash
cd simple-bank-app
gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {}
git checkout main
git branch | grep 'feature/' | xargs git branch -D
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}
git reset --hard HEAD
git clean -fdx
```

### Quick Demo Reset (Between Runs)

```bash
cd simple-bank-app
./reset_demo.sh  # (Use script from above)
```

## Automated Demo Reset Script

Create a comprehensive reset script:

```bash
cat > /path/to/adk-sdlc-flow/reset_for_demo.sh << 'EOF'
#!/bin/bash

set -e

echo "============================================"
echo "Resetting Repository for Demo"
echo "============================================"

cd banking-app

echo ""
echo "[1/5] Closing all open PRs..."
gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {} 2>/dev/null || echo "No PRs to close"

echo ""
echo "[2/5] Deleting feature branches (remote)..."
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {} 2>/dev/null || echo "No remote branches to delete"

echo ""
echo "[3/5] Deleting feature branches (local)..."
git checkout main 2>/dev/null
git branch | grep 'feature/' | xargs git branch -D 2>/dev/null || echo "No local branches to delete"

echo ""
echo "[4/5] Cleaning working directory..."
git reset --hard HEAD
git clean -fdx

echo ""
echo "[5/5] Verifying clean state..."
echo "Current branch: $(git branch --show-current)"
echo "Open PRs: $(gh pr list --json number --jq 'length')"
echo "Feature branches: $(git branch | grep -c 'feature/' || echo 0)"

echo ""
echo "============================================"
echo "✓ Repository reset complete!"
echo "Ready for demo run."
echo "============================================"
EOF

chmod +x reset_for_demo.sh
```

Use it:

```bash
# Before each demo
./reset_for_demo.sh

# Run demo
python -m agents.orchestrator --brd brds/sample_features.md --max-issues 2

# After demo, reset again
./reset_for_demo.sh
```

## Troubleshooting

### Issue: Can't delete branch (PR open)

```bash
# Force close PR first
gh pr close <number>

# Then delete branch
git push origin --delete <branch-name>
```

### Issue: Branch not fully merged warning

```bash
# Force delete
git branch -D <branch-name>
git push origin --delete <branch-name>
```

### Issue: Can't force push to main (protected)

On GitHub:
1. Settings → Branches
2. Find "main" branch protection rule
3. Temporarily disable or add yourself to bypass list
4. Force push
5. Re-enable protection

### Issue: Too many branches to delete manually

```bash
# Delete all at once (be careful!)
git branch | grep 'feature/' | xargs git branch -D
git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}
```

## Best Practices for Demos

### Before Demo

1. ✅ Reset repo to clean state
2. ✅ Verify no open PRs
3. ✅ Ensure main branch is clean
4. ✅ Test that orchestrator works
5. ✅ Prepare your BRD file

### During Demo

1. ✅ Show the BRD file first
2. ✅ Run orchestrator with screen visible
3. ✅ Highlight test execution and reports
4. ✅ Show GitHub issues being created
5. ✅ Show PRs with clean commits (no build artifacts!)
6. ✅ Show test report in terminal

### After Demo

1. ✅ Show the PRs on GitHub
2. ✅ Show the generated code
3. ✅ Show the test files
4. ✅ Explain commit safety (tests must pass)
5. ✅ Reset for next demo

## Summary

### Quick Commands

```bash
# Full reset
cd simple-bank-app && git checkout main && gh pr list --json number --jq '.[].number' | xargs -I {} gh pr close {} && git branch | grep 'feature/' | xargs git branch -D && git branch -r | grep 'origin/feature/' | sed 's|origin/||' | xargs -I {} git push origin --delete {}

# Run demo
cd adk-sdlc-flow && python -m agents.orchestrator --brd brds/sample_features.md --max-issues 2

# Repeat!
```

### What Gets Reset

- ❌ Removes: All feature branches
- ❌ Removes: All open PRs
- ❌ Removes: Uncommitted changes
- ✅ Keeps: Main branch
- ✅ Keeps: Initial banking app code
- ✅ Keeps: Git history (unless nuclear reset)

### What Stays

- ✅ GitHub repository
- ✅ Initial banking application
- ✅ Main branch history
- ✅ Your GitHub token/credentials
- ✅ ADK agent code

---

**You can now run unlimited demos with a clean slate each time!** 🎬
