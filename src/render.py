"""
Renders the profile README cards as animated SVGs, in a light and a dark
variant, and points the README at the latest blog post.

Standard library only, so the daily GitHub Action needs nothing installed.
  python3 src/render.py            render with animations
  STATIC=1 python3 src/render.py   render the final frame only (for screenshots)

Author: André Gaudet, 2026-12-15
"""
import base64, html, json, os, re, urllib.request
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "cards"
FEED = "https://blog.gaudet.se/feed.xml"
STATIC = os.environ.get("STATIC") == "1"

THEMES = {
    "light": dict(bg="#f3f4f5", tile="#e6e8ea", win="#fbfbfb", ink="#161513",
                  muted="#6d6a63", line="#d8dbde", accent="#b3341f"),
    "dark":  dict(bg="#171615", tile="#22211f", win="#1c1b19", ink="#efeeea",
                  muted="#8f8b84", line="#2f2d2a", accent="#d4543a"),
}
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FONT_B64 = base64.b64encode((SRC / "fonts/schibsted-500.woff").read_bytes()).decode()
METRICS = json.loads((SRC / "fonts/metrics.json").read_text())


def width(text, size, tracking=0.0):
    """Width in px of text set in Schibsted Grotesk Medium at size px."""
    adv = METRICS["advance"]
    units = sum(adv.get(str(ord(c)), METRICS["upm"] // 2) for c in text)
    return units * size / METRICS["upm"] + tracking * size * len(text)


def wrap(text, size, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and width(trial, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def esc(s):
    return html.escape(s, quote=True)


def svg(w, h, t, body, extra_css=""):
    """Wraps a card: embedded font, shared keyframes, reduced-motion and STATIC off-switch."""
    off = "*{animation:none!important}"
    css = f"""
@font-face{{font-family:'SG';src:url(data:font/woff;base64,{FONT_B64}) format('woff')}}
text{{font-family:'SG',system-ui,sans-serif;font-weight:500;fill:{t['ink']}}}
.m{{fill:{t['muted']}}} .a{{fill:{t['accent']}}} .mono{{font-family:{MONO};font-weight:400}}
.rise{{opacity:0;animation:rise .7s cubic-bezier(.2,.7,.2,1) forwards}}
.fade{{opacity:0;animation:fade .6s ease forwards}}
.nudge{{animation:nudge 4s ease-in-out 2.4s infinite}}
@keyframes rise{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
@keyframes fade{{to{{opacity:1}}}}
@keyframes nudge{{0%,80%,100%{{transform:none}}88%{{transform:translate(3px,-3px)}}}}
{extra_css}
@media (prefers-reduced-motion:reduce){{{off}.rise,.fade{{opacity:1}}}}
{(off + '.rise,.fade{opacity:1}') if STATIC else ''}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img"><style>{css}</style>{body}</svg>\n')


def arrow(x, y, size, color, cls="nudge"):
    """A ↗ drawn as strokes, so it looks the same everywhere."""
    s = size
    return (f'<g class="{cls}" style="transform-box:fill-box"><path d="M{x} {y+s}L{x+s} {y}M{x+s*0.3} {y}H{x+s}V{y+s*0.7}" '
            f'fill="none" stroke="{color}" stroke-width="{max(1.6, s/7):.1f}" stroke-linecap="round" stroke-linejoin="round"/></g>')


def d(sec):
    return f"animation-delay:{sec:.2f}s"


# ---------------------------------------------------------------- hero

def hero(t):
    W, H, P = 1200, 500, 56
    size, track = 104, -0.045
    b = [f'<rect width="{W}" height="{H}" rx="14" fill="{t["bg"]}"/>']
    b.append(f'<g class="fade" style="{d(0)}">'
             f'<text x="{P}" y="47" font-size="17">André Gaudet</text>'
             f'<circle cx="{W-P-width("Automation developer",17)-14}" cy="41" r="4" fill="{t["accent"]}"/>'
             f'<text x="{W-P}" y="47" font-size="17" text-anchor="end" class="m">Automation developer</text>'
             f'<rect x="{P}" y="73" width="{W-2*P}" height="1" fill="{t["line"]}"/></g>')

    def word(txt, x, y, delay, cls=""):
        return (f'<text x="{x:.1f}" y="{y}" font-size="{size}" letter-spacing="{track}em" '
                f'class="rise {cls}" style="{d(delay)}">{esc(txt)}</text>')

    y1, y2 = 214, 318
    b.append(word("Built once.", P, y1, 0.15))
    x = P
    b.append(word("Runs", x, y2, 0.45))
    x += width("Runs ", size, track)
    hand_w = width("by hand", size, track)
    b.append(f'<text x="{x:.1f}" y="{y2}" font-size="{size}" letter-spacing="{track}em" class="rise hand" '
             f'style="{d(0.6)}">by hand</text>')
    b.append(f'<rect x="{x-6:.1f}" y="{y2-38}" width="{hand_w+10:.1f}" height="7" fill="{t["accent"]}" class="strike"/>')
    x += hand_w + width(" ", size, track)
    b.append(word("forever", x, y2, 1.75))
    x += width("forever", size, track)
    b.append(f'<circle cx="{x+size*0.06:.1f}" cy="{y2-size*0.085:.1f}" r="{size*0.085:.1f}" fill="{t["accent"]}" class="dot"/>')

    px = W - P - 440
    para = [
        [("If a task happens twice, ", "m"), ("I build the thing that", "")],
        [("does it", ""), (", in PowerShell, Python, Rust or n8n.", "m")],
    ]
    for i, parts in enumerate(para):
        spans = "".join(f'<tspan class="{c}">{esc(s)}</tspan>' for s, c in parts)
        b.append(f'<text x="{px}" y="{392 + i*31}" font-size="20" class="fade" style="{d(2.25)}">{spans}</text>')

    css = f"""
.hand{{animation:rise .7s cubic-bezier(.2,.7,.2,1) .6s forwards,dim .5s ease 1.45s forwards}}
@keyframes dim{{to{{fill:{t['muted']}}}}}
.strike{{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:strike .45s cubic-bezier(.6,0,.2,1) 1.25s forwards}}
@keyframes strike{{to{{transform:scaleX(1)}}}}
.dot{{transform-box:fill-box;transform-origin:center;transform:scale(0);animation:pop .5s cubic-bezier(.3,1.6,.5,1) 2.05s forwards}}
@keyframes pop{{to{{transform:scale(1)}}}}"""
    if STATIC:
        css += f".hand{{fill:{t['muted']}}}.strike,.dot{{transform:none}}"
    else:
        css += f"@media (prefers-reduced-motion:reduce){{.hand{{fill:{t['muted']}}}.strike,.dot{{transform:none}}}}"
    return svg(W, H, t, "".join(b), css)


# ---------------------------------------------------------------- link cards

LINKS = [
    ("01", "Portfolio", "gaudet.se", "Projects, tools and the problems they solve."),
    ("02", "Writing", "blog.gaudet.se", "Patching, automation and what breaks in between."),
    ("03", "Scripts", "get.gaudet.se", "One line, any tool. Admin scripts that dry run first."),
]


def link_card(t, i):
    num, label, title, desc = LINKS[i]
    W, H, P = 400, 230, 30
    delay = 0.2 + i * 0.15
    b = [f'<g class="rise" style="{d(delay)}">',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="{t["tile"]}" stroke="{t["line"]}"/>',
         f'<text x="{P}" y="{P+18}" font-size="17" class="m">{num}  ·  {label}</text>',
         arrow(W - P - 16, P + 3, 16, t["ink"]),
         f'<text x="{P}" y="{H-86}" font-size="36" letter-spacing="-.02em">{esc(title)}</text>']
    for j, line in enumerate(wrap(desc, 19, W - 2 * P)):
        b.append(f'<text x="{P}" y="{H-50+j*26}" font-size="19" class="m">{esc(line)}</text>')
    b.append("</g>")
    return svg(W, H, t, "".join(b))


# ---------------------------------------------------------------- terminal

def terminal(t):
    """A terminal that types the one-liner and prints the menu, on a loop (SMIL)."""
    W, H = 800, 400
    LOOP = 13.0
    fs, lh, x0, y0 = 17, 26, 26, 82
    cw = fs * 0.6  # monospace advance; pinned with textLength so every font agrees

    def show(at, hide=LOOP - 0.6):
        if STATIC:
            return ""
        kt = f"0;{at/LOOP:.4f};{hide/LOOP:.4f};1"
        return (f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" '
                f'calcMode="discrete" values="0;1;0;0" keyTimes="{kt}"/>')

    b = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="{t["win"]}" stroke="{t["line"]}"/>',
         f'<path d="M12.5 .5H{W-12.5}A12 12 0 0 1 {W-.5} 12.5V40H.5V12.5A12 12 0 0 1 12.5 .5Z" fill="{t["tile"]}"/>',
         f'<rect x=".5" y="40" width="{W-1}" height="1" fill="{t["line"]}"/>']
    for k in range(3):
        b.append(f'<circle cx="{22+k*16}" cy="20.5" r="5" fill="{t["line"]}"/>')
    b.append(f'<text x="{W/2}" y="26" font-size="14" text-anchor="middle" class="m">Terminal</text>')
    b.append(f'<text x="{W-22}" y="26" font-size="14" text-anchor="end" class="m">Example run</text>')

    def mono(x, y, s, cls="", at=None, fixed=False):
        tl = f' textLength="{len(s)*cw:.1f}" lengthAdjust="spacingAndGlyphs"' if fixed else ""
        anim = show(at) if at is not None else ""
        op = ' opacity="0"' if (at is not None and not STATIC) else ""
        return (f'<text x="{x}" y="{y}" font-size="{fs}" class="mono {cls}" xml:space="preserve"{tl}{op}>'
                f'{esc(s)}{anim}</text>')

    # the typed command
    cmd = "irm get.gaudet.se | iex"
    T0, PER = 0.6, 0.07
    px = x0 + 4 * cw
    b.append(mono(x0, y0, "PS>", "a", fixed=True))
    if STATIC:
        b.append(mono(px, y0, cmd, fixed=True))
    else:
        n = len(cmd)
        times = [0, T0 / LOOP] + [(T0 + (k + 1) * PER) / LOOP for k in range(n)] + [(LOOP - 0.6) / LOOP, 1]
        widths = [0, 0] + [(k + 1) * cw for k in range(n)] + [0, 0]
        kt = ";".join(f"{v:.4f}" for v in times)
        vals = ";".join(f"{v:.1f}" for v in widths)
        b.append(f'<clipPath id="typed"><rect x="{px}" y="{y0-fs}" height="{fs+8}" width="0">'
                 f'<animate attributeName="width" dur="{LOOP}s" repeatCount="indefinite" calcMode="discrete" '
                 f'values="{vals}" keyTimes="{kt}"/></rect></clipPath>')
        b.append(f'<g clip-path="url(#typed)">{mono(px, y0, cmd, fixed=True)}</g>')
        xs = ";".join(f"{px + w:.1f}" for w in widths)
        b.append(f'<rect y="{y0-fs+3}" width="{cw:.1f}" height="{fs+2}" fill="{t["accent"]}" opacity=".85">'
                 f'<animate attributeName="x" dur="{LOOP}s" repeatCount="indefinite" calcMode="discrete" values="{xs}" keyTimes="{kt}"/>'
                 f'<animate attributeName="opacity" dur="1s" repeatCount="indefinite" values=".85;.85;0;0" keyTimes="0;.5;.5;1"/></rect>')

    tm = T0 + len(cmd) * PER + 0.5   # menu appears
    rows = [
        (2, [("get.gaudet.se", ""), (".", "a")], [("33 scripts", "m")]),
        (3, [("Interactive, and a dry run unless you say otherwise.", "m")], None),
        (5, [("My tools", "m")], [("Troubleshoot", "m")]),
        (6, [("01 ", "m"), ("uppa", "")], [("11 ", "m"), ("supportpack", "")]),
        (7, [("02 ", "m"), ("puppa", "")], [("12 ", "m"), ("events", "")]),
        (8, [("03 ", "m"), ("euppa", "")], [("13 ", "m"), ("perf", "")]),
        (9, [("04 ", "m"), ("muppa", "")], [("14 ", "m"), ("startup", "")]),
    ]
    col2 = x0 + 2 * cw + 26 * cw
    for i, (row, left, right) in enumerate(rows):
        y = y0 + row * lh - lh
        at = tm + i * 0.12
        for col, parts in ((x0 + 2 * cw, left), (col2, right)):
            if not parts:
                continue
            cx = col
            if parts is right and row == 2:  # right-align "33 scripts" to the rule
                cx = x0 + 2 * cw + 50 * cw - len(parts[0][0]) * cw
            for s, c in parts:
                b.append(mono(f"{cx:.1f}", y, s, c, at=at, fixed=True))
                cx += len(s) * cw
    y_rule = y0 + 9 * lh - 6
    b.append(f'<rect x="{x0+2*cw:.1f}" y="{y_rule}" width="{50*cw:.1f}" height="1" fill="{t["line"]}"'
             + (' opacity="0">' + show(tm + 0.9) + '</rect>' if not STATIC else '/>'))
    tp = tm + 2.2
    yp = y0 + 10 * lh
    b.append(mono(f"{x0+2*cw:.1f}", yp, ">", "a", at=tp, fixed=True))
    b.append(mono(f"{x0+4*cw:.1f}", yp, "13", "", at=tp + 0.5, fixed=True))
    b.append(mono(f"{x0+2*cw:.1f}", yp + lh, "Why is it slow? CPU, memory, disk and the worst programs.", "m",
                  at=tp + 1.3, fixed=True))
    return svg(W, H, t, "".join(b))


# ---------------------------------------------------------------- latest post

def latest_post():
    try:
        with urllib.request.urlopen(FEED, timeout=20) as r:
            root = ElementTree.fromstring(r.read())
        item = root.find("./channel/item")
        return dict(title=item.findtext("title").strip(), link=item.findtext("link").strip(),
                    date=parsedate_to_datetime(item.findtext("pubDate")))
    except Exception as e:  # keep the last good card if the blog is unreachable
        print("feed unavailable:", e)
        return None


def latest_card(t, post):
    W, H, P = 400, 400, 30
    head, _, rest = post["title"].partition(":")
    b = [f'<g class="rise" style="{d(0.35)}">',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="{t["tile"]}" stroke="{t["line"]}"/>',
         f'<circle cx="{P+4}" cy="{P+12}" r="4" fill="{t["accent"]}"/>',
         f'<text x="{P+16}" y="{P+18}" font-size="17" class="m">Latest writing</text>',
         f'<text x="{W-P}" y="{P+18}" font-size="17" text-anchor="end" class="m">'
         f'{post["date"].day} {post["date"]:%b %Y}</text>']
    y = P + 92
    for line in wrap(head.strip(), 40, W - 2 * P)[:3]:
        b.append(f'<text x="{P}" y="{y}" font-size="40" letter-spacing="-.025em">{esc(line)}</text>')
        y += 46
    y += 6
    for line in wrap(rest.strip(), 20, W - 2 * P)[:4]:
        b.append(f'<text x="{P}" y="{y}" font-size="20" class="m">{esc(line)}</text>')
        y += 28
    b.append(f'<text x="{P}" y="{H-P-2}" font-size="18" class="a">Read on blog.gaudet.se</text>')
    b.append(arrow(P + width("Read on blog.gaudet.se", 18) + 8, H - P - 15, 11, t["accent"]))
    b.append("</g>")
    return svg(W, H, t, "".join(b))


# ---------------------------------------------------------------- main

def main():
    OUT.mkdir(exist_ok=True)
    post = latest_post()
    for name, t in THEMES.items():
        files = {f"hero-{name}.svg": hero(t), f"terminal-{name}.svg": terminal(t)}
        for i in range(3):
            files[f"link{i+1}-{name}.svg"] = link_card(t, i)
        if post:
            files[f"latest-{name}.svg"] = latest_card(t, post)
        for fn, content in files.items():
            (OUT / fn).write_text(content)
    if post:
        readme = ROOT / "README.md"
        text = readme.read_text()
        text = re.sub(r'(<!-- latest -->\s*<a href=")[^"]*(")', rf'\g<1>{post["link"]}\2', text)
        readme.write_text(text)
    print("rendered", len(list(OUT.glob("*.svg"))), "cards", "(static)" if STATIC else "")


if __name__ == "__main__":
    main()
