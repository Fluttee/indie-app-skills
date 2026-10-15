#!/usr/bin/env python3
"""Check that FAQPage JSON-LD matches the visible FAQ on a static HTML page.

Usage: check_faq_jsonld.py index.html [--item faq-item]

The visible FAQ is read from elements whose class or tag name equals --item
(default "faq-item"; use "details" for <details><summary> FAQs). Each item holds
a question (h2 to h4, or summary) followed by the answer text.

Comparison: visible text is taken as rendered text (tags dropped, <br> counts as
a space, whitespace collapsed). JSON-LD text only has whitespace collapsed, so
HTML tags or entities such as &amp; inside JSON-LD are reported as mismatches.
Exits 1 on any parse error or mismatch.
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
QUESTION_TAGS = {"h2", "h3", "h4", "summary"}


def collapse(text):
    return re.sub(r"\s+", " ", text).strip()


class PageParser(HTMLParser):
    """Collects JSON-LD script bodies and visible FAQ items in one pass."""

    def __init__(self, item):
        super().__init__(convert_charrefs=True)
        self.item = item
        self.stack = []
        self.item_level = None
        self.in_question = False
        self.question, self.answer = [], []
        self.items = []
        self.in_ld = False
        self.ld_blocks = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "br" and self.item_level is not None:
            (self.question if self.in_question else self.answer).append(" ")
        if tag in VOID_TAGS:
            return
        self.stack.append(tag)
        if tag == "script" and (attrs.get("type") or "").strip().lower() == "application/ld+json":
            self.in_ld = True
            self.ld_blocks.append("")
            return
        classes = (attrs.get("class") or "").split()
        if self.item_level is None and (tag == self.item or self.item in classes):
            self.item_level = len(self.stack)
            self.question, self.answer = [], []
        elif self.item_level is not None and tag in QUESTION_TAGS and not self.question:
            self.in_question = True

    def handle_startendtag(self, tag, attrs):
        # <br/> and other self-closing tags must not touch the stack.
        if tag == "br" and self.item_level is not None:
            (self.question if self.in_question else self.answer).append(" ")

    def handle_endtag(self, tag):
        if tag in VOID_TAGS or tag not in self.stack:
            return
        if tag == "script":
            self.in_ld = False
        if tag in QUESTION_TAGS:
            self.in_question = False
        while self.stack:
            level = len(self.stack)
            popped = self.stack.pop()
            if self.item_level is not None and level == self.item_level:
                self.items.append((collapse("".join(self.question)), collapse("".join(self.answer))))
                self.item_level = None
                self.in_question = False
            if popped == tag:
                break

    def handle_data(self, data):
        if self.in_ld:
            self.ld_blocks[-1] += data
        elif self.item_level is not None:
            (self.question if self.in_question else self.answer).append(data)


def types_of(node):
    value = node.get("@type", [])
    return value if isinstance(value, list) else [value]


def find_faq(blocks):
    for i, block in enumerate(blocks, 1):
        try:
            data = json.loads(block)
        except json.JSONDecodeError as err:
            raise SystemExit(f"JSON-LD block #{i} is not valid JSON: {err}")
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes if isinstance(nodes, list) else [nodes]:
            if isinstance(node, dict) and "FAQPage" in types_of(node):
                entities = node.get("mainEntity", [])
                entities = entities if isinstance(entities, list) else [entities]
                faq = []
                for q in entities:
                    answer = q.get("acceptedAnswer", {})
                    answer = answer[0] if isinstance(answer, list) and answer else answer
                    faq.append((collapse(q.get("name", "")), collapse(answer.get("text", ""))))
                return faq
    return None


def main():
    parser = argparse.ArgumentParser(description="Check FAQPage JSON-LD against the visible FAQ.")
    parser.add_argument("html")
    parser.add_argument("--item", default="faq-item", help="class or tag name of one FAQ item")
    args = parser.parse_args()

    page = PageParser(args.item)
    with open(args.html, encoding="utf-8") as fh:
        page.feed(fh.read())

    faq = find_faq(page.ld_blocks)
    if faq is None:
        print(f"No FAQPage found in {len(page.ld_blocks)} JSON-LD block(s). FAILED")
        return 1

    visible = page.items
    print(f"JSON-LD parsed. FAQPage entries: {len(faq)}, visible items: {len(visible)}")
    ok = bool(faq)
    if len(faq) != len(visible):
        ok = False
        print(f"COUNT MISMATCH: {len(faq)} in JSON-LD, {len(visible)} visible (check --item)")
    for i, (ld, vis) in enumerate(zip(faq, visible), 1):
        if ld != vis:
            ok = False
            print(f"MISMATCH #{i}\n  json-ld: {ld}\n  visible: {vis}")
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
