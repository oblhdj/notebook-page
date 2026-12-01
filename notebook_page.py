#!/usr/bin/env python3
"""notebook_page.py: turn a short page file (.md) into a page of our notebook-style HTML guides.

The LLM (free or not) only writes the small .md file. This script does all the HTML,
so the model never has to read or rewrite the big guide. Standard library only.

  python notebook_page.py add   GUIDE.html page.md [--at N]   insert page(s); N = position (default: before the last page)
  python notebook_page.py new   OUT.html pages.md --from TEMPLATE.html --name "Guide name" [--key storage-key]
  python notebook_page.py check GUIDE.html                     list pages, test links and ids
  python notebook_page.py renumber GUIDE.html                  fix page numbers + prev/next buttons

Page format: see SKILL.md next to this script.
"""
import argparse, html, re, shutil, sys
from pathlib import Path

BOX_KINDS = {"goal", "tip", "warn", "blue", "yellow"}
SEP = re.compile(r"^={3,}\s*$")  # line '===' separates pages in one .md file
LIST_RE = re.compile(r"^\s*([-*]|\d+\.) ")


# ---------- inline text ----------
def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\0{len(codes) - 1}\0"

    s = re.sub(r"`([^`]+)`", keep, s)
    s = re.sub(r"\[([^\]]+)\]\((\S+?)\)",
               lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)


def cell(c: str, header: bool) -> str:
    c = c.strip()
    cls = ""
    for key in ("ok", "no"):
        if c.lower().startswith(key + ":"):
            cls, c = f' class="{key}"', c[len(key) + 1:].strip()
    tag = "th" if header else "td"
    return f"<{tag}{cls}>{inline(c)}</{tag}>"


# ---------- blocks ----------
def blocks(lines, slug, ids, counter):
    out, i, para = [], 0, []

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def new_id(prefix):
        n = 1
        while f"{slug}-{prefix}{n}" in ids:
            n += 1
        ids.add(f"{slug}-{prefix}{n}")
        return f"{slug}-{prefix}{n}"

    while i < len(lines):
        st = lines[i].strip()
        if not st:
            flush(); i += 1; continue
        if st.startswith("```"):  # code block
            flush(); j = i + 1; code = []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                code.append(lines[j].rstrip("\n")); j += 1
            out.append("<pre><code>" + html.escape("\n".join(code), quote=False) + "</code></pre>")
            i = j + 1; continue
        if st.startswith(":::") and st != ":::":  # box
            flush()
            head = st[3:].strip().split(None, 1)
            kind = head[0] if head and head[0] in BOX_KINDS else "blue"
            title = head[1] if (head and head[0] in BOX_KINDS and len(head) > 1) else \
                ("" if head and head[0] in BOX_KINDS else st[3:].strip())
            j = i + 1; inner = []
            while j < len(lines) and lines[j].strip() != ":::":
                inner.append(lines[j]); j += 1
            h4 = f"<h4>{inline(title)}</h4>" if title else ""
            out.append(f'<div class="box {kind}">{h4}\n' + "\n".join(blocks(inner, slug, ids, counter)) + "\n</div>")
            i = j + 1; continue
        if st.startswith("### "):
            flush(); out.append(f"<h3>{inline(st[4:])}</h3>"); i += 1; continue
        if st.startswith("$$"):
            flush(); out.append(f'<div class="eq">{inline(st[2:].strip())}</div>'); i += 1; continue
        if st.startswith(">>"):
            flush(); out.append(f'<div class="done">✔ {inline(st[2:].strip())}</div>'); i += 1; continue
        if st.startswith("!small "):
            flush(); out.append(f'<p class="small">{inline(st[7:])}</p>'); i += 1; continue
        if st.startswith("??"):  # question with an answer box (saved in the browser)
            flush()
            label, _, ph = st[2:].strip().partition("|")
            qid = new_id("q"); counter[0] += 1
            out.append(f'<div class="q"><label for="{qid}"><b>Q{counter[0]}</b>{inline(label.strip())}</label>'
                       f'<textarea id="{qid}" placeholder="{html.escape(ph.strip())}"></textarea></div>')
            i += 1; continue
        if re.match(r"^\[[ x]\] ", st):  # checklist (saved in the browser)
            flush(); items = []
            while i < len(lines) and re.match(r"^\[[ x]\] ", lines[i].strip()):
                tid = new_id("t")
                items.append(f'<li><label><input type="checkbox" id="{tid}"><span>{inline(lines[i].strip()[4:])}</span></label></li>')
                i += 1
            out.append('<ul class="todo">\n' + "\n".join(items) + "\n</ul>"); continue
        if LIST_RE.match(st):  # lists, one nested level with 2-space indent
            flush()
            ordered = bool(re.match(r"^\d+\. ", st)); items = []
            while i < len(lines) and LIST_RE.match(lines[i]):
                l2 = lines[i]; text = inline(LIST_RE.sub("", l2, count=1))
                if l2.startswith(("  ", "\t")) and items:
                    items[-1][1].append(text)
                else:
                    items.append([text, []])
                i += 1
            tag = "ol" if ordered else "ul"
            lis = "".join(f"<li>{t}" + (f"<ul>{''.join(f'<li>{s}</li>' for s in sub)}</ul>" if sub else "") + "</li>"
                          for t, sub in items)
            out.append(f"<{tag}>{lis}</{tag}>"); continue
        if st.startswith("|"):  # table, first row = header; ok:/no: colour a cell
            flush(); rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                r = lines[i].strip().strip("|")
                if not re.fullmatch(r"[\s:|-]+", r):
                    rows.append(r.split("|"))
                i += 1
            trs = ["<tr>" + "".join(cell(c, k == 0) for c in row) + "</tr>" for k, row in enumerate(rows)]
            out.append('<div class="tbl"><table>\n' + "\n".join(trs) + "\n</table></div>"); continue
        para.append(st); i += 1
    flush()
    return out


def parse_pages(text):
    pages, cur = [], []
    for ln in text.splitlines():
        if SEP.match(ln):
            pages.append(cur); cur = []
        else:
            cur.append(ln)
    pages.append(cur)
    return [p for p in pages if any(x.strip() for x in p)]


def page_html(lines, ids):
    title, tab, tags, body = "Untitled", None, [], []
    for ln in lines:
        s = ln.strip()
        if not body and s.startswith("# ") and title == "Untitled":
            title = s[2:].strip()
        elif not body and s.lower().startswith("tab:"):
            tab = s[4:].strip()
        elif not body and s.lower().startswith("tags:"):
            tags = [t.strip() for t in s[5:].split(",") if t.strip()]
        elif body or s:
            body.append(ln)
    slug = re.sub(r"[^a-z0-9]+", "-", (tab or title).lower()).strip("-")[:24] or "pg"
    tag_html = "".join(f'<span class="tag r">{inline(t[1:])}</span>' if t.startswith("!")
                       else f'<span class="tag">{inline(t)}</span>' for t in tags)
    parts = [f'<section class="page" id="pgX" data-title="{html.escape(tab or title)}">',
             '  <div class="pno">page X</div>', f"  <h2>{inline(title)}</h2>"]
    if tag_html:
        parts.append(f'  <div class="meta">{tag_html}</div>')
    parts += ["  " + b for b in blocks(body, slug, ids, [0])]
    parts += ['  <div class="nav"></div>', "</section>"]
    return "\n".join(parts)


# ---------- guide surgery ----------
SECTION = re.compile(r'<section class="page".*?</section>', re.S)


def renumber(doc):
    secs = SECTION.findall(doc)
    n, new = len(secs), []
    for k, s in enumerate(secs):
        s = re.sub(r'id="pg[^"]*"', f'id="pg{k}"', s, count=1)
        if k == 0:
            s = s.replace('<div class="pno">page X</div>', '<div class="pno">cover</div>', 1)
        else:
            s = re.sub(r'<div class="pno">[^<]*</div>', f'<div class="pno">page {k}</div>', s, count=1)
            s = re.sub(r'data-title="(?:\d+ · )?', f'data-title="{k} · ', s, count=1)
        prev = "<span></span>" if k == 0 else f'<button data-go="{k - 1}">← {"cover" if k == 1 else f"page {k - 1}"}</button>'
        nxt = (f'<button class="next" data-go="{k + 1}">{"Start page 1" if k == 0 else f"page {k + 1}"} →</button>'
               if k < n - 1 else '<button data-go="0">back to cover</button>')
        s = re.sub(r'<div class="nav">.*?</div>', f'<div class="nav">{prev}{nxt}</div>', s, count=1, flags=re.S)
        new.append(s)
    it = iter(new)
    return SECTION.sub(lambda m: next(it), doc)


def insert_pages(doc, new_secs, at):
    secs = list(SECTION.finditer(doc))
    if at is None:
        at = max(1, len(secs) - 1)  # before the last page (usually the checklist)
    at = max(0, min(at, len(secs)))
    chunk = "\n\n".join(new_secs)
    if at < len(secs):
        pos = secs[at].start(); chunk += "\n\n"
    else:
        pos = secs[-1].end(); chunk = "\n\n" + chunk
    return doc[:pos] + chunk + doc[pos:]


def check(doc):
    secs = SECTION.findall(doc)
    problems = []
    for k, s in enumerate(secs):
        t = re.search(r'data-title="([^"]*)"', s)
        print(f"  {k}: {html.unescape(t.group(1)) if t else '?'}")
    for g in re.findall(r'data-go="(\d+)"', doc):
        if int(g) >= len(secs):
            problems.append(f"button goes to missing page {g}")
    ids = re.findall(r'\sid="([^"]+)"', doc)
    dup = sorted({x for x in ids if ids.count(x) > 1})
    if dup:
        problems.append(f"duplicate ids: {dup}")
    print(f"pages: {len(secs)} | problems: {len(problems)}")
    for p in problems:
        print("  !", p)
    return not problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("guide"); a.add_argument("md"); a.add_argument("--at", type=int)
    n = sub.add_parser("new"); n.add_argument("out"); n.add_argument("md")
    n.add_argument("--from", dest="tpl", required=True); n.add_argument("--name", required=True); n.add_argument("--key")
    c = sub.add_parser("check"); c.add_argument("guide")
    r = sub.add_parser("renumber"); r.add_argument("guide")
    args = ap.parse_args()

    if args.cmd == "check":
        sys.exit(0 if check(Path(args.guide).read_text(encoding="utf-8")) else 1)

    if args.cmd == "renumber":
        p = Path(args.guide); doc = renumber(p.read_text(encoding="utf-8"))
        p.write_text(doc, encoding="utf-8"); check(doc); return

    pages = parse_pages(Path(args.md).read_text(encoding="utf-8"))
    if not pages:
        sys.exit("no page found in " + args.md)

    if args.cmd == "add":
        p = Path(args.guide); doc = p.read_text(encoding="utf-8")
        ids = set(re.findall(r'\sid="([^"]+)"', doc))
        secs = [page_html(pg, ids) for pg in pages]
        shutil.copy(p, str(p) + ".bak")  # one-step undo
        doc = renumber(insert_pages(doc, secs, args.at))
        p.write_text(doc, encoding="utf-8")
        print(f"added {len(secs)} page(s) to {p.name} (undo: {p.name}.bak)")
        check(doc); return

    # new guide from a template guide: keep its head, CSS, top bar and script
    tpl = Path(args.tpl).read_text(encoding="utf-8")
    head, _, rest = tpl.partition('<div class="book">')
    tail = rest[rest.rfind("</section>") + len("</section>"):]
    name = html.escape(args.name)
    head = re.sub(r"<title>.*?</title>", f"<title>{name}</title>", head, flags=re.S)
    head = re.sub(r'(<div class="top">\s*<b>).*?(</b>)', lambda m: m.group(1) + name + m.group(2), head, flags=re.S)
    key = args.key or re.sub(r"[^a-z0-9]+", "-", args.name.lower()).strip("-")
    tail = re.sub(r"localStorage\.(get|set)Item\('[^']+'", lambda m: f"localStorage.{m.group(1)}Item('{key}'", tail)
    ids = set()
    secs = [page_html(pg, ids) for pg in pages]
    doc = renumber(head + '<div class="book">\n\n' + "\n\n".join(secs) + "\n" + tail)
    Path(args.out).write_text(doc, encoding="utf-8")
    print(f"wrote {args.out} ({len(secs)} pages, storage key '{key}')")
    check(doc)


if __name__ == "__main__":
    main()
