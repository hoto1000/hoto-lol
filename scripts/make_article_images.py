"""Make the share images for every listed article (the distribution kit, build loop round 27).

Run: python3 scripts/make_article_images.py   (needs Pillow; writes share/<slug>.png and share/<slug>-tall.png)
The images are committed, so the site build does not need Pillow. Two per article:
  share/<slug>.png       1200 x 630   link preview: beige page, burgundy ink
  share/<slug>-tall.png  1080 x 1350  social post:  burgundy page, beige ink
Each carries the subject, the article's own title set in full, and the wordmark. Nothing else: no
author, no date, no quote. A title that cannot fit at the smallest size stops the run with an error;
it is never cut short or reworded. Liberation fonts (SIL Open Font License).
"""
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

FONTS = "/usr/share/fonts/truetype/liberation/"
SERIF_BOLD, SANS_BOLD, MONO = FONTS + "LiberationSerif-Bold.ttf", FONTS + "LiberationSans-Bold.ttf", FONTS + "LiberationMono-Bold.ttf"
BEIGE, BURGUNDY, INK = (244, 236, 220), (110, 18, 38), (42, 10, 17)
OUT = ROOT / "share"
# (suffix, width, height, page, ink, rule, margin x, label size, start, minimum, max lines, zone top, zone bottom, rule y, wordmark size)
FORMATS = [
    ("", 1200, 630, BEIGE, INK, BURGUNDY, 90, 26, 80, 48, 4, 0.22, 0.80, 0.82, 42),
    ("-tall", 1080, 1350, BURGUNDY, BEIGE, BEIGE, 90, 30, 110, 64, 6, 0.175, 0.825, 0.86, 48),
]


def contrast(a, b):
    def lum(c):
        ch = [(v / 255) / 12.92 if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def wrap(d, text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if d.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line]


def fit(d, title, width, height, start, minimum, max_lines, slug):
    for size in range(start, minimum - 1, -2):
        font = ImageFont.truetype(SERIF_BOLD, size)
        lines = wrap(d, title, font, width)
        lh = round(size * 1.12)
        if (len(lines) <= max_lines and len(lines) * lh <= height
                and all(d.textlength(x, font=font) <= width for x in lines)):
            return font, lines, lh
    raise SystemExit(f"{slug}: the title does not fit in {max_lines} lines at {minimum}px; it is never shortened")


def draw(p, fmt):
    suffix, W, H, page, ink, rule, mx, label, start, minimum, max_lines, top, bottom, rule_y, mark = fmt
    for a in (ink, rule):
        if contrast(a, page) < 4.5:
            raise SystemExit(f"contrast {contrast(a, page):.2f} is under 4.5")
    img = Image.new("RGB", (W, H), page)
    d = ImageDraw.Draw(img)
    subject = build.frame(p["slug"])["theme"].upper()
    d.text((mx, round(H * 0.09)), subject, font=ImageFont.truetype(MONO, label), fill=rule)
    zone_top, zone_h = round(H * top), round(H * (bottom - top))
    font, lines, lh = fit(d, p["title"], W - 2 * mx, zone_h, start, minimum, max_lines, p["slug"])
    y = zone_top + (zone_h - lh * len(lines)) // 2
    for line in lines:
        d.text((mx, y), line, font=font, fill=ink)
        y += lh
    assert " ".join(lines) == " ".join(p["title"].split()), p["slug"]
    ry = round(H * rule_y)
    d.rectangle((mx, ry, W - mx, ry + 1), fill=rule)
    wm = ImageFont.truetype(SANS_BOLD, mark)
    d.text((mx, H - round(H * 0.09) - mark + (10 if not suffix else 0)), "hoto.lol", font=wm, fill=ink)
    img.save(OUT / f"{p['slug']}{suffix}.png")
    return font.size, len(lines)


def main():
    OUT.mkdir(exist_ok=True)
    keep = set()
    for p in build.listed():
        for fmt in FORMATS:
            size, n = draw(p, fmt)
            keep.add(f"{p['slug']}{fmt[0]}.png")
    for f in OUT.glob("*.png"):          # an unlisted post keeps no images
        if f.name not in keep:
            f.unlink()
    print(f"wrote {len(keep)} images for {len(keep) // 2} listed articles into share/")


if __name__ == "__main__":
    main()
