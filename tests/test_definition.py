"""The checks of a tree definition: every mistake gets a message, nothing crashes."""
import copy, json, os

import pytest

from conftest import EXAMPLES
import definition as d

with open(os.path.join(EXAMPLES, "example.json"), encoding="utf-8") as f:
    EXAMPLE = json.load(f)


def problems(change):
    cfg = copy.deepcopy(EXAMPLE)
    change(cfg)
    return d.validate(d.normalize(cfg))


def test_example_is_valid():
    assert problems(lambda c: None) == []


def test_bundled_themes_are_valid(tmp_path):
    for name in d.theme_names():
        assert d.theme_problems(d.load_theme(name, str(tmp_path))) == [], name


def test_numbers_and_whitespace_are_converted_to_text():
    cfg = copy.deepcopy(EXAMPLE)
    cfg["people"]["4"]["years"] = 1930
    cfg["people"]["4"]["given"] = " Jan\n Josef "
    d.normalize(cfg)
    assert cfg["people"]["4"]["years"] == "1930" and cfg["people"]["4"]["given"] == "Jan Josef"
    assert d.validate(cfg) == []


def _set(path, value):
    def change(cfg):
        *keys, last = path
        o = cfg
        for k in keys: o = o.setdefault(k, {})
        o[last] = value
    return change


def _drop(*path):
    def change(cfg):
        *keys, last = path
        o = cfg
        for k in keys: o = o[k]
        del o[last]
    return change


@pytest.mark.parametrize("change, expected", [
    (_drop("people"), '"people" is missing'),
    (_drop("title"), "title is missing"),
    (_drop("people", "3"), "person 3 (the mother"),
    (_set(("people", "0"), {"given": "x"}), '"0" is not an ancestor number'),
    (_set(("people", "04"), {"given": "x"}), '"04" is not an ancestor number'),
    (_set(("people", "4", "given"), None), "given must be text"),
    (_set(("people", "4"), {"surname": ""}), "needs a given name or a surname"),
    (_set(("people", "99"), {"given": "x"}), "their child 49 is missing"),
    (_set(("sides",), [["a", "b"]] * 3 + [["only one"]]), "sides: expected four"),
    (_set(("colors", "ink"), '#000"/><script>alert(1)</script>'), "colors.ink"),
    (_set(("colors", "glint"), "red"), "must be #rrggbb"),
    (_set(("width_mm",), 0), "width_mm"),
    (_set(("duplicates",), {"4": 1}), "duplicates 4 -> 1"),
    (_set(("places",), {"X": {"lat": 50}}), "needs both lat and lon"),
    (_set(("places",), {"X": {"lat": 50, "lon": 15, "re": "("}}), "not a valid regular expression"),
    (_set(("siblings",), [{"given": "A"}]), "siblings: either two"),
    (_set(("labels",), {"twice": 2}), "labels.twice"),
])
def test_mistakes_are_reported(change, expected):
    found = problems(change)
    assert any(expected in p for p in found), found


def test_not_an_object():
    assert d.validate([]) != []


def test_unknown_theme_and_language_stop_with_a_message(tmp_path):
    with pytest.raises(SystemExit, match="Unknown theme"): d.load_theme("no-such-theme", str(tmp_path))
    with pytest.raises(SystemExit, match="Unknown language"): d.load_labels("xx")


def test_every_language_has_every_label():
    with open(os.path.join(d.SKILL, "languages.json"), encoding="utf-8") as f:
        langs = json.load(f)
    for lang, labels in langs.items():
        assert set(labels) <= set(langs["en"]) | {"grandfather_m", "grandmother_m"}, lang      # maternal words, e.g. Swedish morfar
        assert "{n}" in langs[lang].get("generation", "{n}"), lang
