"""Read-only educational contract for the static CDSL record exhibit."""

from html.parser import HTMLParser
from pathlib import Path
import re
import unittest


PAGE = Path(__file__).with_name("cdsl-record-anatomy.html")
VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())


class Element:
    def __init__(self, tag="", attrs=()):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    def text(self):
        return "".join(c.text() if isinstance(c, Element) else c for c in self.children)

    def walk(self):
        for c in self.children:
            if isinstance(c, Element):
                yield c
                yield from c.walk()

    def has_class(self, value):
        return value in self.attrs.get("class", "").split()


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Element()
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def check_exhibit(html):
    page = PageParser()
    page.feed(html)
    page.close()
    exhibit, = (n for n in page.root.walk() if n.has_class("ex1"))
    raw, = (n for n in exhibit.walk() if n.tag == "pre" and n.has_class("raw"))
    fields = {}
    for key, label in (("L", "record number"), ("pc", "print locus"), ("k1", "key1")):
        tag, = (n for n in raw.walk() if n.has_class("tag-" + key))
        assert tag.text() == f"<{key}>", key
        after = re.search(rf"<{key}>([^<]+)", raw.text())
        assert after is not None and after[1].strip(), f"missing raw {key} value"
        fields[key] = after[1].strip()
        target = f".ex1 .tag-{key}"
        callout, = (n for n in page.root.walk()
                    if n.has_class("callout") and n.attrs.get("data-target") == target)
        assert label in callout.text(), f"missing explanation of {key}"

    rendered, = (n for n in exhibit.walk() if n.has_class("rendered"))
    entry, = (n for n in rendered.walk() if n.has_class("entry"))
    printed_headword, = (n for n in entry.walk() if n.has_class("hw"))
    assert printed_headword.text().strip(), "missing rendered headword"
    assert any(n.has_class("gloss") and n.text().strip() for n in entry.walk()), (
        "missing rendered definition"
    )
    assert re.fullmatch(r"[0-9]+", fields["L"]), "invalid record ID"
    locus = re.fullmatch(r"[0-9]+-([0-9]+)", fields["pc"])
    assert locus is not None, "missing PWG volume–column locus"
    assert re.fullmatch(r"[A-Za-z]+", fields["k1"]), "invalid lookup headword"
    for label, value in (("record ID", fields["L"]), ("print column", locus[1])):
        assert not re.search(rf"(?<![0-9]){re.escape(value)}(?![0-9])", entry.text()), (
            f"{label} leaked into rendered entry"
        )


def invented_exhibit(definition):
    return f"""
    <div class="exh ex1">
      <pre class="raw"><span class="tag tag-L">&lt;L&gt;</span>88891<span
       class="tag tag-pc">&lt;pc&gt;</span>9-7712<span class="tag tag-k1">&lt;k1&gt;</span>kalpita&lt;k2&gt;kalpita
      </pre>
      <div class="rendered"><p class="entry" data-l="88891">
        <span class="hw">कल्पित</span> <span class="gloss">{definition}</span>
      </p></div>
    </div>
    <div class="callout" data-target=".ex1 .tag-L">&lt;L&gt; record number</div>
    <div class="callout" data-target=".ex1 .tag-pc">&lt;pc&gt; print locus</div>
    <div class="callout" data-target=".ex1 .tag-k1">&lt;k1&gt; = key1</div>
    """


class CdslRecordAnatomyTest(unittest.TestCase):
    def test_committed_pwg_exhibit_separates_metadata_from_definition(self):
        check_exhibit(PAGE.read_text(encoding="utf-8"))

    def test_invented_exhibit_accepts_metadata_only_in_raw_markup(self):
        check_exhibit(invented_exhibit("A wholly invented gloss."))

    def test_invented_exhibit_rejects_empty_definition(self):
        with self.assertRaisesRegex(AssertionError, "missing rendered definition"):
            check_exhibit(invented_exhibit("   "))

    def test_invented_exhibit_rejects_visible_id_or_column(self):
        for value, label in (("88891", "record ID"), ("7712", "print column")):
            with self.subTest(label=label):
                with self.assertRaisesRegex(AssertionError, label + " leaked"):
                    check_exhibit(invented_exhibit(f"A wholly invented gloss: {value}."))


if __name__ == "__main__":
    unittest.main()
