#!/bin/bash

# Reset Demo Script - Clean GitHub Repository for Fresh Demos
# Usage: ./reset_demo.sh [--nuclear]

set -e

BANKING_APP_PATH="${BANKING_APP_PATH:-./banking-app}"
NUCLEAR_RESET=false

# Parse arguments
if [[ "$1" == "--nuclear" ]]; then
    NUCLEAR_RESET=true
fi

echo "============================================"
echo "🧹 Resetting Repository for Demo"
echo "============================================"
echo ""

# Check if gh CLI is installed
if ! command -v gh &> /dev/null; then
    echo "⚠️  GitHub CLI (gh) not found. Install with: brew install gh"
    echo "   Skipping PR operations..."
    GH_AVAILABLE=false
else
    GH_AVAILABLE=true
fi

# Navigate to banking app
if [ ! -d "$BANKING_APP_PATH" ]; then
    echo "❌ Banking app not found at: $BANKING_APP_PATH"
    echo "   Set BANKING_APP_PATH environment variable or run from adk-sdlc-flow/"
    exit 1
fi

cd "$BANKING_APP_PATH"

echo "[1/6] Current state:"
echo "   Branch: $(git branch --show-current)"
echo "   Feature branches: $(git branch | grep -c 'feature/' || echo 0)"

# Step 1: Close all PRs
if [ "$GH_AVAILABLE" = true ]; then
    echo ""
    echo "[2/6] Closing all open pull requests..."

    PR_COUNT=$(gh pr list --json number --jq 'length' 2>/dev/null || echo 0)

    if [ "$PR_COUNT" -gt 0 ]; then
        echo "   Found $PR_COUNT open PRs"
        gh pr list --json number --jq '.[].number' | while read -r pr_num; do
            echo "   Closing PR #$pr_num..."
            gh pr close "$pr_num" --comment "Closing for demo reset" 2>/dev/null || true
        done
        echo "   ✓ Closed $PR_COUNT PRs"
    else
        echo "   ✓ No open PRs to close"
    fi
else
    echo ""
    echo "[2/6] Skipping PR closure (gh CLI not available)"
fi

# Step 2: Switch to main
echo ""
echo "[3/6] Switching to main branch..."
git checkout main 2>/dev/null || git checkout master 2>/dev/null || {
    echo "   ⚠️  Could not checkout main/master branch"
    exit 1
}
git pull 2>/dev/null || echo "   ⚠️  Could not pull latest (offline?)"
echo "   ✓ On main branch"

# Step 3: Delete remote feature branches
echo ""
echo "[4/6] Deleting remote feature branches..."

REMOTE_BRANCHES=$(git branch -r | grep 'origin/feature/' | sed 's|origin/||' || true)

if [ -n "$REMOTE_BRANCHES" ]; then
    REMOTE_COUNT=$(echo "$REMOTE_BRANCHES" | wc -l | tr -d ' ')
    echo "   Found $REMOTE_COUNT remote feature branches"

    echo "$REMOTE_BRANCHES" | while read -r branch; do
        if [ -n "$branch" ]; then
            echo "   Deleting origin/$branch..."
            git push origin --delete "$branch" 2>/dev/null || echo "     (already deleted)"
        fi
    done
    echo "   ✓ Deleted remote branches"
else
    echo "   ✓ No remote feature branches to delete"
fi

# Step 4: Delete local feature branches
echo ""
echo "[5/6] Deleting local feature branches..."

LOCAL_BRANCHES=$(git branch | grep 'feature/' || true)

if [ -n "$LOCAL_BRANCHES" ]; then
    LOCAL_COUNT=$(echo "$LOCAL_BRANCHES" | wc -l | tr -d ' ')
    echo "   Found $LOCAL_COUNT local feature branches"

    echo "$LOCAL_BRANCHES" | while read -r branch; do
        branch_clean=$(echo "$branch" | xargs)  # Trim whitespace
        if [ -n "$branch_clean" ]; then
            echo "   Deleting $branch_clean..."
            git branch -D "$branch_clean" 2>/dev/null || true
        fi
    done
    echo "   ✓ Deleted local branches"
else
    echo "   ✓ No local feature branches to delete"
fi

# Step 5: Clean working directory
echo ""
echo "[6/6] Cleaning working directory..."
git reset --hard HEAD
git clean -fdx
echo "   ✓ Working directory clean"

# Nuclear option: Reset to initial commit
if [ "$NUCLEAR_RESET" = true ]; then
    echo ""
    echo "⚠️  NUCLEAR RESET REQUESTED"
    echo ""
    echo "This will reset main branch to the first commit."
    echo "All subsequent commits will be lost!"
    echo ""
    read -p "Are you sure? Type 'yes' to continue: " -r
    echo

    if [[ $REPLY == "yes" ]]; then
        echo "Finding initial commit..."
        INITIAL_COMMIT=$(git log --reverse --oneline | head -n 1 | awk '{print $1}')

        if [ -n "$INITIAL_COMMIT" ]; then
            echo "Resetting to: $INITIAL_COMMIT"
            git reset --hard "$INITIAL_COMMIT"

            echo ""
            read -p "Force push to origin? (yes/no): " -r
            if [[ $REPLY == "yes" ]]; then
                echo "Force pushing..."
                git push origin main --force
                echo "   ✓ Force push complete"
            fi
        fi
    else
        echo "Nuclear reset cancelled"
    fi
fi

# Final verification
echo ""
echo "============================================"
echo "✅ Reset Complete!"
echo "============================================"
echo ""
echo "Current state:"
echo "   Branch: $(git branch --show-current)"
echo "   Working directory: $(git status --short | wc -l | tr -d ' ') changes"
echo "   Feature branches: $(git branch | grep -c 'feature/' || echo 0)"

if [ "$GH_AVAILABLE" = true ]; then
    echo "   Open PRs: $(gh pr list --json number --jq 'length' 2>/dev/null || echo '?')"
fi

echo ""
echo "✨ Repository is clean and ready for demo!"
echo ""
echo "Next steps:"
echo "  cd $(dirname "$PWD")"
echo "  python -m agents.orchestrator --brd brds/sample_features.md --max-issues 2"
echo ""
