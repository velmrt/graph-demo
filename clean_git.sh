#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Cleaning Nested Git Repositories ===${NC}"

# Find all .git directories in the nested repositories
NESTED_GITS=$(find packages -name ".git" -type d | grep -v "^.git$")

if [ -z "$NESTED_GITS" ]; then
    echo -e "${YELLOW}No nested .git directories found.${NC}"
else
    echo -e "${YELLOW}Found the following nested .git directories:${NC}"
    echo "$NESTED_GITS"
    
    echo -e "\n${YELLOW}Removing nested .git directories...${NC}"
    for git_dir in $NESTED_GITS; do
        rm -rf "$git_dir"
        echo -e "Removed: $git_dir"
    done
    
    echo -e "\n${GREEN}All nested .git directories have been removed.${NC}"
fi

echo -e "\n${YELLOW}Now you can safely add all files to the main repository:${NC}"
echo -e "git add ."
echo -e "git commit -m \"Initial commit\"\n"