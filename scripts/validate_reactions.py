"""Check data/reactions.json for missing fields, unknown nodes and duplicate edges.

Run from the project folder:  python scripts/validate_reactions.py
"""

import sys
from pathlib import Path

# Let this script import the trainer package from the folder above.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from trainer.data_loader import load_data  # noqa: E402
from trainer.validation import validate_data  # noqa: E402


def main():
    data = load_data()
    errors = validate_data(data)
    if errors:
        print(f"Found {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)

    to_check = sum(reaction["needs_check"] for reaction in data["reactions"])
    print(
        f"OK: {len(data['nodes'])} nodes, {len(data['reactions'])} reactions, "
        f"{len(data['extra_reactions'])} extra reactions. "
        f"{to_check} reaction(s) marked for checking."
    )


if __name__ == "__main__":
    main()
