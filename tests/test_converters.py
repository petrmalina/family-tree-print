"""GEDCOM and rodokmen converters, run as scripts."""
import json, os

import definition as d
from conftest import EXAMPLES, run

GED = os.path.join(EXAMPLES, "example.ged")


def test_gedcom_example_gives_a_valid_definition(tmp_path):
    out = tmp_path / "jana.json"
    r = run("from_gedcom.py", GED, "Jana Nováková", str(out))
    assert r.returncode == 0, r.stderr
    cfg = json.loads(out.read_text(encoding="utf-8"))
    assert d.validate(d.normalize(cfg)) == []
    assert cfg["people"]["1"]["given"] == "Jana" and len(cfg["people"]) == 22


def test_gedcom_does_not_overwrite_without_force(tmp_path):
    out = tmp_path / "jana.json"
    out.write_text("edited by hand", encoding="utf-8")
    r = run("from_gedcom.py", GED, "Jana Nováková", str(out))
    assert r.returncode != 0 and "--force" in r.stderr and out.read_text(encoding="utf-8") == "edited by hand"
    assert run("from_gedcom.py", GED, "Jana Nováková", str(out), "--force").returncode == 0


def test_gedcom_ansi_encoding_from_the_header(tmp_path):
    ged = tmp_path / "es.ged"
    ged.write_bytes("0 HEAD\n1 CHAR ANSI\n0 @I1@ INDI\n1 NAME Inés /Peña/\n1 FAMC @F1@\n0 @I2@ INDI\n1 NAME José /Peña/\n0 @F1@ FAM\n1 HUSB @I2@\n0 TRLR\n".encode("cp1252"))
    out = tmp_path / "es.json"
    r = run("from_gedcom.py", str(ged), "I1", str(out), "--lang", "es")
    assert r.returncode == 0, r.stderr
    cfg = json.loads(out.read_text(encoding="utf-8"))
    assert (cfg["people"]["1"]["given"], cfg["people"]["1"]["surname"]) == ("Inés", "Peña")
    assert cfg["people"]["3"] == {"given": "?"}                      # the unknown mother is filled in
    assert d.validate(d.normalize(cfg)) == []


def test_gedcom_bad_option_value_gives_usage_not_a_traceback(tmp_path):
    r = run("from_gedcom.py", GED, "--generations")
    assert r.returncode != 0 and "Traceback" not in r.stderr


def test_rodokmen_reads_data_without_running_it(tmp_path):
    proj = tmp_path / "proj" / "data"
    proj.mkdir(parents=True)
    marker = tmp_path / "was_run"
    (proj / "osoby.py").write_text(
        f"import pathlib\npathlib.Path({str(marker)!r}).write_text('x')\n"
        "P = {\n 1: dict(n='Anna Nováková', y='* 1990', st='doc', f=[], note='Žijící'),\n"
        " 2: dict(n='Jan Novák', y='1950–2020', st='doc', f=['* 1. 1. 1950 Hořice', 'kovář']),\n"
        " 3: dict(n='Marie Dvořáková', y='1952–2021', st='doc', f=[]),\n}\nSAME = {}\n", encoding="utf-8")
    out = tmp_path / "tree.json"
    r = run("from_rodokmen.py", str(tmp_path / "proj"), "1", str(out))
    assert r.returncode == 0, r.stderr
    assert not marker.exists()
    cfg = json.loads(out.read_text(encoding="utf-8"))
    assert cfg["people"]["2"]["occupation"] == "kovář" and cfg["people"]["2"]["place"] == "Hořice"
    assert "facts" not in cfg["people"]["1"]                       # living: name and year only


def test_rodokmen_refuses_code_in_the_data(tmp_path):
    proj = tmp_path / "proj" / "data"
    proj.mkdir(parents=True)
    (proj / "osoby.py").write_text("P = {1: dict(n=__import__('os').getcwd())}\n", encoding="utf-8")
    r = run("from_rodokmen.py", str(tmp_path / "proj"), "1", str(tmp_path / "t.json"))
    assert r.returncode != 0 and "only plain data" in r.stderr


def test_gedcom_central_european_file_without_lang(tmp_path):
    """an old Czech export: Windows-1250, no --lang; the places tell the code page"""
    ged = tmp_path / "cz.ged"
    ged.write_bytes("0 HEAD\n1 CHAR ANSI\n0 @I1@ INDI\n1 NAME Jiří /Řezníček/\n1 BIRT\n2 PLAC Hořice, Bohemia\n1 FAMC @F1@\n"
                    "0 @I2@ INDI\n1 SEX F\n0 @F1@ FAM\n1 WIFE @I2@\n0 TRLR\n".encode("cp1250"))
    listing = run("from_gedcom.py", str(ged))
    assert "Jiří Řezníček" in listing.stdout
    out = tmp_path / "cz.json"
    r = run("from_gedcom.py", str(ged), "--generations", "3", "I1", str(out))      # options may stand between the arguments
    assert r.returncode == 0, r.stderr
    cfg = json.loads(out.read_text(encoding="utf-8"))
    assert cfg["people"]["1"]["surname"] == "Řezníček"
    assert cfg["people"]["3"]["given"] == "?"                        # a mother recorded without a name
    assert d.validate(d.normalize(cfg)) == []
