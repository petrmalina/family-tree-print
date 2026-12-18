import os, shutil, subprocess, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "family-tree-print", "scripts")
EXAMPLES = os.path.join(ROOT, "examples")
sys.path.insert(0, SCRIPTS)


def run(script, *args, env=None, cwd=None):
    """runs one of the scripts like a user would; returns the CompletedProcess"""
    e = {k: v for k, v in os.environ.items() if not k.startswith("FTP_") and k != "TREE"}
    e.update(env or {})
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True, env=e, cwd=cwd, timeout=900)


@pytest.fixture
def example(tmp_path):
    """a copy of the example definition with its layout, story and facts, in a fresh folder"""
    for f in ("example.json", "example_layout.json", "example_story.md", "example_facts.md", "example.ged"):
        shutil.copy(os.path.join(EXAMPLES, f), tmp_path)
    return tmp_path / "example.json"


def tools_missing():
    import tools
    return [p for p, ok in (("Chrome", tools.find_browser()), ("gs", shutil.which("gs")), ("pdftoppm", shutil.which("pdftoppm"))) if not ok]


needs_tools = pytest.mark.skipif(bool(tools_missing()) and not os.environ.get("CI"),      # in CI a missing tool is a failure, not a skip
                                 reason="needs Chrome or Chromium, Ghostscript and poppler")
