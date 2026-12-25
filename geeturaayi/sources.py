"""Find each official quote in the saved government documents, so every page and line number can be checked.

  python -m geeturaayi.sources            # rebuild data/citations.json (needs pdftotext, from poppler)

data/quotes.json holds the exact words. This script finds them in data/sources/pdf and fails if any quote is not there.
Spaces, line breaks and quote-mark styles are ignored when matching, nothing else is.
Page is the page of the PDF file, as a PDF reader counts it. Line counts the lines of text on that page from the top.
Web pages have no pages, so they get a paragraph number (12 words or more counts as one), or a section name.
"""
import html
import json
import pathlib
import re
import subprocess
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "data/sources/pdf"
SAME = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def lines_of(file):
    """Yield (page or section, line or paragraph, text) for a saved document."""
    path = DOCS / file
    if path.suffix == ".pdf":
        out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
        for page, text in enumerate(out.split("\f"), 1):
            for n, line in enumerate((x for x in text.splitlines() if x.strip()), 1):
                yield page, n, line
        return
    text = path.read_text(errors="ignore")
    if path.suffix == ".html":
        text = re.sub(r"(?s)<(script|style|head)\b.*?</\1>", "", text)
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"(?i)</?(p|div|br|li|tr|td|h\d|ul|ol|table)\b[^>]*>", "\n", text)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    section, n = None, 0
    for line in text.splitlines():
        if m := re.fullmatch(r"\[(.+)\]", line.strip()):
            section = m[1]
        elif re.search(r"\w", line):
            n += len(line.split()) >= 12  # menus, dates and headings are not counted as paragraphs
            yield section, n, line


def squeeze(text):
    return re.sub(r"\s+", "", text.translate(SAME)).replace("\u200b", "").replace("\xa0", "")


def locate(file, quote, cache={}):
    """Return where the quote starts and ends, or raise if the document does not contain it."""
    if file not in cache:
        chars, where = [], []
        for page, n, line in lines_of(file):
            s = squeeze(line)
            chars.append(s)
            where += [(page, n)] * len(s)
        cache[file] = "".join(chars), where
    text, where = cache[file]
    q = squeeze(quote)
    i = text.find(q)
    if i < 0:
        raise ValueError(f"not in {file}: {quote[:90]}")
    (page, a), (page2, b) = where[i], where[i + len(q) - 1]
    return {"page": page, "line": a, "end_page": page2, "end_line": b}


def label(doc, c):
    """'Operational guidelines, page 3, lines 4 to 6'"""
    if doc.get("no_lines"):  # side boxes on the page make a line count unreliable
        return f"{doc['title']}, page {c['page']}"
    if doc["file"].endswith(".pdf"):
        if c["page"] != c["end_page"]:
            return f"{doc['title']}, page {c['page']} line {c['line']} to page {c['end_page']} line {c['end_line']}"
        span = f"line {c['line']}" if c["line"] == c["end_line"] else f"lines {c['line']} to {c['end_line']}"
        return f"{doc['title']}, page {c['page']}, {span}"
    return f"{doc['title']}, web page, " + (f"section \"{c['page']}\"" if c["page"] else f"paragraph {c['line']}")


def link(doc, c, quote):
    """Open a PDF at the page, or a web page with the quote highlighted (Chrome, Edge and Safari support this)."""
    if doc["file"].endswith(".pdf"):
        return f"{doc['url']}#page={c['page']}"
    words = quote.split()
    ends = [" ".join(words[:5]), " ".join(words[-5:])] if len(words) > 12 else [quote]
    return f"{doc['url']}#:~:text=" + ",".join(urllib.parse.quote(e, safe="").replace("-", "%2D") for e in ends)


def build():
    q = json.loads((ROOT / "data/quotes.json").read_text())
    found = {}
    for group in ("passages", "seeds"):
        for name, items in q[group].items():
            for it in items:
                doc = q["docs"][it["doc"]]
                # "scan" is the same text as the PDF's faulty text layer has it. The quote was read from the page image.
                at = locate(doc["file"], it.get("scan", it["quote"]))
                found.setdefault(group, {}).setdefault(name, []).append(
                    {"quote": it["quote"], "where": label(doc, at), "url": link(doc, at, it["quote"])})
    return found


if __name__ == "__main__":
    found = build()
    (ROOT / "data/citations.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n")
    print(f"found every quote: {sum(map(len, found['seeds'].values()))} for {len(found['seeds'])} questions")
