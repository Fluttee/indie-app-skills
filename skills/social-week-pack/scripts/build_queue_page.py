#!/usr/bin/env python3
"""Build the weekly posting page from a week.json queue.

Subcommands (run from the project root, paths in week.json are relative to it):

  pending <week.json> <assets.json>
      Print the media files that are not uploaded yet, or changed since
      their upload, one path per line. Upload them to the page's asset
      store, then record each URL.

  record <assets.json> <path> <url>
      Remember the asset URL of one uploaded file (keyed by path and
      SHA-256, so a changed file shows up as pending again).

  build <week.json> <assets.json> <out.html> [--title T] [--accent #hex]
        [--accent-dark #hex]
      Fill the page template with the week and the asset URLs. Fails when
      a media file has no current URL.
"""
import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "queue_page.html"
VIDEO_EXT = {".mp4", ".mov", ".webm"}
ID_RE = re.compile(r"^[A-Za-z0-9_.~:@+-]{1,200}$")
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{3,8}$")


def norm(p: str) -> str:
    """One spelling per file, so "./a.png" and "a.png" share an asset entry."""
    return Path(p).as_posix()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def media_paths(week: dict) -> list[str]:
    seen: list[str] = []
    for post in week.get("posts", []):
        for m in post.get("media", []):
            p = norm(m["path"])
            if p not in seen:
                seen.append(p)
    return seen


def pending(week: dict, assets: dict) -> list[str]:
    out = []
    for p in media_paths(week):
        path = Path(p)
        if not path.exists():
            sys.exit(f"missing media file: {p}")
        entry = assets.get(p)
        if not entry or entry.get("sha256") != sha256(path):
            out.append(p)
    return out


def cmd_pending(args):
    week = load_json(Path(args.week), {})
    for p in pending(week, load_json(Path(args.assets), {})):
        print(p)


def cmd_record(args):
    assets_path = Path(args.assets)
    assets = load_json(assets_path, {})
    path = Path(args.path)
    if not path.exists():
        sys.exit(f"missing file: {args.path}")
    assets[norm(args.path)] = {"sha256": sha256(path), "url": args.url}
    assets_path.write_text(json.dumps(assets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def validate(week: dict, args) -> None:
    errors = []
    if not DAY_RE.match(str(week.get("week", ""))):
        errors.append('"week" must be the Monday as yyyy-mm-dd')
    ids = set()
    for i, post in enumerate(week.get("posts", [])):
        pid = post.get("id", "")
        if not ID_RE.match(pid) or pid in (".", ".."):
            errors.append(f"post {i}: id {pid!r} must use letters, digits and _ . ~ : @ + -")
        elif pid in ids:
            errors.append(f"post {i}: duplicate id {pid!r}")
        ids.add(pid)
        if not DAY_RE.match(str(post.get("day", ""))):
            errors.append(f"post {pid or i}: day must be yyyy-mm-dd")
    for name in ("accent", "accent_dark"):
        if not HEX_RE.match(getattr(args, name)):
            errors.append(f"--{name.replace('_', '-')} must be a hex colour like #1F5FD6")
    if errors:
        sys.exit("\n".join(errors))


def cmd_build(args):
    week = load_json(Path(args.week), None)
    if week is None:
        sys.exit(f"missing {args.week}")
    validate(week, args)
    assets = load_json(Path(args.assets), {})
    left = pending(week, assets)
    if left:
        sys.exit("upload these first:\n" + "\n".join(left))
    for post in week.get("posts", []):
        for m in post.get("media", []):
            path = Path(m["path"])
            m["url"] = assets[norm(m["path"])]["url"]
            m.setdefault("name", path.name)
            m.setdefault("kind", "video" if path.suffix.lower() in VIDEO_EXT else "image")
            m.pop("path")
    # "<" as \u003c keeps "</script>" and "<!--" from ending the JSON block early.
    data = json.dumps(week, ensure_ascii=False).replace("<", "\\u003c")
    page = (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("__PAGE_TITLE__", html.escape(args.title))
        .replace("__ACCENT_DARK__", args.accent_dark)
        .replace("__ACCENT__", args.accent)
        .replace("__WEEK_JSON__", data)
    )
    Path(args.out).write_text(page, encoding="utf-8")
    print(f"{args.out}: {len(week.get('posts', []))} posts")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pending")
    p.add_argument("week")
    p.add_argument("assets")
    p.set_defaults(func=cmd_pending)
    r = sub.add_parser("record")
    r.add_argument("assets")
    r.add_argument("path")
    r.add_argument("url")
    r.set_defaults(func=cmd_record)
    b = sub.add_parser("build")
    b.add_argument("week")
    b.add_argument("assets")
    b.add_argument("out")
    b.add_argument("--title", default="Posting queue")
    b.add_argument("--accent", default="#1F5FD6")
    b.add_argument("--accent-dark", default="#8AB4FF")
    b.set_defaults(func=cmd_build)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
