#!/usr/bin/env python3
"""Source link audit. Run by hand or from the "Source link audit" workflow, never as part of the build.

Reads every source entry the listed articles cite (build.sources_of), checks each unique external URL,
and prints a report: status, final destination, the articles that cite it, and a classification.
A 2xx answer does not prove the page is the cited work; redirects and restricted answers need a person.
Usage: python3 scripts/check_sources.py [--json report.json]
"""
import concurrent.futures
import importlib.util
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "build.py")
build = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(ROOT))
spec.loader.exec_module(build)

UA = "Mozilla/5.0 (compatible; source-link-audit)"


def fetch(url, method):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    with urllib.request.urlopen(req, timeout=20) as r:
        if method == "GET":
            r.read(2048)
        return r.status, r.geturl()


def check(url):
    last = ("error", url, "no attempt")
    for attempt in range(2):
        for method in ("HEAD", "GET"):
            try:
                status, final = fetch(url, method)
                return status, final, ""
            except urllib.error.HTTPError as e:
                last = (e.code, e.geturl() or url, "")
                if e.code in (404, 410) and method == "GET":
                    return last
            except Exception as e:  # timeouts, DNS, TLS, refused
                last = ("error", url, type(e).__name__ + ": " + str(e)[:80])
        time.sleep(2)
    return last


def classify(url, status, final):
    if status == "error" or (isinstance(status, int) and status >= 500):
        return "Inconclusive; retry separately"
    if status in (404, 410):
        return "Potentially broken; investigate"
    if status in (401, 403, 429) or (isinstance(status, int) and 400 <= status < 500):
        return "Restricted; not necessarily broken"
    a, b = urlsplit(url), urlsplit(final)
    same = (a.netloc.removeprefix("www."), a.path.rstrip("/")) == (b.netloc.removeprefix("www."), b.path.rstrip("/"))
    if same:
        return "Reachable"
    if b.path.strip("/") == "" and a.path.strip("/") != "":
        return "Manual review required (redirects to a homepage)"
    return "Redirected; review destination"


def main():
    cited, entries = {}, 0
    for p in build.listed():
        for entry in build.sources_of(p["slug"]):
            entries += 1
            for href in re.findall(r'href="(https?://[^"]+)"', entry):
                cited.setdefault(href, [])
                if p["slug"] not in cited[href]:
                    cited[href].append(p["slug"])
    urls = sorted(cited)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, urls))
    rows = []
    for url, (status, final, note) in zip(urls, results):
        rows.append({"url": url, "status": status, "final": final, "note": note,
                     "class": classify(url, status, final), "articles": cited[url]})
    counts = {}
    for r in rows:
        counts[r["class"]] = counts.get(r["class"], 0) + 1
    print(f"SOURCE AUDIT: {entries} source entries, {len(urls)} unique URLs checked")
    for k, v in sorted(counts.items()):
        print(f"  {v:4d}  {k}")
    for r in rows:
        if r["class"] != "Reachable":
            print(f"ROW | {r['class']} | {r['status']} | {r['url']} | {r['final']} | {','.join(r['articles'])} | {r['note']}")
    if "--json" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0  # a report, not a gate: dead links are for a person to judge


if __name__ == "__main__":
    sys.exit(main())
