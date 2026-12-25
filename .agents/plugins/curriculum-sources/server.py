#!/usr/bin/env python3
"""Launcher for the curriculum-sources MCP server. Needs the repository's packages installed.

Owner: owner
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from integrations.curriculum_sources.server import main

if __name__ == "__main__":
    main()
