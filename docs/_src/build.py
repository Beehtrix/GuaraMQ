#!/usr/bin/env python3
"""Builds the GuaraMQ documentation site (GitHub Pages, served from /docs).

Sources: docs/_src/pages/*.md (one file per page) and the navigation below.
Output:  docs/*.html, docs/search.json and docs/assets/pygments.css.

    python3 docs/_src/build.py

Needs only `markdown` and `pygments` (pip install markdown pygments).
"""

import html
import json
import re
import shutil
from pathlib import Path

import markdown
from pygments.formatters import HtmlFormatter

SRC = Path(__file__).resolve().parent
OUT = SRC.parent
REPO = "https://github.com/VictorCarlquist/GuaraMQ"

# (section, [(slug, title), ...]) — the order is the reading order.
NAV = [
    ("Getting started", [
        ("index", "Overview"),
        ("install", "Installation"),
        ("tutorial", "Tutorial: your first app"),
    ]),
    ("Concepts", [
        ("architecture", "Architecture (interactive)"),
        ("exchanges", "Exchanges are logs"),
        ("queues", "Queues and aggregates"),
        ("delivery", "Delivery and acknowledgements"),
        ("dead-letters", "Dead letters and redrive"),
        ("idempotency", "Idempotent publishing"),
    ]),
    ("Features", [
        ("routing", "Exchange types and routing"),
        ("partitions", "Partitions"),
        ("retention", "Retention"),
        ("streams", "Streams and consumer groups"),
        ("transactions", "Transactions"),
    ]),
    ("Clients and protocols", [
        ("amqp091", "AMQP 0-9-1 (Pika)"),
        ("amqp10", "AMQP 1.0"),
        ("consumer-middleware", "Python consumer middleware"),
    ]),
    ("Operations", [
        ("configuration", "Configuration"),
        ("storage", "Storage backends"),
        ("data", "Data directory and volumes"),
        ("security", "Users, permissions and TLS"),
        ("console", "Web console"),
        ("monitoring", "Monitoring and autoscaling"),
        ("backup", "Backup and restore"),
        ("integrity", "Log integrity"),
        ("kubernetes", "Kubernetes"),
        ("releases", "Releases and upgrades"),
    ]),
    ("Clustering", [
        ("clustering", "Clustering overview"),
        ("raft", "Raft"),
        ("multi-raft", "Multi-Raft"),
        ("membership", "Membership and resync"),
    ]),
    ("Reference", [
        ("arguments", "Arguments and headers"),
        ("admin-api", "Admin HTTP API"),
    ]),
]


def render(md_text):
    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc", "attr_list", "admonition", "codehilite", "sane_lists"],
        extension_configs={
            "toc": {"permalink": "#", "permalink_class": "anchor", "toc_depth": "2-3"},
            "codehilite": {"guess_lang": False, "css_class": "hl"},
        },
    )
    body = md.convert(md_text)
    return body, md.toc_tokens


def mermaid_blocks(md_text):
    """```mermaid fences become <pre class="mermaid"> (rendered in the browser)."""
    return re.sub(
        r"```mermaid\n(.*?)```",
        lambda m: '<pre class="mermaid">' + html.escape(m.group(1)) + "</pre>",
        md_text,
        flags=re.S,
    )


def toc_html(tokens):
    """h2/h3 of the page (toc_depth already leaves the h1 title out)."""
    items = []

    def walk(ts):
        for t in ts:
            if t["level"] == 2:
                items.append(f'<li><a href="#{t["id"]}">{t["name"]}</a></li>')
            elif t["level"] == 3:
                items.append(f'<li class="sub"><a href="#{t["id"]}">{t["name"]}</a></li>')
            walk(t.get("children", []))

    walk(tokens)
    if not items:
        return ""
    return '<div class="toc-title">On this page</div><ul>' + "".join(items) + "</ul>"


def nav_html(current):
    out = []
    for section, pages in NAV:
        open_ = any(slug == current for slug, _ in pages)
        on = ' class="on" aria-current="page"'
        links = "".join(
            f'<li><a href="{slug}.html"{on if slug == current else ""}>{html.escape(title)}</a></li>'
            for slug, title in pages
        )
        out.append(
            f'<details{" open" if open_ else ""}><summary>{html.escape(section)}</summary><ul>{links}</ul></details>'
        )
    return "".join(out)


def plain_text(body_html):
    text = re.sub(r'<a class="anchor"[^>]*>.*?</a>', " ", body_html, flags=re.S)
    text = re.sub(r"<pre.*?</pre>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def main():
    template = (SRC / "template.html").read_text()
    flat = [(slug, title, section) for section, pages in NAV for slug, title in pages]
    index = []
    for i, (slug, title, section) in enumerate(flat):
        src = SRC / "pages" / f"{slug}.md"
        md_text = src.read_text()
        has_mermaid = "```mermaid" in md_text
        body, tokens = render(mermaid_blocks(md_text))
        prev_ = flat[i - 1] if i > 0 else None
        next_ = flat[i + 1] if i + 1 < len(flat) else None
        pager = '<nav class="pager">'
        pager += (
            f'<a class="prev" href="{prev_[0]}.html"><span>Previous</span>{html.escape(prev_[1])}</a>' if prev_ else "<span></span>"
        )
        pager += (
            f'<a class="next" href="{next_[0]}.html"><span>Next</span>{html.escape(next_[1])}</a>' if next_ else "<span></span>"
        )
        pager += "</nav>"
        page = (
            template.replace("{{title}}", html.escape(title if slug != "index" else "GuaraMQ Documentation"))
            .replace("{{section}}", html.escape(section))
            .replace("{{nav}}", nav_html(slug))
            .replace("{{toc}}", toc_html(tokens))
            .replace("{{content}}", body)
            .replace("{{pager}}", pager)
            .replace("{{edit}}", f"{REPO}/edit/main/docs/_src/pages/{slug}.md")
            .replace("{{repo}}", REPO)
            .replace(
                "{{mermaid}}",
                '<script type="module" src="assets/mermaid-init.js"></script>' if has_mermaid else "",
            )
        )
        (OUT / f"{slug}.html").write_text(page)
        index.append({"url": f"{slug}.html", "title": title, "section": section, "text": plain_text(body)[:4000]})

    (OUT / "search.json").write_text(json.dumps(index, ensure_ascii=False))
    light = HtmlFormatter(style="friendly").get_style_defs(".hl")
    dark = HtmlFormatter(style="monokai").get_style_defs(":root[data-theme=dark] .hl")
    (OUT / "assets" / "pygments.css").write_text(light + "\n" + dark + "\n")
    (OUT / ".nojekyll").write_text("")
    shutil.copy(SRC / "404.html", OUT / "404.html")
    print(f"built {len(flat)} pages into {OUT}")


if __name__ == "__main__":
    main()
