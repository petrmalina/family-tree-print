from textfmt import md, typo


def test_escapes_html():
    assert typo("<b>Tom & Jerry</b>", "en") == "&lt;b&gt;Tom &amp; Jerry&lt;/b&gt;"


def test_links_become_text():
    assert typo("see [the archive](https://example.org)", "en") == "see the archive"


def test_one_letter_words_stay_with_the_next_word_in_czech():
    assert typo("žil v Praze", "cs") == "žil v\u00a0Praze"
    assert typo("lived v Praze", "en") == "lived v Praze"


def test_markdown_subset():
    out = md("---\ntitle: x\n---\n# Title\n\nFirst line\nwrapped.\n\n## Chapter\n- one\n- two\n<!-- hidden -->", "en")
    assert out == "<p>First line wrapped.</p>\n<h2>Chapter</h2>\n<ul>\n<li>one</li>\n<li>two</li>\n</ul>"
