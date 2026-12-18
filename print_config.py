"""Print the claude_desktop_config.json entry for this folder."""

import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
entry = {
    "mcpServers": {
        "bibleworks": {
            "command": sys.executable,
            "args": [os.path.join(here, "server.py")],
        }
    }
}
print(json.dumps(entry, indent=2))
print("\nIf your config already has an \"mcpServers\" section, add only the \"bibleworks\" part inside it.")
