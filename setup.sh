#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Code Analyzer Setup Script ===${NC}"
echo -e "This script will help you set up the code analyzer project."

# Function to check if a command exists
check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}$1 is not installed. Please install it and try again.${NC}"
        return 1
    fi
    return 0
}

# Check for required tools
echo -e "\n${YELLOW}Checking required tools...${NC}"
required_tools=("python3" "pip" "node" "pnpm" "git")
missing_tools=false

for tool in "${required_tools[@]}"; do
    if check_command $tool; then
        echo -e "✓ $tool is installed"
    else
        missing_tools=true
    fi
done

if $missing_tools; then
    echo -e "${RED}Please install the missing tools and run this script again.${NC}"
    exit 1
fi

# Python version check
python_version=$(python3 --version | awk '{print $2}')
echo -e "Python version: $python_version"

# Node version check
node_version=$(node --version)
echo -e "Node version: $node_version"

# Check if this is a git repository
if [ ! -d ".git" ]; then
    echo -e "\n${YELLOW}Initializing Git repository...${NC}"
    git init
    echo -e "✓ Git repository initialized"
fi

# Install backend dependencies
echo -e "\n${YELLOW}Installing backend dependencies...${NC}"
if [ -f "packages/backend/requirements.txt" ]; then
    pip install -r packages/backend/requirements.txt
    echo -e "✓ Backend dependencies installed"
else
    echo -e "${RED}Backend requirements.txt not found${NC}"
fi

# Install frontend dependencies
echo -e "\n${YELLOW}Installing frontend dependencies...${NC}"
if [ -d "packages/frontend/demo" ]; then
    cd packages/frontend/demo
    pnpm install
    cd ../../..
    echo -e "✓ Frontend dependencies installed"
else
    echo -e "${RED}Frontend directory not found${NC}"
fi

# Install root dependencies
echo -e "\n${YELLOW}Installing root dependencies...${NC}"
pnpm install
echo -e "✓ Root dependencies installed"

echo -e "\n${GREEN}=== Setup Complete ===${NC}"
echo -e "To run the backend: ${YELLOW}pnpm run start:backend${NC}"
echo -e "To run the frontend: ${YELLOW}pnpm run start:frontend${NC}"
echo -e "To run both together: ${YELLOW}pnpm run dev${NC}"
echo -e "\nHappy coding! 🚀"