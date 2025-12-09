#!/usr/bin/env python3
"""Extract dependencies from pyproject.toml to requirements.txt format"""
import re
import sys

def extract_dependencies(pyproject_path='pyproject.toml'):
    """Extract dependencies from pyproject.toml"""
    with open(pyproject_path, 'r') as f:
        content = f.read()
    
    # Extract dependencies từ [project] section
    match = re.search(r'\[project\].*?dependencies\s*=\s*\[(.*?)\]', content, re.DOTALL)
    if not match:
        return []
    
    deps_text = match.group(1)
    deps = []
    
    for line in deps_text.split('\n'):
        line = line.strip()
        # Skip empty lines and comments
        if not line or line.startswith('#'):
            continue
        
        # Extract package name và version từ dòng "package==version" hoặc "package>=version"
        dep_match = re.search(r'"([^"]+)"', line)
        if dep_match:
            deps.append(dep_match.group(1))
    
    return deps

if __name__ == '__main__':
    deps = extract_dependencies()
    if deps:
        print('\n'.join(deps))
    else:
        sys.exit(1)

