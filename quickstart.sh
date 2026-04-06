#!/bin/bash

# ADK SDLC Flow - Quick Start Script
# This script helps you set up and run the project quickly

set -e  # Exit on error

echo "========================================"
echo "ADK SDLC Flow - Quick Start"
echo "========================================"
echo ""

# Check prerequisites
echo "[1/6] Checking prerequisites..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.10 or higher."
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d ' ' -f 2 | cut -d '.' -f 1,2)
echo "✓ Python $PYTHON_VERSION found"

# Check Java
if ! command -v java &> /dev/null; then
    echo "❌ Java is not installed. Please install Java 17 or higher."
    exit 1
fi
echo "✓ Java found"

# Check Maven
if ! command -v mvn &> /dev/null; then
    echo "❌ Maven is not installed. Please install Maven 3.8 or higher."
    exit 1
fi
echo "✓ Maven found"

# Check Git
if ! command -v git &> /dev/null; then
    echo "❌ Git is not installed. Please install Git."
    exit 1
fi
echo "✓ Git found"

echo ""
echo "[2/6] Setting up Python environment..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
echo "✓ Dependencies installed"

echo ""
echo "[3/6] Setting up environment variables..."

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env file with your credentials:"
    echo "   - GITHUB_TOKEN (required)"
    echo "   - GITHUB_REPO (required)"
    echo "   - GOOGLE_API_KEY (required)"
    echo ""
    read -p "Press Enter when you have configured .env, or Ctrl+C to exit..."
else
    echo "✓ .env file already exists"
fi

# Validate .env has required vars
if ! grep -q "GITHUB_TOKEN=" .env || ! grep -q "GITHUB_REPO=" .env || ! grep -q "GOOGLE_API_KEY=" .env; then
    echo "⚠️  Warning: .env file may be incomplete. Please ensure all required variables are set."
fi

echo ""
echo "[4/6] Building banking application..."

cd banking-app

# Check if already built
if [ ! -d "target" ]; then
    echo "Building with Maven..."
    mvn clean install -q
    echo "✓ Build complete"
else
    echo "✓ Banking app already built (skipping)"
fi

cd ..

echo ""
echo "[5/6] Initializing Git repository (if needed)..."

cd banking-app

if [ ! -d ".git" ]; then
    echo "Initializing Git repository..."
    git init
    git add .
    git commit -m "Initial banking application setup"
    echo "✓ Git repository initialized"
    echo ""
    echo "⚠️  Note: You should add a remote:"
    echo "   git remote add origin https://github.com/your-username/banking-app.git"
    echo "   git push -u origin main"
else
    echo "✓ Git repository already initialized"
fi

cd ..

echo ""
echo "[6/6] Running a test..."

# Quick validation
echo "Testing BRD parser..."
python3 -c "from agents.tools.brd_parser import parse_brd; print('✓ BRD parser works')" 2>&1 || echo "⚠️  BRD parser test failed"

echo ""
echo "========================================"
echo "Setup Complete! 🎉"
echo "========================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Ensure your .env file is configured with:"
echo "   - GITHUB_TOKEN"
echo "   - GITHUB_REPO"
echo "   - GOOGLE_API_KEY"
echo ""
echo "2. Run the workflow:"
echo "   python -m agents.orchestrator --brd brds/sample_features.md"
echo ""
echo "3. Or run with fewer issues:"
echo "   python -m agents.orchestrator --brd brds/sample_features.md --max-issues 1"
echo ""
echo "4. Check the documentation:"
echo "   - README.md - Overview"
echo "   - SETUP_GUIDE.md - Detailed setup"
echo "   - PROJECT_SUMMARY.md - Complete summary"
echo ""
echo "For help: python -m agents.orchestrator --help"
echo ""
