"""Text for the booklet: typography and a small subset of Markdown. Pure functions, no files."""
import html, re


def typo(t, lang):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)                          # links become plain text
    if lang in ("cs", "sk", "pl"):
        t = re.sub(r"(?<=[\s(„])([ksvzouaiwKSVZOUAIW]) ", "\\1\u00a0", t)   # one-letter words do not end a line
    t = re.sub(r"(\d\.) (?=\d)", "\\1\u00a0", t)
    return re.sub(r"(?<=[*†×]) ", "\u00a0", t)


def md(text, lang, h=2):
    """a small subset of Markdown: ## headings, paragraphs, - lists"""
    text = re.sub(r"\A\s*---\n.*?\n---\n", "", text, flags=re.S)             # front matter
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S); text = re.sub(r"(?m)^# .*\n", "", text)
    o, lst, par = [], False, []
    def end():
        nonlocal lst
        if par: o.append(f"<p>{typo(' '.join(par), lang)}</p>"); par.clear()      # hard-wrapped lines make one paragraph
        if lst: o.append("</ul>"); lst = False
    for line in text.split("\n"):
        line = line.strip()
        if not line: end(); continue
        m = re.match(r"(#+) (.*)", line)
        if m: end(); k = min(4, h + len(m.group(1)) - 2); o.append(f"<h{k}>{typo(m.group(2), lang)}</h{k}>")
        elif line.startswith("- "):
            if not lst: end(); o.append("<ul>"); lst = True
            o.append(f"<li>{typo(line[2:], lang)}</li>")
        elif lst: end(); par.append(line)
        else: par.append(line)
    end()
    return "\n".join(o)
