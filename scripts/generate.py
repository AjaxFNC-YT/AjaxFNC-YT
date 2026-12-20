#!/usr/bin/env python3
"""
Generates the static/live SVG panels for the AjaxFNC-YT profile README.

  python scripts/generate.py   -> writes ./assets/*.svg

The animated banner and project cards (assets/*.webp) come from videos:
see scripts/make_media.py.

stats.svg / activity.svg use the GitHub GraphQL API when GH_TOKEN is set
(the workflow does this). Without a token they use demo data for previewing.
"""
import base64, json, os, random, re, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
USER = os.environ.get("GH_USER", "AjaxFNC-YT")
TOKEN = os.environ.get("GH_TOKEN", "")
OUT = os.path.join(HERE, "..", "assets")

TEXT, SOFT, MUTED, FAINT = "#f1f4f8", "#c9d3da", "#93a3ad", "#6d7f8a"
WARM = "#f6c177"
SANS = "'Inter','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">\n'
            f'<defs>{defs}</defs>\n{body}\n</svg>\n')


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", name)


def t(x, y, s, size=14, fill=TEXT, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>')


def glass_panel(name, W, H, bg):
    """Rounded panel with a blurred rain photo behind it."""
    with open(os.path.join(HERE, "bg", bg + ".jpg"), "rb") as f:
        img = base64.b64encode(f.read()).decode()
    defs = (f'<clipPath id="clip{name}"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
            f'<linearGradient id="tint{name}" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="#03070a" stop-opacity="0.55"/><stop offset="1" stop-color="#03070a" stop-opacity="0.2"/></linearGradient>')
    body = (f'<g clip-path="url(#clip{name})"><image href="data:image/jpeg;base64,{img}" width="{W}" height="{H}" '
            f'preserveAspectRatio="xMidYMid slice"/><rect width="{W}" height="{H}" fill="url(#tint{name})"/></g>'
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" stroke="#ffffff" stroke-opacity="0.09"/>')
    return defs, body


def glass_tile(x, y, w, h, r=12):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#ffffff" fill-opacity="0.05" '
            f'stroke="#ffffff" stroke-opacity="0.10"/>')


# ── section title ──────────────────────────────────────────────────────────
def title(fname, label):
    W, H = 1200, 44
    defs = ('<linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7f97a3" stop-opacity="0.55"/>'
            '<stop offset="1" stop-color="#7f97a3" stop-opacity="0"/></linearGradient>')
    x2 = 12 + len(label) * 11.5 + 22
    b = [t(12, 30, label, 20, TEXT, 600, "start", 'letter-spacing="-0.2"'),
         f'<rect x="{x2:.0f}" y="24" width="{1188 - x2:.0f}" height="1" fill="url(#l)"/>']
    write(fname, svg(W, H, "\n".join(b), defs))


# ── stack (real logos from simple-icons, CC0) ──────────────────────────────
def icon(slug, x, y, size, color):
    p = os.path.join(HERE, "icons", slug + ".svg")
    if not os.path.exists(p):
        return None
    d = re.search(r'<path d="([^"]+)"', open(p, encoding="utf-8").read()).group(1)
    s = size / 24
    return f'<path transform="translate({x} {y}) scale({s:.4f})" d="{d}" fill="{color}"/>'


def stack():
    W, H = 1200, 244
    defs, b0 = glass_panel("st", W, H, "stack")
    b = [b0]
    groups = [("Languages", [("rust", "Rust", "#f0a07a"), ("cplusplus", "C++", "#7fb0e6"), ("go", "Go", "#62d0e6"),
                             ("python", "Python", "#8ab4e8"), ("nodedotjs", "Node.js", "#86c97a"), ("typescript", "TypeScript", "#7aa7f0")]),
              ("Tools", [("unrealengine", "Unreal Engine", "#e8edf2"), (None, "IDA Pro", WARM), ("linux", "Linux", "#f0d77a"),
                         ("docker", "Docker", "#6ab6f0"), ("git", "Git", "#f08a72"), ("pm2", "PM2", "#cf9be8")])]
    tw, th, gap = 176, 66, 12
    x0 = (W - (6 * tw + 5 * gap)) / 2
    for gi, (gname, items) in enumerate(groups):
        gy = 22 + gi * 112
        b.append(t(x0 + 2, gy + 14, gname.upper(), 11, FAINT, 600, "start", 'letter-spacing="2"'))
        for k, (slug, name, col) in enumerate(items):
            x, y = x0 + k * (tw + gap), gy + 26
            b.append(glass_tile(x, y, tw, th))
            ic = icon(slug, x + 18, y + th / 2 - 13, 26, col) if slug else None
            if ic:
                b.append(ic)
            else:
                b.append(f'<rect x="{x + 16}" y="{y + th / 2 - 14}" width="30" height="28" rx="6" fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-opacity="0.6"/>')
                b.append(t(x + 31, y + th / 2 + 4, "IDA", 10, col, 800, "middle"))
            b.append(t(x + 58, y + th / 2 + 5.5, name, 15 if len(name) < 11 else 13.5, TEXT, 600))
    write("panel-stack.svg", svg(W, H, "\n".join(b), defs))


# ── live data ──────────────────────────────────────────────────────────────
QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:STARGAZERS,direction:DESC}){
  totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{totalCommitContributions totalPullRequestContributions restrictedContributionsCount
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}"""


def fetch():
    if not TOKEN:
        return demo()
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
                                 headers={"Authorization": f"bearer {TOKEN}", "User-Agent": "profile-gen"})
    d = json.load(urllib.request.urlopen(req))["data"]["user"]
    cc = d["contributionsCollection"]
    langs = {}
    for repo in d["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or MUTED])[0] += e["size"]
    return {"followers": d["followers"]["totalCount"], "repos": d["repositories"]["totalCount"],
            "stars": sum(x["stargazerCount"] for x in d["repositories"]["nodes"]),
            "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
            "prs": cc["totalPullRequestContributions"],
            "total": cc["contributionCalendar"]["totalContributions"],
            "weeks": [[x["contributionCount"] for x in w["contributionDays"]] for w in cc["contributionCalendar"]["weeks"]],
            "langs": sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1])[:5]}


def demo():
    r = random.Random(7)
    weeks = [[(r.choice([0, 0, 1, 2, 3, 5, 8]) if r.random() < 0.6 else 0) for _ in range(7)] for _ in range(53)]
    return {"followers": 42, "repos": 24, "stars": 180, "commits": 640, "prs": 31, "total": sum(map(sum, weeks)),
            "weeks": weeks, "langs": [("TypeScript", 40, "#3178c6"), ("Rust", 22, "#dea584"), ("C++", 14, "#f34b7d"),
                                      ("JavaScript", 11, "#f1e05a"), ("Go", 8, "#00ADD8")]}


def stats(d):
    W, H = 1200, 150
    defs, b0 = glass_panel("ss", W, H, "stats")
    b = [b0]
    items = [(d["commits"], "commits"), (d["prs"], "pull requests"), (d["stars"], "stars"),
             (d["repos"], "repos"), (d["followers"], "followers")]
    tw, gap = 112, 10
    for k, (v, lbl) in enumerate(items):
        x = 24 + k * (tw + gap)
        b.append(glass_tile(x, 24, tw, 102))
        b.append(t(x + tw / 2, 76, f"{v:,}", 28, TEXT, 700, "middle", 'letter-spacing="-0.5"'))
        b.append(t(x + tw / 2, 100, lbl, 12.5, MUTED, 500, "middle"))
    lx = 24 + 5 * (tw + gap) + 8
    lw = W - 24 - lx
    b.append(glass_tile(lx, 24, lw, 102))
    b.append(t(lx + 22, 54, "MOST USED", 11, FAINT, 600, "start", 'letter-spacing="2"'))
    tot = sum(x[1] for x in d["langs"]) or 1
    bx, bw = lx + 22, lw - 44
    for name, size, col in d["langs"]:
        w = bw * size / tot
        b.append(f'<rect x="{bx:.1f}" y="66" width="{max(w - 3, 1):.1f}" height="7" rx="3.5" fill="{col}"/>')
        bx += w
    x = lx + 22
    for name, size, col in d["langs"]:
        lbl = f"{name} {100 * size / tot:.0f}%"
        b.append(f'<circle cx="{x + 4}" cy="100" r="3.5" fill="{col}"/>')
        b.append(t(x + 13, 104, lbl, 12.5, SOFT))
        x += 13 + len(lbl) * 6.6 + 16
    write("panel-stats.svg", svg(W, H, "\n".join(b), defs))


def activity(d):
    W, H = 1200, 236
    defs, b0 = glass_panel("ac", W, H, "activity")
    defs += ('<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>')
    weeks = d["weeks"][-53:]
    days = [c for w in weeks for c in w]
    mx = max(days or [1]) or 1
    fills = [("#ffffff", 0.06), ("#f6c177", 0.28), ("#f6c177", 0.5), ("#f6c177", 0.75), ("#ffd9a0", 1)]

    def lvl(c):
        if not c:
            return 0
        q = c / mx
        return 1 if q < 0.25 else 2 if q < 0.5 else 3 if q < 0.75 else 4

    b = [b0, t(32, 44, f"{d['total']:,} contributions in the last year", 16, TEXT, 600)]
    cs, gap = 16, 4.4
    x0 = (W - (53 * cs + 52 * gap)) / 2
    y0 = 66
    glow, cells = [], []
    r = random.Random(3)
    for wi, w in enumerate(weeks):
        for di, c in enumerate(w):
            L = lvl(c)
            x, y = x0 + wi * (cs + gap), y0 + di * (cs + gap)
            col, op = fills[L]
            anim = ""
            if L >= 3 and r.random() < 0.15:
                anim = (f'<animate attributeName="opacity" values="1;1;0.5;1" keyTimes="0;0.9;0.94;1" '
                        f'dur="{r.uniform(8, 15):.1f}s" begin="-{r.uniform(0, 8):.1f}s" repeatCount="indefinite"/>')
            cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="4" fill="{col}" fill-opacity="{op}">{anim}</rect>')
            if L == 4:
                glow.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cs}" height="{cs}" rx="4" fill="{WARM}"/>')
    b.append(f'<g filter="url(#glow)" opacity="0.55">{"".join(glow)}</g>')
    b.extend(cells)
    write("panel-activity.svg", svg(W, H, "\n".join(b), defs))


def main():
    title("section-projects.svg", "Projects")
    title("section-stack.svg", "Stack")
    title("section-activity.svg", "Activity")
    stack()
    d = fetch()
    stats(d)
    activity(d)


if __name__ == "__main__":
    main()
