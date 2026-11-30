import sys, os
# Ensure repo root is in PYTHONPATH for test imports
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ""))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
