"""The whole pipeline on the example. Needs Chrome or Chromium, Ghostscript and poppler.
The drawing is deterministic: the page tree.py writes for the example is compared byte for byte. It depends on the
versions of shapely (GEOS), numpy and Pillow, so CI installs the ones in constraints.txt. After an intended change
of the drawing, update GOLDEN with the hash printed by the failing test."""
import hashlib, json, math, os, shutil

import pytest

from conftest import EXAMPLES, needs_tools, run

GOLDEN = "620423fd1916ac041d3747bc0181fe499c59345c349bfe144c5a03d87d94aa32"
pytestmark = needs_tools


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_tree_matches_the_golden_file(example):
    r = run("tree.py", env={"TREE": str(example)})
    assert r.returncode == 0, r.stderr
    assert sha(example.parent / "_example.html") == GOLDEN
    assert (example.parent / "example_70x50cm.pdf").stat().st_size > 100_000
    for script in ("check.py", "measure.py"):
        r = run(script, env={"TREE": str(example)})
        assert r.returncode == 0, r.stdout + r.stderr


def test_layout_from_scratch_matches_the_committed_one(example):
    (example.parent / "example_layout.json").unlink()
    r = run("layout.py", "2013", env={"TREE": str(example), "CORES": "2"})
    assert r.returncode == 0, r.stdout + r.stderr
    with open(os.path.join(EXAMPLES, "example_layout.json"), encoding="utf-8") as f:
        want = json.load(f)
    got = json.loads((example.parent / "example_layout.json").read_text())
    assert got.keys() == want.keys()
    # float sums differ in the last digits between Python versions (3.12 changed sum()), nothing more
    assert max(math.dist(got[k], want[k]) for k in want) < 1e-6


def test_order_of_people_in_the_file_does_not_matter(example):
    cfg = json.loads(example.read_text(encoding="utf-8"))
    cfg["people"] = dict(reversed(list(cfg["people"].items())))
    example.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    assert run("tree.py", env={"TREE": str(example)}).returncode == 0
    assert sha(example.parent / "_example.html") == GOLDEN


def test_tree_without_layout_stops_with_a_message(example):
    (example.parent / "example_layout.json").unlink()
    r = run("tree.py", env={"TREE": str(example)})
    assert r.returncode != 0 and "No layout yet" in r.stderr


@pytest.mark.parametrize("folder", ["a b", "x#1", "p%d", "pct%41x"])
def test_odd_folder_names(example, folder):
    d = example.parent / folder
    d.mkdir()
    for f in example.parent.glob("example*"): shutil.move(str(f), d)
    r = run("make.py", str(d / "example.json"), "--preview")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (d / "example_70x50cm_preview.jpg").exists()
    assert not [f for f in os.listdir(d) if f.startswith("_tmp_")]


def test_make_rejects_bad_options(example):
    for args in (["--size", "0x0"], ["--bleed", "-1"], ["--nonsense"]):
        r = run("make.py", str(example), *args)
        assert r.returncode == 2 and "Traceback" not in r.stderr, args


def test_booklet_without_network_has_no_map_and_leaves_no_broken_tiles(example, tmp_path):
    assert run("tree.py", env={"TREE": str(example)}).returncode == 0
    cache = tmp_path / "cache"
    r = run("booklet.py", str(example), env={"XDG_CACHE_HOME": str(cache), "https_proxy": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
    assert r.returncode == 0, r.stderr
    assert "No map in the booklet" in r.stdout
    assert (example.parent / "example_booklet_A4.pdf").exists()
    assert not [f for _, _, fs in os.walk(cache / "family-tree-print") for f in fs]


def test_labels_are_escaped(example):
    cfg = json.loads(example.read_text(encoding="utf-8"))
    cfg["labels"] = {"father_side": "Mum & <Dad>"}
    example.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    assert run("tree.py", env={"TREE": str(example)}).returncode == 0
    page = (example.parent / "_example.html").read_text(encoding="utf-8")
    assert "Mum &amp; &lt;Dad&gt;" in page and "<Dad>" not in page
    r = run("check.py", env={"TREE": str(example)})
    assert r.returncode == 0, r.stdout


def test_setup_check_names_a_browser_that_cannot_start():
    r = run("make.py", "--check-setup", env={"FTP_BROWSER": "false"})      # `false` exists and always fails, like a browser blocked by a sandbox
    assert r.returncode != 0 and "did not load a page" in r.stderr and "sandbox" in r.stderr, r.stderr
