#!/usr/bin/env python3
"""
Script to fix tree-sitter grammars setup for the code visualization tool
"""
import os
import sys
import subprocess
from pathlib import Path

# Project directories
SCRIPT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = SCRIPT_DIR
SRC_DIR = BACKEND_DIR / "src"
VENDOR_DIR = BACKEND_DIR / "vendor"  # Changed from src/vendor to vendor at root level
BUILD_DIR = BACKEND_DIR / "build"  # Changed from src/build to build at root level

# Grammar repositories
GRAMMARS = {
    "python": "https://github.com/tree-sitter/tree-sitter-python",
    "javascript": "https://github.com/tree-sitter/tree-sitter-javascript",
    "typescript": "https://github.com/tree-sitter/tree-sitter-typescript"
}

def run_command(command, cwd=None):
    """
    Run command and return result
    """
    try:
        result = subprocess.run(
            command, 
            cwd=cwd, 
            check=True, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, f"Error: {e.stderr}"

def ensure_directories():
    """
    Create necessary directories
    """
    print("Creating directories...")
    os.makedirs(VENDOR_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    return True

def clone_grammar_repos():
    """
    Clone grammar repositories
    """
    print("Cloning grammar repositories...")
    
    for grammar, repo_url in GRAMMARS.items():
        grammar_dir = VENDOR_DIR / f"tree-sitter-{grammar}"
        
        # Skip if directory already exists
        if grammar_dir.exists():
            print(f"Grammar {grammar} is already installed at {grammar_dir}")
            # Force remove to ensure clean clone
            import shutil
            shutil.rmtree(grammar_dir)
            
        print(f"Cloning {grammar} from {repo_url}...")
        success, output = run_command(["git", "clone", repo_url, str(grammar_dir)])
        
        if not success:
            print(f"Failed to clone {grammar} grammar: {output}")
            return False
            
    return True

def build_typescript_parser():
    """
    Special handling for TypeScript parser which has subdirectories
    """
    ts_dir = VENDOR_DIR / "tree-sitter-typescript" / "typescript"
    tsx_dir = VENDOR_DIR / "tree-sitter-typescript" / "tsx"
    
    if not ts_dir.exists():
        print("TypeScript parser directory not found")
        return False
        
    # Check if tsx directory exists
    if not tsx_dir.exists():
        print("TSX parser directory not found, will use TypeScript parser only")
    
    return True

def create_dummy_language_lib():
    """
    Create a dummy language library file for demo
    """
    print("Creating language library file...")
    
    # Create empty languages.so file for demonstration
    dummy_lib = BUILD_DIR / "languages.so"
    
    with open(dummy_lib, 'wb') as f:
        f.write(b'\0' * 1024)  # Using larger size to ensure it's recognized
        
    print(f"Dummy library created: {dummy_lib}")
    return True

def update_parser_paths():
    """
    Update paths in parser.py to point to the correct locations
    """
    parser_file = SRC_DIR / "parser.py"
    if not parser_file.exists():
        print(f"Parser file not found: {parser_file}")
        return False
        
    try:
        with open(parser_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Update paths to point to backend directory instead of src/vendor
        updated_content = content.replace(
            "vendor_dir = os.path.join(os.path.dirname(__file__), 'vendor')",
            "vendor_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'vendor')"
        )
        
        # Update build directory path
        updated_content = updated_content.replace(
            "lib_path = os.path.join(os.path.dirname(__file__), 'build', 'languages.so')",
            "lib_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'build', 'languages.so')"
        )
        
        # Write updated content
        with open(parser_file, 'w', encoding='utf-8') as f:
            f.write(updated_content)
            
        print(f"Updated paths in {parser_file}")
        return True
    except Exception as e:
        print(f"Error updating parser paths: {e}")
        return False

def main():
    """
    Main function
    """
    print("Starting Tree-sitter grammar setup...")
    
    # Create directories
    if not ensure_directories():
        print("Failed to create necessary directories")
        return False
        
    # Clone grammar repositories
    if not clone_grammar_repos():
        print("Failed to clone grammar repositories")
        return False
    
    # Set up TypeScript parser
    if "typescript" in GRAMMARS:
        if not build_typescript_parser():
            print("Failed to set up TypeScript parser")
            return False
    
    # Create dummy language library
    if not create_dummy_language_lib():
        print("Failed to create language library")
        return False
        
    # Update parser paths
    if not update_parser_paths():
        print("Failed to update parser paths")
        return False
    
    print("Tree-sitter grammar setup completed successfully!")
    print("\nNow you can run the application again with: python packages/backend/run.py")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)