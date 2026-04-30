"""Shared helper: locate the demo repo root and load the seed input.

Resolvers run from inside the host 8OS process; they need to reach back
into this demo repo to read the seed text. Path resolution uses
`Path(__file__)` so the helper works regardless of where 8OS is checked
out.
"""

from __future__ import annotations

from pathlib import Path


def demo_repo_root() -> Path:
    """Return the absolute path to the decomposition-strategy-demo repo root.

    `__file__` is `<repo>/harness/_seed_loader.py`. Two .parent calls take
    us to the repo root.
    """
    return Path(__file__).resolve().parent.parent


def load_seed_text(seed_input_path: str) -> str:
    """Read the seed input file from the demo repo. The path is the
    relative path declared in the program's `params.seed_input_path`."""
    abs_path = demo_repo_root() / seed_input_path
    if not abs_path.exists():
        raise FileNotFoundError(
            f"seed input not found at {abs_path} "
            f"(seed_input_path={seed_input_path!r}, demo_repo={demo_repo_root()})"
        )
    return abs_path.read_text(encoding="utf-8")
