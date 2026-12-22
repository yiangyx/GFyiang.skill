"""Inspect local, UTF-8 HTML snapshots. No fetching, JavaScript or site changes."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


def absolute(s):
    try:
        url = urlsplit(s)
        return url.scheme in ("http", "https") and bool(url.hostname) and not url.fragment
    except ValueError:
        return False


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.info = defaultdict(list)
        self.capture = None
        self.buf = []
        self.head = False
        self.template = 0
        self.images = 0
        self.decorative = 0
        self.schema = 0
        self.links = Counter()
        self.flags = []

    def flag(self, code, note="", line=None):
        self.flags.append(dict(check=code, detail=note, line=line))

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template += 1
        if self.template:
            return
        if tag == "head":
            self.head = True
        if tag == "body":
            self.head = False
        a = {k: (v or "").strip() for k, v in attrs}
        rel = set(a.get("rel", "").lower().split())
        line = self.getpos()[0]
        if tag == "title" and self.head:
            self.capture, self.buf = "title", []
        elif tag == "meta" and self.head:
            field = (a.get("name") or a.get("property", "")).lower()
            if field in {"description", "robots", "googlebot", "viewport",
                         "og:title", "og:url", "og:image", "og:description"}:
                self.info[field].append(a.get("content", ""))
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.info["outline"].append(tag)
            self.capture, self.buf = tag, []
        elif tag == "img":
            self.images += 1
            if "alt" not in a:
                self.flag("missing_alt", line=line)
            elif not a["alt"]:
                self.decorative += 1
        elif tag == "a" and a.get("href"):
            self.links["total"] += 1
            for label in rel.intersection({"nofollow", "sponsored", "ugc"}):
                self.links[label] += 1
        elif tag == "link":
            if "canonical" in rel:
                if self.head:
                    self.info["canonical"].append(a.get("href", ""))
                else:
                    self.flag("canonical_outside_head", line=line)
            if "alternate" in rel and "hreflang" in a and self.head:
                self.info["alternates"].append([a["hreflang"], a.get("href", "")])
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.capture, self.buf = "script", []

    def handle_data(self, data):
        if self.capture and not self.template:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag == "template" and self.template:
            self.template -= 1
            return
        if self.template:
            return
        if tag == "head":
            self.head = False
        if tag == self.capture:
            raw = "".join(self.buf)
            if tag == "script":
                self.schema += 1
                try:
                    json.loads(raw)
                except ValueError:
                    self.flag("invalid_jsonld_syntax", line=self.getpos()[0])
            else:
                self.info[tag].append(" ".join(raw.split()))
            self.capture = None

    def report(self, path):
        for name in ("title", "description", "h1", "canonical", "viewport"):
            values = self.info[name]
            if len(values) != 1 or not all(values):
                self.flag("review_" + name, f"{len(values)} elements, {sum(map(bool,values))} with text/value")
        for url in self.info["canonical"]:
            if not absolute(url):
                self.flag("review_canonical_url", url)
        for kind in ("robots", "googlebot"):
            for rule in self.info[kind]:
                if {"noindex", "none"}.intersection(rule.lower().replace(",", " ").split()):
                    self.flag("review_indexing", kind + " " + rule)
        og = {name: self.info.get("og:" + name, []) for name in ("title", "description", "url", "image")}
        if any(og.values()) and not all(any(v) for v in og.values()):
            self.flag("partial_open_graph")
        return dict(file=path, head_and_headings=dict(self.info), links=dict(self.links),
                    images=self.images, empty_alt=self.decorative, jsonld_blocks=self.schema,
                    checks=self.flags)


def audit(root):
    files = [root] if root.is_file() else sorted(
        p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in (".html", ".htm")
        and not p.is_symlink() and root.resolve() in p.resolve().parents)
    if not files or any(f.suffix.lower() not in (".html", ".htm") for f in files):
        raise ValueError("Provide an HTML file or a folder containing HTML snapshots")
    pages = []
    groups = defaultdict(list)
    for file in files:
        parser = Page()
        parser.feed(file.read_text(encoding="utf-8-sig"))
        parser.close()
        path = file.name if root.is_file() else file.relative_to(root).as_posix()
        pages.append(parser.report(path))
        for key in ("title", "description", "canonical"):
            values = parser.info[key]
            if len(values) == 1 and values[0]:
                value = values[0] if key == "canonical" else values[0].casefold()
                groups[key, value].append(path)
    shared = [dict(field=key, value=value, files=paths)
              for (key, value), paths in groups.items() if len(paths) > 1]
    return dict(file_count=len(pages), shared_values=shared, pages=pages)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    args = cli.parse_args()
    try:
        result = audit(args.path)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
