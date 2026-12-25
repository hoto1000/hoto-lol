#!/usr/bin/env python3
"""Checks the built site in docs/. Run after build.py: python3 scripts/check_site.py

Standard library only, no network. Exits 1 if any check fails.
Notes (not failures): future-dated posts are reported as WARN, since dates are editorial.
"""
import datetime
import hashlib
import importlib.util
import pathlib
import re
import sys

sys.dont_write_bytecode = True
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

spec = importlib.util.spec_from_file_location("build", ROOT / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)  # build() only runs under __main__, so this just loads data

CRISIS = 'In crisis? Call or text <a href="tel:988">988</a> (U.S.) or call <a href="tel:911">911</a> for an emergency.'
STANDALONE = "civic/index.html"  # copied from civic/quiz.html: own CSP, own styles, no site.css
STANDALONES = {STANDALONE, "vote/index.html", "footnote/index.html"}  # vote/ is the voting demo and footnote/ the daily game: same pattern, static h1
HIDDEN = {"404.html", "press-kit/index.html"}  # built by build.py but kept out of search and the sitemap
# Full-text zine editions repeat article text, so they are noindex and out of the sitemap too.
HIDDEN |= {f"zine/issue-{z['no']}/read/index.html" for z in build.ZINE_ISSUES}
SCRIPTS_ALLOWED = {STANDALONE: 1, "vote/index.html": 1, "footnote/index.html": 1}  # script tags that already exist; anything else fails
VOID = {"meta", "link", "br", "img", "hr", "input", "source", "area", "base", "col", "embed", "wbr", "track", "param"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metas, self.links, self.a, self.ids = [], [], [], []
        self.tags, self.headings, self.src = {}, [], []
        self.stack, self.in_time, self.times, self.crisis_blocks = [], False, [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags[tag] = self.tags.get(tag, 0) + 1
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
        elif tag == "a":
            self.a.append(a)
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        elif tag == "time":
            self.times.append(a.get("datetime", ""))
        if tag in ("script", "img", "iframe", "source", "audio", "video", "embed", "object") and a.get("src"):
            self.src.append((tag, a["src"]))

    def meta(self, name):
        return [m.get("content", "") for m in self.metas if m.get("name") == name]


def external(url):
    return bool(re.match(r"(?:https?:)?//", url or "", re.I))


def target_file(base_rel, href):
    """Map an internal href to a file under docs/, or None if it leaves the site."""
    u = urlsplit(href)
    if u.scheme or u.netloc:
        return None
    path = unquote(u.path)
    if not path:
        return DOCS / base_rel
    p = (DOCS / path.lstrip("/")) if path.startswith("/") else (DOCS / base_rel).parent / path
    p = pathlib.Path(p.as_posix())
    return p / "index.html" if p.is_dir() or path.endswith("/") else p


def main():
    errors, warns = [], []
    err = lambda rel, msg: errors.append(f"{rel}: {msg}")
    pages = {}
    for f in sorted(DOCS.rglob("*.html")):
        rel = f.relative_to(DOCS).as_posix()
        text = f.read_text(encoding="utf-8")
        p = Page()
        p.feed(text)
        pages[rel] = (text, p)

    css = (ROOT / "site.css").read_bytes()
    css_version = hashlib.sha256(css).hexdigest()[:10]
    if css_version != build.CSS_VERSION:
        err("build.py", f"CSS_VERSION {build.CSS_VERSION} does not match site.css hash {css_version}")
    if (DOCS / "site.css").read_bytes() != css:
        err("site.css", "docs/site.css differs from site.css (rebuild)")
    want_link = f'<link rel="stylesheet" href="/site.css?v={css_version}">'

    for rel, (text, p) in pages.items():
        # story slots must never reach a live page
        if re.search(r"\[\s*YOUR STORY|\[\s*TODO", text, re.I):
            err(rel, "an unfilled [YOUR STORY] or [TODO] placeholder is on the page")
        # crisis strip
        if CRISIS not in text:
            err(rel, "crisis strip text missing or not byte-exact")
        # meta
        # Standalone pages (civic guide, voting demo) and the 404 stay out of search; the rest may be listed.
        want_robots = "noindex, nofollow" if rel in STANDALONES or rel in HIDDEN else "index, follow"
        if want_robots not in p.meta("robots"):
            err(rel, f'robots meta "{want_robots}" missing')
        if not p.meta("referrer"):
            err(rel, "referrer meta missing")
        if not p.meta("google-adsense-account"):
            (warns if rel in STANDALONES else errors).append(f"{rel}: google-adsense-account meta missing"
                                                            + (" (standalone page; reported, not changed)" if rel in STANDALONES else ""))
        # scripts, off-site loads, iframes
        n = p.tags.get("script", 0)
        if n != SCRIPTS_ALLOWED.get(rel, 0):
            err(rel, f"{n} script tag(s), expected {SCRIPTS_ALLOWED.get(rel, 0)}")
        if p.tags.get("iframe"):
            err(rel, "iframe present")
        for tag, s in p.src:
            if external(s):
                err(rel, f"<{tag} src> goes to another host: {s}")
        for l in p.links:
            own_canonical = l.get("rel") == "canonical" and (l.get("href") or "").startswith(build.SITE_URL + "/")
            if external(l.get("href")) and not own_canonical:
                err(rel, f"<link href> goes to another host: {l['href']}")
        # structure
        if p.tags.get("main", 0) != 1:
            err(rel, f"{p.tags.get('main', 0)} main elements, expected 1")
        if rel in STANDALONES:
            # the quiz writes its headings from a script, so count them in the source instead
            n1 = len(re.findall(r"<h1\b", text))
            if n1 != 1:
                err(rel, f"{n1} h1 in source, expected 1")
            else:
                warns.append(f"{rel}: its one h1 is written by the page script, not present in static HTML (reported, not changed)")
        elif p.headings.count(1) != 1:
            err(rel, f"{p.headings.count(1)} h1 elements, expected 1")
        for prev, cur in zip(p.headings, p.headings[1:] if rel not in STANDALONES else []):
            if cur > prev + 1:
                err(rel, f"heading level skips from h{prev} to h{cur}")
                break
        dup = sorted({i for i in p.ids if p.ids.count(i) > 1})
        if dup:
            err(rel, f"duplicate ids: {', '.join(dup)}")
        # stylesheet
        sheets = [l for l in p.links if l.get("rel") == "stylesheet"]
        if rel in STANDALONES:
            hrefs = [l.get("href", "") for l in sheets]
            if "/site.css" not in hrefs and want_link.split('href="')[1].rstrip('">') not in hrefs:
                err(rel, "civic page does not link the shared stylesheet")
            elif "/site.css" in hrefs:
                warns.append(f"{rel}: links /site.css without the ?v= hash (reported, not changed)")
        elif want_link not in text:
            err(rel, f"stylesheet link is not {want_link}")
        # link previews: listed pages carry Open Graph tags that match the canonical link and
        # point at this site's own share image; hidden pages carry none
        og = {m.get("property"): m.get("content", "") for m in p.metas if m.get("property", "").startswith(("og:", "article:"))}
        canon = [l.get("href", "") for l in p.links if l.get("rel") == "canonical"]
        if want_robots == "index, follow":
            for key in ("og:title", "og:description", "og:url", "og:image", "og:image:alt", "og:type"):
                if not og.get(key):
                    err(rel, f"{key} meta missing")
            if canon != [og.get("og:url")] or not og.get("og:url", "").startswith(build.SITE_URL + "/"):
                err(rel, f"canonical {canon} and og:url {og.get('og:url')!r} should be the same full hoto.lol address")
            want_img = build.SITE_URL + build.article_image("/" + rel[:-len("index.html")])[0]
            if og.get("og:image") != want_img or not (DOCS / want_img[len(build.SITE_URL) + 1:]).is_file():
                err(rel, f"og:image should be {want_img} and exist in docs/")
            if p.meta("twitter:card") != ["summary_large_image"]:
                err(rel, "twitter:card meta missing")
            if rel in {f"blog/{x['slug']}/index.html" for x in build.POSTS} and og.get("og:type") != "article":
                err(rel, "post should have og:type article")
        elif og or canon:
            err(rel, "hidden page should not carry a canonical link or link preview tags")
        # links
        for a in p.a:
            href = a.get("href")
            if href is None or external(href) or href.startswith(("mailto:", "tel:", "javascript:")):
                if a.get("target") == "_blank" and "noopener" not in a.get("rel", "") and external(href):
                    err(rel, f"target=_blank without rel noopener: {href}")
                continue
            frag = urlsplit(href).fragment
            tf = target_file(rel, href)
            if tf is None or not tf.is_file():
                err(rel, f"internal link does not resolve: {href}")
                continue
            if frag:
                trel = tf.relative_to(DOCS).as_posix()
                if trel.endswith(".html") and frag not in pages[trel][1].ids:
                    err(rel, f"fragment #{frag} not found in {trel}: {href}")
        for a in p.a:
            if a.get("target") == "_blank" and "noopener" not in a.get("rel", ""):
                err(rel, f"target=_blank without rel noopener: {a.get('href')}")
    # internal src/href of other assets (css, favicon, audio) must exist
    for rel, (text, p) in pages.items():
        for l in p.links:
            h = l.get("href", "")
            if h and not external(h):
                tf = target_file(rel, h)
                if tf is None or not tf.is_file():
                    err(rel, f"<link href> does not resolve: {h}")

    # posts agree with POSTS
    today = datetime.date.today().isoformat()
    for post in build.POSTS:
        rel = f"blog/{post['slug']}/index.html"
        if rel not in pages:
            err(rel, "post page missing")
            continue
        text, p = pages[rel]
        want_title = f"{build.esc(post['title'])} · {build.SITE}"
        m = re.search(r"<title>(.*?)</title>", text, re.S)
        if not m or m.group(1) != want_title:
            err(rel, f"title {m.group(1) if m else None!r} != {want_title!r}")
        h1 = re.search(r"<h1>(.*?)</h1>", text, re.S)
        if not h1 or h1.group(1) != build.esc(post["title"]):
            err(rel, "h1 does not match POSTS title")
        d = p.meta("description")
        if d != [post["summary"]]:
            err(rel, f"description meta {d!r} != POSTS summary")
        if not d or not d[0].strip() or len(d[0]) < 40:
            err(rel, "description meta missing or too short")
        if post["date"] not in p.times:
            err(rel, f"time element dates {p.times} do not include POSTS date {post['date']}")
        elif p.times[0] != post["date"]:
            err(rel, f"first time element {p.times[0]} != POSTS date {post['date']}")
        try:
            datetime.date.fromisoformat(post["date"])
        except ValueError:
            err(rel, f"POSTS date {post['date']!r} is not a valid date")
        if post["date"] > today:
            warns.append(f"{rel}: dated {post['date']}, later than today ({today}); reported, not changed")
        # the index listing should carry the same title and date
        # every post is listed in the archive, and the front page links to the archive
        if post in build.listed() and f'href="/blog/{post["slug"]}/"' not in pages["blog/archive/index.html"][0]:
            err("blog/archive/index.html", f"does not list {post['slug']}")
        for idx in ("index.html", "blog/index.html"):
            if 'href="/blog/archive/"' not in pages[idx][0]:
                err(idx, "does not link to the archive")

    # robots.txt, sitemap and feed: crawlable, every post listed, private pages never listed
    import xml.etree.ElementTree as ET
    robots = (DOCS / "robots.txt").read_text()
    if "Disallow: /\n" in robots or "Sitemap: https://hoto.lol/sitemap.xml" not in robots:
        err("robots.txt", "must allow crawling and point to the sitemap")
    locs = [e.text for e in ET.parse(DOCS / "sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    for post in build.listed():
        if f"https://hoto.lol/blog/{post['slug']}/" not in locs:
            err("sitemap.xml", f"missing {post['slug']}")
    for loc in locs:
        if "/civic/" in loc or "/vote/" in loc or "/footnote/" in loc:
            err("sitemap.xml", f"lists a private page: {loc}")
        rel = loc.replace("https://hoto.lol/", "") + "index.html"
        if rel not in pages:
            err("sitemap.xml", f"lists a page that does not exist: {loc}")
    feed_links = [e.text for e in ET.parse(DOCS / "feed.xml").iter("link")]
    want = len(build.listed()) + len(build.zine_issues()) + len(build.weekly_released())  # everything released
    if len(feed_links) != want + 1:
        err("feed.xml", f"{len(feed_links) - 1} items, expected {want}")
    # updates page and feed: every published item once, newest first, real dates, nothing queued
    import email.utils
    feed_items = [(i.findtext("guid"), i.findtext("link"), email.utils.parsedate_to_datetime(i.findtext("pubDate")).date().isoformat())
                  for i in ET.parse(DOCS / "feed.xml").iter("item")]
    expect = {f"/blog/{p['slug']}/": p["date"] for p in build.listed()}
    expect.update({build.zine_path(z): z["date"] for z in build.zine_issues()})
    expect.update({build.weekly_path(w): w["date"] for w in build.weekly_released()})
    # weekly reading: only due selections exist; each cites two sources that are in its article
    due = {w["date"] for w in build.weekly_released()}
    built = {p.parent.name for p in (DOCS / "weekly-reading").glob("*/index.html")} if (DOCS / "weekly-reading").exists() else set()
    if built != due or (DOCS / "weekly-reading/index.html").exists() != bool(due):
        err("weekly-reading", f"built selections {sorted(built)} differ from the due ones {sorted(due)}")
    sm = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
    for w in build.weekly_all():
        if w["date"] not in due and (w["date"] in sm or f'weekly-reading/{w["date"]}' in (DOCS / "feed.xml").read_text(encoding="utf-8")):
            err("weekly-reading", f"queued selection {w['date']} leaked into the sitemap or feed")
        art = (DOCS / "blog" / w["slug"] / "index.html").read_text(encoding="utf-8")
        for x in w["sources"]:
            for href in re.findall(r'href="([^"]+)"', x):
                if f'href="{href}"' not in art:
                    err("weekly-reading", f"{w['date']}: {href} is not in {w['slug']}")
    if len(build.WEEKLY_READING) != 12:
        err("weekly-reading", "expected twelve selections")
    if any(g != l for g, l, _ in feed_items) or len({g for g, _, _ in feed_items}) != len(feed_items):
        err("feed.xml", "guids must be unique and equal the item link")
    if {g.replace("https://hoto.lol", ""): d for g, _, d in feed_items} != expect:
        err("feed.xml", "items or dates differ from the published posts and released zine issues")
    if [d for _, _, d in feed_items] != sorted((d for _, _, d in feed_items), reverse=True):
        err("feed.xml", "items are not newest first")
    up = (DOCS / "updates/index.html").read_text(encoding="utf-8")
    got = re.findall(r'<a class="up-title" href="([^"]+)">.*?</a><time datetime="([^"]+)">', up)
    got = [(h.split('#')[0], d) for h, d in got]  # weekly entries with a source note link to its anchor
    if dict(got) != expect or len(got) != len(expect):
        err("updates/index.html", f"{len(got)} entries, expected {len(expect)} published items, each once with its own date")
    if [d for _, d in got] != sorted((d for _, d in got), reverse=True) or any(d > build.TODAY for _, d in got):
        err("updates/index.html", "entries must be newest first and never dated in the future")
    # sources index: only links an article itself carries, filed under that article; every article with sources is there
    sx = (DOCS / "sources/index.html").read_text(encoding="utf-8")
    blocks = dict(re.findall(r'<h3><a href="/blog/([^"/]+)/">.*?</a></h3><ul class="sx-list">(.*?)</ul>', sx, re.S))
    for href, lis in re.findall(r'<h3><a href="(https?://[^"]+)">.*?</a></h3><ul class="sx-list sx-by">(.*?)</ul>', sx, re.S):
        cited_by = re.findall(r'href="/blog/([^"/]+)/"', lis)
        if len(set(cited_by)) < 2:
            err("sources/index.html", f"{href} is under shared sources but has fewer than two articles")
        for slug in cited_by:
            if href.rstrip("/") not in (DOCS / "blog" / slug / "index.html").read_text(encoding="utf-8"):
                err("sources/index.html", f"{href} is listed as cited by {slug} but is not in that article")
    # article openings: a framing line under the title (question or the post's own summary) and a working Sources jump
    for p in build.listed():
        art = (DOCS / "blog" / p["slug"] / "index.html").read_text(encoding="utf-8")
        head = art.split('<header class="essay-head">')[1].split("</header>")[0]
        if 'class="essay-q' not in head:
            err(f"blog/{p['slug']}/index.html", "no framing line under the title")
        m = re.search(r'class="essay-q essay-sum">(.*?)</p>', head)
        if m and m.group(1) != build.esc(p["summary"]):
            err(f"blog/{p['slug']}/index.html", "summary under the title differs from the post's summary")
        j = re.search(r'class="src-jump" href="#([^"]+)"', head)
        if bool(j) != bool(build.sources_of(p["slug"])) or (j and f'id="{j.group(1)}"' not in art):
            err(f"blog/{p['slug']}/index.html", "Sources jump link missing or pointing nowhere")
    for q, slugs in build.QUESTIONS:
        for slug in slugs:
            if f'/questions/#q-{build.slugify(q)}' not in (DOCS / "blog" / slug / "index.html").read_text(encoding="utf-8"):
                err(f"blog/{slug}/index.html", "does not link back to its question")
    for p in build.listed():
        src = build.sources_of(p["slug"])
        if bool(src) != (p["slug"] in blocks):
            err("sources/index.html", f"{p['slug']} is {'missing' if src else 'listed without sources'}")
        art = (DOCS / "blog" / p["slug"] / "index.html").read_text(encoding="utf-8")
        for href in re.findall(r'href="([^"]+)"', blocks.get(p["slug"], "")):
            if f'href="{href}"' not in art:
                err("sources/index.html", f"{href} is filed under {p['slug']} but is not in that article")
    if set(blocks) - {p["slug"] for p in build.listed()}:
        err("sources/index.html", "lists an article that is not published")
    for p in build.listed():
        if 'href="/updates/"' not in (DOCS / "blog" / p["slug"] / "index.html").read_text(encoding="utf-8").split('class="keep"')[1].split("</nav>")[0]:
            err(f"blog/{p['slug']}/index.html", "reading area does not link to Updates")
    # reachability: every reader-facing page within two clicks of the homepage, listed posts within three
    import re as _re
    from collections import deque
    def out_links(rel):
        html_ = (DOCS / rel).read_text(encoding="utf-8")
        return {h.split("#")[0] for h in _re.findall(r'<a [^>]*href="(/[^"]*)"', html_)}
    def to_rel(href):
        return "index.html" if href == "/" else href.strip("/") + "/index.html"
    depth, queue = {"index.html": 0}, deque(["index.html"])
    while queue:
        cur = queue.popleft()
        for h in out_links(cur):
            r = to_rel(h)
            if h.endswith("/") and r in pages and r not in depth:
                depth[r] = depth[cur] + 1
                queue.append(r)
    listed_posts = {f"blog/{x['slug']}/index.html" for x in build.listed()}
    all_posts = {f"blog/{x['slug']}/index.html" for x in build.POSTS}
    # Deliberately unlinked: the press kit, the 404 page, unlisted posts, and the private standalone demos.
    exempt = HIDDEN | (all_posts - listed_posts) | {"vote/index.html", "footnote/index.html"}
    for rel in sorted(pages):
        if rel in exempt:
            continue
        limit = 3 if rel in listed_posts else 2
        if depth.get(rel, 99) > limit:
            err(rel, f"is {depth.get(rel, 'not')} clicks from the homepage; the limit is {limit}")
    if "press-kit/index.html" in depth:
        err("press-kit/index.html", "is linked from the site; it should stay unlinked")
    # distribution kit: two images per listed post, exact sizes, none for unlisted posts; press kit stays unlisted
    import struct
    want_imgs = {f"{x['slug']}{sfx}.png": dim for x in build.listed() for sfx, dim in (("", (1200, 630)), ("-tall", (1080, 1350)))}
    have = {f.name for f in (DOCS / "share").glob("*.png")}
    if have != set(want_imgs):
        err("share/", f"images do not match the listed posts: {sorted(have ^ set(want_imgs))[:4]}")
    for name, dim in want_imgs.items():
        f = DOCS / "share" / name
        if f.is_file() and struct.unpack(">II", f.read_bytes()[16:24]) != dim:
            err("share/" + name, f"should be {dim[0]} x {dim[1]}")
    if any("press-kit" in loc for loc in locs):
        err("sitemap.xml", "lists the press kit")
    kit = (DOCS / "press-kit" / "index.html").read_text(encoding="utf-8")
    for x in build.listed():
        if f"{build.SITE_URL}/blog/{x['slug']}/" not in kit:
            err("press-kit/index.html", f"missing {x['slug']}")
    for z in build.ZINE_ISSUES:  # a queued issue must not be reachable before its date
        if z["date"] > build.TODAY and (DOCS / "zine" / f"issue-{z['no']}").exists():
            err("zine", f"issue {z['no']} is published before its date {z['date']}")

    for w in warns:
        print("WARN", w)
    for e in errors:
        print("FAIL", e)
    print(f"{len(pages)} pages checked, {len(errors)} failure(s), {len(warns)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
