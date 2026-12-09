#!/usr/bin/env python3
"""
Maruf Ahamed Fardin — GitHub profile README cards.
Design adapted from github.com/lohithadamisetti123.

Every card is a standalone animated SVG (CSS keyframes + SMIL, fonts embedded
as subset WOFF data URIs) so it plays inside GitHub's <img> sandbox.

  python profile/render.py          # render all cards into profile/cards/
  STATIC=1 python profile/render.py # final frame only

With GITHUB_TOKEN set (the Action does this) it pulls the real avatar,
contribution calendar, stats, languages and GitHub achievements.
"""
import base64, io, json, math, os, random, re, urllib.request, datetime as dt
from collections import deque
from pathlib import Path

from fontTools import subset as ftsubset
from fontTools.ttLib import TTFont
from PIL import Image, ImageOps, ImageFilter

USER = "maruf-ahamed-fardin"
NAME = "Maruf Ahamed Fardin"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "cards"
FONTS = ROOT / "fonts"
STATIC = os.environ.get("STATIC") == "1"
OUT.mkdir(exist_ok=True)
ICONS = json.loads((ROOT / "icons.json").read_text())
CACHE = ROOT / "stats_cache.json"

# ─────────── palette: github dark + cobalt blue (#1F6FEB) ───────────
BG, BG2, LINE = "#0D1117", "#161B22", "#30363D"
TEXT, MUTE, DIM, INK = "#F0F6FC", "#8B949E", "#6E7681", "#0D1117"
TANG, BUTTER, SAGE, BLUSH = "#1F6FEB", "#58A6FF", "#79C0FF", "#38BDF8"
HEAT = ["#161B22", "#0E2A4D", "#15488A", "#1F6FEB", "#58A6FF", "#79C0FF"]

FONT_FILES = {
    "b5": ("Brico", "bricolage-grotesque-latin-500-normal.woff", 500, "normal"),
    "b7": ("Brico", "bricolage-grotesque-latin-700-normal.woff", 700, "normal"),
    "b8": ("Brico", "bricolage-grotesque-latin-800-normal.woff", 800, "normal"),
    "mo": ("Frag", "fragment-mono-latin-400-normal.woff", 400, "normal"),
    "se": ("Inst", "instrument-serif-latin-400-normal.woff", 400, "normal"),
    "si": ("Inst", "instrument-serif-latin-400-italic.woff", 400, "italic"),
}
_tt, _faces = {}, {}


def tw(key, s, size, ls=0.0):
    if key not in _tt:
        _tt[key] = TTFont(FONTS / FONT_FILES[key][1])
    f = _tt[key]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap.get(32))][0] for c in s) / upm * size + ls * max(0, len(s) - 1)


def face(key, chars):
    fam, fn, wt, st = FONT_FILES[key]
    chars = "".join(sorted(set(chars + " ")))
    if (key, chars) not in _faces:
        f = TTFont(FONTS / fn)
        o = ftsubset.Options()
        o.flavor, o.layout_features, o.name_IDs, o.notdef_outline = "woff", ["kern", "liga"], [], True
        s = ftsubset.Subsetter(o)
        s.populate(text=chars)
        s.subset(f)
        b = io.BytesIO()
        f.flavor = "woff"
        f.save(b)
        _faces[(key, chars)] = (f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:{st};"
                                f"src:url(data:font/woff;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff')}}")
    return _faces[(key, chars)]


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


BASE_CSS = """
.b{font-family:'Brico',system-ui,sans-serif}.m{font-family:'Frag',ui-monospace,monospace}
.rise{animation:rise .9s cubic-bezier(.16,1,.3,1) both}@keyframes rise{from{opacity:0;transform:translateY(16px)}}
.fade{animation:fade 1s ease both}@keyframes fade{from{opacity:0}}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .7s cubic-bezier(.34,1.56,.64,1) both}@keyframes pop{from{opacity:0;transform:scale(.3)}}
.blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.breathe{animation:breathe 2.4s ease-in-out infinite}@keyframes breathe{50%{opacity:.35}}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1.3s cubic-bezier(.16,1,.3,1) both}@keyframes grow{from{transform:scaleX(0)}}
.shine{animation:shine 6s ease-in-out infinite}@keyframes shine{0%,55%{transform:translateX(-120%)}85%,100%{transform:translateX(220%)}}
"""
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def doc(name, w, h, body, css="", fonts=("b7", "mo"), pad=0, write=True):
    text = "".join(re.findall(r">([^<>]+)<", body)).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    style = "".join(face(k, text) for k in fonts) + BASE_CSS + css + REDUCED + ("*{animation:none!important}" if STATIC else "")
    if pad:  # transparent margin baked in, so side-by-side cards never touch on GitHub
        body, w, h = f'<g transform="translate({pad} {pad})">{body}</g>', w + 2 * pad, h + 2 * pad
    if STATIC:
        body = re.sub(r"<(animate|animateTransform|animateMotion|set)\b[^>]*/>", "", body)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" fill="none"><style>{style}</style>{body}</svg>')
    if write:
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"  {name:<28} {len(svg) / 1024:7.1f} KB")
    return svg


def card(w, h, title=None, sub=None, rx=10, fill=BG):  # 10 svg units ≈ 8px at GitHub's README width
    s = (f'<defs><linearGradient id="topglow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".045"/>'
         f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
         f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="{fill}" stroke="{LINE}"/>'
         f'<rect x="1" y="1" width="{w - 2}" height="80" rx="{rx}" fill="url(#topglow)" opacity=".5"/>')
    if title:
        s += f'<text x="32" y="48" class="b fade" font-weight="700" font-size="21" fill="{TEXT}">{esc(title)}</text>'
    if sub:
        s += f'<text x="{w - 32}" y="47" text-anchor="end" class="m fade" font-size="11.5" letter-spacing="1" fill="{DIM}">{esc(sub)}</text>'
    return s


def _lum(hx):
    hx = hx.lstrip("#")
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return .2126 * r + .7152 * g + .0722 * b


def shade(hx, f):
    """f<1 darkens, f>1 lightens toward white"""
    hx = hx.lstrip("#")
    c = [int(hx[i:i + 2], 16) for i in (0, 2, 4)]
    c = [min(255, int(v * f)) if f <= 1 else int(v + (255 - v) * (f - 1)) for v in c]
    return "#" + "".join(f"{v:02X}" for v in c)


def icon(slug, x, y, size, color=None):
    ic = ICONS[slug]
    col = color or "#" + ic["hex"]
    if _lum(col) < 0.18:
        col = TEXT
    return f'<g transform="translate({x} {y}) scale({size / 24:.4f})"><path d="{ic["d"]}" fill="{col}"/></g>'


def star(cx, cy, r, fill, n=5, inner=.45):
    pts = []
    for k in range(2 * n):
        a = math.pi * k / n - math.pi / 2
        rr = r if k % 2 == 0 else r * inner
        pts.append(f"{cx + rr * math.cos(a):.1f} {cy + rr * math.sin(a):.1f}")
    return f'<path d="M{"L".join(pts)}Z" fill="{fill}"/>'


def poly(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"


# ─────────── data ───────────
def gql(q, v):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not tok:
        raise RuntimeError("no token")
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": v}).encode(),
                                 headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "profile-render"})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def load_stats():
    q = """query($u:String!){user(login:$u){createdAt followers{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
      pullRequests{totalCount} issues{totalCount}
      repositories(ownerAffiliations:OWNER,first:100,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
        nodes{stargazerCount languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    try:
        u = gql(q, {"u": USER})["user"]
        cc = u["contributionsCollection"]
        days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
        langs = {}
        for n in u["repositories"]["nodes"]:
            for e in n["languages"]["edges"]:
                k = e["node"]["name"]
                langs.setdefault(k, [0, e["node"]["color"] or "#888888"])
                langs[k][0] += e["size"]
        print("  stats: live GraphQL")
        return dict(days=days, total=cc["contributionCalendar"]["totalContributions"],
                    commits=cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
                    prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"],
                    repos=u["repositories"]["totalCount"], stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
                    followers=u["followers"]["totalCount"], contributed=u["repositoriesContributedTo"]["totalCount"],
                    years=max(1, (dt.date.today() - dt.date.fromisoformat(u["createdAt"][:10])).days // 365),
                    langs=sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1]), sample=False)
    except Exception as e:
        print(f"  stats: GraphQL unavailable ({type(e).__name__}) — trying public API")
    try:
        out = load_public()
        CACHE.write_text(json.dumps(out), encoding="utf-8")
        return out
    except Exception as e:
        if CACHE.exists():
            print(f"  stats: cached ({type(e).__name__})")
            out = json.loads(CACHE.read_text(encoding="utf-8"))
            out["days"] = [tuple(d) for d in out["days"]]
            out["langs"] = [tuple(l) for l in out["langs"]]
            return out
        print(f"  stats: SAMPLE ({type(e).__name__}) — set GITHUB_TOKEN for real data")
        rnd = random.Random(5)
        today = dt.date.today()
        days = []
        for k in range(370, -1, -1):
            d = today - dt.timedelta(days=k)
            p = .55 + .3 * math.sin(k / 38) + (.12 if d.weekday() < 5 else -.25)
            days.append((d.isoformat(), (rnd.randint(1, 5) + (rnd.randint(0, 16) if rnd.random() < .22 else 0)) if rnd.random() < p else 0))
        tot = sum(c for _, c in days[-365:])
        langs = [("Java", 9e5, "#b07219"), ("Python", 7e5, "#3572A5"), ("JavaScript", 6e5, "#f1e05a"), ("TypeScript", 3e5, "#3178c6"),
                 ("Solidity", 2e5, "#AA6746"), ("Go", 1e5, "#00ADD8"), ("HTML", 9e4, "#e34c26")]
        return dict(days=days, total=tot, commits=int(tot * .82), prs=64, issues=21, repos=71, stars=58, followers=120,
                    contributed=12, years=2, langs=langs, sample=True)


def _get(url, js=True):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 profile-render", "Accept": "application/vnd.github+json"})
    raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    return json.loads(raw) if js else raw


def load_public():
    """No token needed: public REST API + the public contributions calendar page."""
    u = _get(f"https://api.github.com/users/{USER}")
    rp = [r for r in _get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]
    html = _get(f"https://github.com/users/{USER}/contributions", js=False)
    ids = dict(re.findall(r'data-date="([0-9-]+)" id="(contribution-day-component-[0-9-]+)"', html))
    tips = {m.group(1): m.group(2) for m in re.finditer(r'for="(contribution-day-component-[0-9-]+)"[^>]*>([^<]*)', html)}
    days = []
    for d in sorted(ids):
        m = re.match(r"\s*(\d+) contribution", tips.get(ids[d], ""))
        days.append((d, int(m.group(1)) if m else 0))
    if len(days) < 300:
        raise RuntimeError("calendar not parsed")
    colors = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#663399", "Python": "#3572A5",
              "SCSS": "#c6538c", "Rust": "#dea584", "Swift": "#F05138", "PowerShell": "#012456", "Shell": "#89e051", "Dockerfile": "#384d54", "PLpgSQL": "#336790", "Jupyter Notebook": "#DA5B0B"}
    langs = {}
    for r in rp:
        try:
            for k, v in _get(r["languages_url"]).items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            if r["language"]:
                langs[r["language"]] = langs.get(r["language"], 0) + max(r["size"], 1) * 1000
    cnt = lambda q: _get(f"https://api.github.com/search/issues?q={q}+author:{USER}&per_page=1")["total_count"]
    try:
        prs, issues = cnt("type:pr"), cnt("type:issue")
    except Exception:
        prs, issues = 0, 0
    try:
        commits = _get(f"https://api.github.com/search/commits?q=author:{USER}&per_page=1")["total_count"]
    except Exception:
        commits = sum(c for _, c in days)
    total = sum(c for _, c in days[-365:])
    print("  stats: live public API")
    return dict(days=days, total=total, commits=commits, prs=prs, issues=issues, repos=len(rp),
                stars=sum(r["stargazers_count"] for r in rp), followers=u["followers"], contributed=0,
                years=max(1, (dt.date.today() - dt.date.fromisoformat(u["created_at"][:10])).days // 365),
                langs=sorted(((k, v, colors.get(k, "#888888")) for k, v in langs.items()), key=lambda x: -x[1]),
                live=sum(1 for r in rp if r.get("homepage")), sample=False)


ACH_NAMES = {"pull-shark": "Pull Shark", "yolo": "YOLO", "quickdraw": "Quickdraw", "pair-extraordinaire": "Pair Extraordinaire",
             "starstruck": "Starstruck", "galaxy-brain": "Galaxy Brain", "arctic-code-vault-contributor": "Arctic Code Vault",
             "public-sponsor": "Public Sponsor", "heart-on-your-sleeve": "Heart On Your Sleeve", "open-sourcerer": "Open Sourcerer"}


def load_achievements():
    ach_dir = ROOT / "achievements"
    ach_dir.mkdir(exist_ok=True)
    try:
        req = urllib.request.Request(f"https://github.com/{USER}?tab=achievements", headers={"User-Agent": "Mozilla/5.0 profile-render"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        found = []
        for m in re.finditer(r'achievement=([a-z0-9-]+)&amp;tab=achievements[^>]*>(.*?)</a>', html, re.S):
            slug, inner = m.group(1), m.group(2)
            if slug in [f[0] for f in found]:
                continue
            tier = re.search(r'>\s*x(\d+)\s*<', inner)
            img = re.search(r'src="([^"]+)"', inner)
            if img:
                try:
                    raw = urllib.request.urlopen(img.group(1), timeout=15).read()
                    im = Image.open(io.BytesIO(raw)).convert("RGBA").resize((96, 96), Image.LANCZOS)
                    im.save(ach_dir / f"{slug}.png", "PNG", optimize=True)
                except Exception:
                    pass
            found.append((slug, int(tier.group(1)) if tier else 1))
        if not found:
            raise RuntimeError("none parsed")
        print(f"  achievements: live ({len(found)})")
        return found, False
    except Exception as e:
        print(f"  achievements: cached ({type(e).__name__})")
        return [("pair-extraordinaire", 3), ("pull-shark", 3), ("galaxy-brain", 1), ("quickdraw", 1), ("yolo", 1)], False


def _tint_avatar_bg(im):
    """Replace smooth neutral-gray studio backdrop with a radial theme-blue glow."""
    w, h = im.size
    px = im.load()
    mask = Image.new("L", (w, h), 0)
    mpx = mask.load()
    q = deque()
    seeds = ([(x, 0) for x in range(w)]
             + [(0, y) for y in range(int(h * .75))]
             + [(w - 1, y) for y in range(int(h * .75))])
    for sx, sy in seeds:
        r, g, b = px[sx, sy]
        if max(r, g, b) - min(r, g, b) <= 12 and 28 <= (r + g + b) / 3 <= 95:
            mpx[sx, sy] = 255
            q.append((sx, sy))
    while q:
        x, y = q.popleft()
        l0 = sum(px[x, y]) / 3
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and mpx[nx, ny] == 0:
                r, g, b = px[nx, ny]
                l = (r + g + b) / 3
                if max(r, g, b) - min(r, g, b) <= 13 and 26 <= l <= 98 and abs(l - l0) <= 5.5:
                    mpx[nx, ny] = 255
                    q.append((nx, ny))
    soft = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2.2))
    spx = soft.load()
    bg_c = tuple(int(BG.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    ac_c = tuple(int(TANG.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    pk = tuple(min(255, int(bg_c[i] + (ac_c[i] - bg_c[i]) * .95)) for i in range(3))
    out = im.copy()
    opx = out.load()
    cx, cy, maxd = w * .5, h * .42, w * .55
    for y in range(h):
        for x in range(w):
            a = spx[x, y] / 255.0
            if a > 0:
                d = min(1.0, math.hypot(x - cx, y - cy) / maxd)
                gp = (1.0 - d) ** 1.45
                br, bg_, bb = (int(bg_c[i] + (pk[i] - bg_c[i]) * gp) for i in range(3))
                r, g, b = px[x, y]
                opx[x, y] = (int(r * (1 - a) + br * a), int(g * (1 - a) + bg_ * a), int(b * (1 - a) + bb * a))
    return out


def load_avatar():
    try:
        im = Image.open(ROOT / "portrait.jpg").convert("RGB")
        print("  avatar: portrait.jpg")
        live = True
    except Exception:
        im = None
    try:
        if im is not None:
            raise StopIteration
        req = urllib.request.Request(f"https://avatars.githubusercontent.com/{USER}?size=520", headers={"User-Agent": "profile-render"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=15).read())).convert("RGB")
        print("  avatar: live")
        live = True
    except StopIteration:
        pass
    except Exception as e:
        im = Image.open(ROOT / "portrait_fallback.png").convert("RGB")
        im = im.resize((im.width * 4, im.width * 4), Image.LANCZOS).filter(ImageFilter.SMOOTH_MORE)
        print(f"  avatar: fallback ({type(e).__name__})")
        live = False
    s = min(im.size)
    im = ImageOps.fit(im, (s, s)).resize((440, 440), Image.LANCZOS)
    im = _tint_avatar_bg(im)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=86, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode(), im, live


def streaks(days):
    longest = run = 0
    ls = le = start = None
    for d, c in days:
        if c:
            run += 1
            start = start or d
            if run > longest:
                longest, ls, le = run, start, d
        else:
            run, start = 0, None
    cur, cs, ce = 0, None, None
    for i, (d, c) in enumerate(reversed(days)):
        if c == 0 and i == 0:
            continue
        if c == 0:
            break
        cur += 1
        cs = d
        ce = ce or d
    return cur, cs, ce, longest, ls, le


def fmt(d):
    return dt.date.fromisoformat(d).strftime("%b %d") if d else "—"


# ─────────── 01 · HEADER: photo that assembles itself from pixel tiles ───────────
def header(st):
    W, H = 1280, 560
    src, im, live = load_avatar()
    cx, cy, R = 300, 288, 150
    D = 14  # seconds per assemble → hold → dissolve loop
    # mosaic tiles sampled from the photo
    N = 24
    cell = 2 * R / N
    small = im.resize((N, N), Image.BOX)
    rnd = random.Random(9)
    tiles = ""
    for j in range(N):
        for i in range(N):
            x, y = cx - R + i * cell, cy - R + j * cell
            if math.hypot(x + cell / 2 - cx, y + cell / 2 - cy) > R - 1:
                continue
            r, g, b = small.getpixel((i, j))
            d = math.hypot(x + cell / 2 - cx, y + cell / 2 - cy) / R
            ang = math.atan2(y - cy, x - cx) + rnd.uniform(-.6, .6)
            dist = rnd.uniform(160, 420)
            tiles += (f'<rect class="px" x="{x + .7:.1f}" y="{y + .7:.1f}" width="{cell - 1.4:.1f}" height="{cell - 1.4:.1f}" rx="2" '
                      f'fill="#{r:02X}{g:02X}{b:02X}" style="--dx:{dist * math.cos(ang):.0f}px;--dy:{dist * math.sin(ang):.0f}px;'
                      f'--r:{rnd.uniform(-220, 220):.0f}deg;animation-delay:{d * .3 + rnd.uniform(0, .12):.2f}s"/>')
    days = st["days"][-364:]
    weeks = [sum(c for _, c in days[k * 7:(k + 1) * 7]) for k in range(52)]
    mx = max(weeks) or 1
    halo = ""
    for k, v in enumerate(weeks):
        a = -90 + k * 360 / 52
        lvl = 0 if v == 0 else min(5, 1 + int(v / mx * 4.999))
        halo += (f'<g transform="rotate({a:.2f} {cx} {cy})"><rect class="bar" x="{cx + R + 20}" y="{cy - 4}" width="{8 + 30 * v / mx:.1f}" height="8" rx="3" '
                 f'fill="{HEAT[lvl] if lvl else "#2A2D32"}" style="animation-delay:{.6 + k * .02:.2f}s"/></g>')
    orbit_icons = ["react", "nextdotjs", "nodedotjs", "typescript", "mongodb", "tailwindcss", "docker", "claude"]
    RO = R + 82
    orb = ""
    for k, slug in enumerate(orbit_icons):
        a = math.radians(-90 + k * 360 / len(orbit_icons) + 22)
        x, y = cx + RO * math.cos(a), cy + RO * math.sin(a)
        orb += (f'<g transform="translate({x:.1f} {y:.1f})"><g><animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="60s" repeatCount="indefinite"/>'
                f'<circle r="23" fill="{BG2}" stroke="{LINE}"/>{icon(slug, -11, -11, 22)}</g></g>')
    sx, sy = cx + R * .72, cy + R * .72
    portrait = (
        f'<defs><clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>'
        f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{TANG}"/><stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{TANG}" stop-opacity=".28"/><stop offset="1" stop-color="{TANG}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".9" stop-color="{BUTTER}" stop-opacity=".25"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity=".8"/></linearGradient></defs>'
        f'<circle cx="{cx}" cy="{cy}" r="{R + 120}" fill="url(#glow)"/>'
        f'<g><animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="60s" repeatCount="indefinite"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{RO}" stroke="{LINE}" stroke-dasharray="2 7"/>{orb}</g>'
        f'{halo}'
        f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{BG2}"/>'
        f'<g class="photo"><image href="{src}" xlink:href="{src}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" clip-path="url(#pc)" preserveAspectRatio="xMidYMid slice"/>'
        f'<g clip-path="url(#pc)"><rect class="scan" x="{cx - R}" y="{cy - R - 60}" width="{2 * R}" height="60" fill="url(#scan)"/></g></g>'
        f'{tiles}'
        f'<circle cx="{cx}" cy="{cy}" r="{R + 7}" stroke="url(#ring)" stroke-width="4" class="ringspin" stroke-dasharray="{2 * math.pi * (R + 7) * .78:.0f} {2 * math.pi * (R + 7) * .22:.0f}" stroke-linecap="round"/>'
        f'<g class="pop" style="animation-delay:1.4s"><circle cx="{sx:.0f}" cy="{sy:.0f}" r="26" fill="{BG2}" stroke="{BG}" stroke-width="4"/>'
        f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="12" stroke="{TANG}" stroke-width="3"/><circle cx="{sx:.0f}" cy="{sy:.0f}" r="4" fill="{TANG}" class="breathe"/></g>'
    )
    x0 = 610
    NAME_FS = 70 if tw("b8", NAME, 70, -2.5) < W - 60 - x0 else 58
    roles = ["Full Stack Web Developer", "React · Next.js · Node.js", "Building AI-powered products", "Shipping at Selorax"]
    TD, n = 14, len(roles)
    per = 100 / n
    typing, css_type = "", ""
    for k, r in enumerate(roles):
        wpx = tw("mo", r, 22) + 4
        a0, a1 = k * per, (k + 1) * per
        t_in, t_out = a0 + per * .38, a0 + per * .97
        typing += (f'<g class="ty{k}"><clipPath id="tc{k}"><rect class="tw{k}" x="{x0}" y="236" width="{wpx:.0f}" height="36"/></clipPath>'
                   f'<text x="{x0}" y="262" class="m" font-size="22" fill="{BUTTER}" clip-path="url(#tc{k})">{esc(r)}</text>'
                   f'<rect class="cu{k}" x="{x0}" y="240" width="11" height="27" fill="{TANG}"/></g>')
        steps_w = "".join(f"{a0 + (t_in - a0) * j / len(r):.2f}%{{width:{tw('mo', r[:j], 22):.0f}px}}" for j in range(len(r) + 1))
        steps_x = "".join(f"{a0 + (t_in - a0) * j / len(r):.2f}%{{transform:translateX({tw('mo', r[:j], 22) + 2:.0f}px)}}" for j in range(len(r) + 1))
        css_type += (f".ty{k}{{opacity:0;animation:ty{k} {TD}s linear infinite}}@keyframes ty{k}{{0%{{opacity:0}}{max(0, a0 - .01):.2f}%{{opacity:0}}{a0:.2f}%,{a1 - .01:.2f}%{{opacity:1}}{a1:.2f}%,100%{{opacity:0}}}}"
                     f".tw{k}{{animation:tw{k} {TD}s steps(1) infinite}}@keyframes tw{k}{{0%{{width:0}}{steps_w}{t_out:.2f}%{{width:0}}}}"
                     f".cu{k}{{animation:cu{k} {TD}s steps(1) infinite}}@keyframes cu{k}{{0%{{transform:translateX(0)}}{steps_x}{t_out:.2f}%{{transform:translateX(0)}}}}")
    right = (f'<text x="{x0}" y="132" class="m rise" font-size="15" fill="{MUTE}">~/github <tspan fill="{SAGE}">$</tspan> whoami</text>'
             f'<text x="{x0 - 3}" y="212" class="b rise" font-weight="800" font-size="{NAME_FS}" letter-spacing="-2.5" fill="{TEXT}" style="animation-delay:.15s">{NAME}</text>'
             + typing)
    chips = [("pin", "Dhaka, Bangladesh"), ("cap", "Full Stack Web Developer @ Selorax"), ("bolt", "Learning: System Design · Docker · AI-powered Dev")]
    y = 322
    for k, (ic, t) in enumerate(chips):
        if ic == "pin":
            g = f'<path d="M{x0 + 9} {y - 15}a6 6 0 0 1 6 6c0 5-6 11-6 11s-6-6-6-11a6 6 0 0 1 6-6z" stroke="{TANG}" stroke-width="1.8"/><circle cx="{x0 + 9}" cy="{y - 9}" r="2" fill="{TANG}"/>'
        elif ic == "cap":
            g = f'<path d="M{x0} {y - 9}l9 -5l9 5l-9 5z" stroke="{BUTTER}" stroke-width="1.8" stroke-linejoin="round"/><path d="M{x0 + 4} {y - 6}v5c3 2 7 2 10 0v-5" stroke="{BUTTER}" stroke-width="1.8"/>'
        else:
            g = f'<path d="M{x0 + 11} {y - 16}l-7 9h5l-2 8l7 -10h-5z" fill="{SAGE}"/>'
        right += f'<g class="rise" style="animation-delay:{.4 + k * .08:.2f}s">{g}<text x="{x0 + 30}" y="{y}" class="b" font-weight="500" font-size="17" fill="{MUTE}">{esc(t)}</text></g>'
        y += 34
    right += f'<rect x="{x0}" y="420" width="{W - 60 - x0}" height="1" fill="{LINE}"/>'
    x = x0
    for k, (v, lab) in enumerate([(st["followers"], "followers"), (st["stars"], "stars"), (st["repos"], "repositories"), (st["total"], "contributions / yr")]):
        right += (f'<g class="rise" style="animation-delay:{.7 + k * .08:.2f}s"><text x="{x}" y="472" class="b" font-weight="800" font-size="34" letter-spacing="-1" fill="{TEXT}">{v:,}</text>'
                  f'<text x="{x}" y="496" class="m" font-size="12" fill="{DIM}">{lab}</text></g>')
        x += max(tw("b8", f"{v:,}", 34, -1), tw("mo", lab, 12)) + 44
    css = (css_type +
           ".bar{transform-box:fill-box;transform-origin:left center;animation:bar 1s cubic-bezier(.34,1.56,.64,1) both}@keyframes bar{from{transform:scaleX(0)}}"
           f".px{{opacity:0;transform-box:fill-box;transform-origin:center;animation:px {D}s cubic-bezier(.2,.8,.2,1) infinite}}"
           "@keyframes px{0%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.2)}"
           "1.5%{opacity:1}7%{opacity:1;transform:none}10%{opacity:1;transform:none}14%,88%{opacity:0;transform:none}"
           "91%{opacity:1;transform:none}94%{opacity:1;transform:scale(1.15)}100%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.2)}}"
           f".photo{{animation:photo {D}s ease infinite}}@keyframes photo{{0%,7%{{opacity:0}}12%,89%{{opacity:1}}92%,100%{{opacity:0}}}}"
           f".scan{{animation:scan {D}s linear infinite}}@keyframes scan{{0%,13%{{transform:translateY(0);opacity:0}}14%{{opacity:1}}26%{{transform:translateY({2 * R + 60}px);opacity:1}}27%,100%{{opacity:0}}}}"
           f".ringspin{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:rs 9s linear infinite}}@keyframes rs{{to{{transform:rotate(360deg)}}}}")
    body = card(W, H) + portrait + right
    if not live:
        body += f'<text x="{W - 32}" y="{H - 22}" text-anchor="end" class="m" font-size="9" fill="{DIM}">preview avatar — the GitHub Action embeds your real photo</text>'
    doc("01-header.svg", W, H, body, css, fonts=("b5", "b8", "mo"))
    return src


# ─────────── 02 · ABOUT as a live chat (minimal glass bubbles over a dotted, softly lit backdrop) ───────────
def about(avatar_src):
    W, H = 1280, 716
    msgs = [
        ("in", "Hey! Quick intro?"),
        ("out", "Hi, I’m Fardin — a Full Stack Web Developer at Selorax, based in Dhaka."),
        ("in", "What do you build?"),
        ("out", "Practical, reliable web apps — from responsive UI and reusable components to REST APIs, auth and databases."),
        ("in", "Tech you reach for?"),
        ("out", "React · Next.js · TypeScript · Node.js · Express · MongoDB · Tailwind"),
        ("in", "And right now?"),
        ("out", "Exploring system design, backend architecture, AI-powered development & Docker. Open to collabs!"),
    ]
    D = 22
    COOL = "#86A4C2"  # the slate blue of the portrait backdrop

    def bubble(x, y, w, h, out, r=17, sm=5):
        tl, tr, br, bl = r, r, (sm if out else r), (r if out else sm)
        return (f"M{x + tl:.1f} {y}H{x + w - tr:.1f}A{tr} {tr} 0 0 1 {x + w:.1f} {y + tr}V{y + h - br}A{br} {br} 0 0 1 {x + w - br:.1f} {y + h}"
                f"H{x + bl:.1f}A{bl} {bl} 0 0 1 {x:.1f} {y + h - bl}V{y + tl}A{tl} {tl} 0 0 1 {x + tl:.1f} {y}Z")

    body = card(W, H)
    # backdrop: minimal dark canvas, sparse micro-stars, and a whisper-quiet serif "about" watermark
    rnd = random.Random(42)
    dust = "".join(
        f'<circle cx="{rnd.uniform(28, W - 28):.0f}" cy="{rnd.uniform(96, H - 68):.0f}" '
        f'r="{rnd.choice([.7, .9, 1.1]):.1f}" fill="{TEXT}" '
        f'opacity="{rnd.uniform(.07, .20):.2f}" class="breathe" '
        f'style="animation-delay:{-rnd.uniform(0, 3):.1f}s;animation-duration:{rnd.uniform(3.5, 6.5):.1f}s"/>'
        for _ in range(32)
    )
    body += (f'<defs><clipPath id="cv"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10"/></clipPath>'
             f'<radialGradient id="vig" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="#fff" stop-opacity=".025"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
             f'</defs>'
             f'<g clip-path="url(#cv)">'
             f'<rect x="0" y="78" width="{W}" height="{H - 78}" fill="url(#vig)"/>'
             f'{dust}'
             f'<text x="{W // 2}" y="412" text-anchor="middle" class="s" font-style="italic" font-size="180" letter-spacing="-4" fill="{TEXT}" fill-opacity=".028">About</text>'
             f'</g>')
    # header
    body += (f'<path d="M1 77V11A10 10 0 0 1 11 1H{W - 11}A10 10 0 0 1 {W - 1} 11V77Z" fill="{BG2}" fill-opacity=".92"/><rect x="0" y="77" width="{W}" height="1" fill="{LINE}"/>'
             f'<circle cx="58" cy="39" r="25" stroke="{LINE}" stroke-width="1.5"/>'
             f'<clipPath id="av"><circle cx="58" cy="39" r="21"/></clipPath><image href="{avatar_src}" xlink:href="{avatar_src}" x="37" y="18" width="42" height="42" clip-path="url(#av)"/>'
             f'<circle cx="76" cy="57" r="6" fill="{SAGE}" stroke="{BG2}" stroke-width="3"/><circle cx="76" cy="57" r="6" stroke="{SAGE}" class="ping"/>'
             f'<text x="98" y="36" class="b" font-weight="700" font-size="18" fill="{TEXT}">{NAME}</text>'
             f'<text x="98" y="57" class="m" font-size="12" fill="{SAGE}">online · usually replies in a commit</text>'
             f'<text x="{W - 76}" y="44" text-anchor="end" class="m" font-size="12" letter-spacing="1.4" fill="{DIM}">ABOUT ME</text>'
             + "".join(f'<circle cx="{W - 56 + i * 9}" cy="40" r="2.2" fill="{MUTE}"/>' for i in range(3)))
    css = ""
    y = 108
    t = .6
    last_out = max(k for k, m in enumerate(msgs) if m[0] == "out")
    for k, (side, txt) in enumerate(msgs):
        maxw = 640
        lines, cur = [], ""
        for wd in txt.split():
            if tw("b5", (cur + " " + wd).strip(), 17) > maxw:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        bw = max(tw("b5", l, 17) for l in lines) + 38
        bh = 22 * len(lines) + 22
        out = side == "out"
        bx = W - 40 - bw if out else 40
        fill, stroke = (TEXT, "none") if out else ("#1C2128", "none")
        txts = "".join(f'<text x="{bx + 19:.0f}" y="{y + 27 + i * 22}" class="b" font-weight="500" font-size="17" fill="{INK if out else TEXT}">{esc(l)}</text>' for i, l in enumerate(lines))
        extra = ""
        if k == last_out:  # "seen" ticks under the final reply
            tx = bx + bw - 24
            extra = (f'<path d="M{tx:.0f} {y + bh + 12}l3 3l6 -7M{tx + 6:.0f} {y + bh + 12}l3 3l6 -7" stroke="{MUTE}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
                     f'<text x="{tx - 8:.0f}" y="{y + bh + 16}" text-anchor="end" class="m" font-size="10.5" fill="{DIM}">seen</text>')
        p_dots, p_show = (t - .9) / D * 100, t / D * 100
        dx0 = W - 40 - 66 if out else 40
        dots = "".join(f'<circle cx="{dx0 + 21 + i * 12}" cy="{y + 20}" r="3.4" fill="{INK if out else MUTE}" class="dj" style="animation-delay:{i * .15:.2f}s"/>' for i in range(3))
        body += (f'<g class="d{k}"><path d="{bubble(dx0, y, 66, 40, out)}" fill="{fill}" stroke="{stroke}"/>{dots}</g>'
                 f'<g class="m{k}"><path d="{bubble(bx, y, bw, bh, out)}" fill="{fill}" stroke="{stroke}"/>{txts}{extra}</g>')
        css += (f".d{k}{{opacity:0;animation:d{k} {D}s infinite}}@keyframes d{k}{{0%,{p_dots:.2f}%{{opacity:0}}{p_dots + .5:.2f}%,{p_show - .3:.2f}%{{opacity:1}}{p_show:.2f}%,100%{{opacity:0}}}}"
                f".m{k}{{opacity:0;transform-box:fill-box;transform-origin:{'right' if out else 'left'} bottom;animation:m{k} {D}s cubic-bezier(.34,1.56,.64,1) infinite}}"
                f"@keyframes m{k}{{0%,{p_show:.2f}%{{opacity:0;transform:scale(.6) translateY(10px)}}{p_show + 2.5:.2f}%,93%{{opacity:1;transform:none}}97%,100%{{opacity:0;transform:none}}}}")
        y += bh + 14
        t += 1.1 + len(txt) * .025
    # composer
    cy_ = H - 40
    hint = "Say hi — marufahamedfardin20@gmail.com"
    body += (f'<rect x="32.5" y="{cy_ - 22}" width="{W - 65}" height="44" rx="22" fill="{BG2}" stroke="{LINE}"/>'
             f'<path d="M56 {cy_ - 6}v12M50 {cy_}h12" stroke="{MUTE}" stroke-width="1.8" stroke-linecap="round"/>'
             f'<text x="80" y="{cy_ + 4.5}" class="m" font-size="13" fill="{MUTE}">{esc(hint)}</text>'
             f'<rect x="{84 + tw("mo", hint, 13):.0f}" y="{cy_ - 8}" width="2" height="16" fill="{TEXT}" class="blink"/>'
             f'<circle cx="{W - 55}" cy="{cy_}" r="15" fill="{TANG}"/>'
             f'<path d="M{W - 61} {cy_}h11M{W - 54} {cy_ - 5}l5 5l-5 5" stroke="{INK}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" class="nudgex"/>')
    css += (".dj{animation:dj .9s ease-in-out infinite}@keyframes dj{50%{transform:translateY(-4px);opacity:.4}}"
            ".drift{animation:drift 14s ease-in-out infinite}@keyframes drift{50%{transform:translate(-40px,-24px)}}"
            ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2.2s ease-out infinite}@keyframes ping{from{transform:scale(1);opacity:.9}to{transform:scale(2.6);opacity:0}}"
            ".nudgex{animation:nx 1.8s ease-in-out infinite}@keyframes nx{50%{transform:translateX(3px)}}"
            ".s{font-family:'Inst',Georgia,serif}")
    if STATIC:
        css += "".join(f".m{k}{{opacity:1}}" for k in range(len(msgs)))
    doc("02-about.svg", W, H, body, css, fonts=("b5", "b7", "mo", "si"))


# ─────────── 03 · THE TOOLKIT: a rotating 3D constellation of skills ───────────
TOOLKIT = [
    ("Languages", TANG, ["JavaScript", "TypeScript", "Python", "HTML", "CSS"]),
    ("Frontend", BUTTER, ["React", "Next.js", "Redux", "Tailwind", "Bootstrap", "Vite"]),
    ("Backend", SAGE, ["Node.js", "Express", "FastAPI", "REST APIs", "Auth"]),
    ("Data", BLUSH, ["MongoDB", "MySQL", "PostgreSQL", "Prisma", "Firebase"]),
    ("Tools", "#A5B4FC", ["Git", "GitHub", "Docker", "Vercel", "Figma", "VS Code"]),
    ("AI & More", "#67E8F9", ["Claude", "Gemini", "Ollama", "Three.js", "Tauri"]),
]

TOOL_COLORS = {
    "JavaScript": "#F7DF1E", "TypeScript": "#4C9AFF", "Python": "#4B9CD3", "HTML": "#E34F26", "CSS": "#9B6DFF",
    "React": "#61DAFB", "Next.js": "#FFFFFF", "Redux": "#9D78E8", "Tailwind": "#38BDF8", "Bootstrap": "#A77BF3", "Vite": "#BD34FE",
    "Node.js": "#68C154", "Express": "#E2E8F0", "FastAPI": "#10B981", "REST APIs": "#38BDF8", "Auth": "#FBBF24",
    "MongoDB": "#47A248", "MySQL": "#F29111", "PostgreSQL": "#60A5FA", "Prisma": "#818CF8", "Firebase": "#FFCA28",
    "Git": "#F05032", "GitHub": "#F0F6FC", "Docker": "#2496ED", "Vercel": "#FFFFFF", "Figma": "#FF7262", "VS Code": "#0098FF",
    "Claude": "#D97757", "Gemini": "#A78BFA", "Ollama": "#F8FAFC", "Three.js": "#E2E8F0", "Tauri": "#24C8DB",
}


def stack(lock=None):
    """lock=None: animated card for the README (categories light up in turn).
    lock="live": same drawing, but the state is driven by a class on the <svg> root — used by toolkit.html, where rows are clickable."""
    live = lock == "live"
    W, H = 1280, 640
    S, DUR, HL = 48, 72, 18  # keyframe steps, seconds per turn, seconds per highlight cycle
    cx, cy, R, F = 885, 338, 232, 950
    tilt = math.radians(15)

    def proj(p, a):
        x, y, z = p
        x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
        y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
        k = F / (F + z)
        return cx + x * k, cy + y * k, z

    rnd = random.Random(21)
    nodes = [(lab, c) for c, (_, _, items) in enumerate(TOOLKIT) for lab in items]
    rnd.shuffle(nodes)
    n = len(nodes)
    pts = []
    for i in range(n):  # fibonacci sphere, slightly uneven radius so it reads as a constellation
        yy = 1 - 2 * (i + .5) / n
        rr = math.sqrt(1 - yy * yy)
        th = i * math.pi * (3 - math.sqrt(5))
        f = R * rnd.uniform(.8, 1.0)
        pts.append((f * rr * math.cos(th), f * yy * .92, f * rr * math.sin(th)))
    edges = set()
    for i in range(n):
        near = sorted(range(n), key=lambda j: math.dist(pts[i], pts[j]))[1:3]
        for j in near:
            edges.add((min(i, j), max(i, j)))
    ang = [2 * math.pi * s / S for s in range(S + 1)]
    anim = lambda attr, vals, dur: f'<animate attributeName="{attr}" values="{";".join(vals)}" dur="{dur}s" repeatCount="indefinite"/>'

    def line(p, q, fn, dur, stroke, op, wd, cls=""):
        P = [(fn(p, a), fn(q, a)) for a in ang]
        (a0, b0) = P[0]
        return (f'<line x1="{a0[0]:.1f}" y1="{a0[1]:.1f}" x2="{b0[0]:.1f}" y2="{b0[1]:.1f}" stroke="{stroke}" stroke-opacity="{op}" stroke-width="{wd}" stroke-linecap="round" class="{cls}">'
                + anim("x1", [f"{a[0]:.1f}" for a, _ in P], dur) + anim("y1", [f"{a[1]:.1f}" for a, _ in P], dur)
                + anim("x2", [f"{b[0]:.1f}" for _, b in P], dur) + anim("y2", [f"{b[1]:.1f}" for _, b in P], dur) + "</line>")

    defs = "<defs>" + "".join(
        f'<radialGradient id="cg{c}"><stop offset="0" stop-color="{col}" stop-opacity="1"/><stop offset=".3" stop-color="{col}" stop-opacity=".6"/>'
        f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>' for c, (_, col, _) in enumerate(TOOLKIT))
    defs += "".join(
        f'<radialGradient id="ng{i}"><stop offset="0" stop-color="{tcol}" stop-opacity="1"/><stop offset=".3" stop-color="{tcol}" stop-opacity=".6"/>'
        f'<stop offset="1" stop-color="{tcol}" stop-opacity="0"/></radialGradient>'
        for i, (lab, c) in enumerate(nodes) for tcol in [TOOL_COLORS.get(lab, TOOLKIT[c][1])])
    defs += (f'<radialGradient id="fog" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
             f'<radialGradient id="core" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#162B4D"/><stop offset="1" stop-color="{BG}"/></radialGradient>'
             f'<radialGradient id="aura"><stop offset="0" stop-color="{TANG}" stop-opacity=".30"/><stop offset=".5" stop-color="{BUTTER}" stop-opacity=".08"/><stop offset="1" stop-color="{TANG}" stop-opacity="0"/></radialGradient>'
             f'<linearGradient id="ttl" x1="0" x2="1"><stop offset="0" stop-color="{TANG}"/><stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient></defs>')

    body = card(W, H, None, "CLICK A CATEGORY · OR A STAR" if live else f"{n} TOOLS · CLICK FOR INTERACTIVE") + defs
    # backdrop: fog + twinkling dust
    body += f'<ellipse cx="{cx}" cy="{H - 60}" rx="460" ry="110" fill="url(#fog)"/><ellipse cx="{cx - 200}" cy="{H - 30}" rx="380" ry="70" fill="url(#fog)"/>'
    for _ in range(70):
        body += (f'<circle cx="{rnd.uniform(520, W - 30):.0f}" cy="{rnd.uniform(30, H - 30):.0f}" r="{rnd.choice([.8, 1, 1.3, 1.8, 2.2]):.1f}" fill="{rnd.choice(["#fff", "#fff", TANG, BUTTER, SAGE, BLUSH])}" '
                 f'opacity="{rnd.uniform(.15, .6):.2f}" class="breathe" style="animation-delay:{-rnd.uniform(0, 2.4):.1f}s;animation-duration:{rnd.uniform(2, 5):.1f}s"/>')
    # constellation lines
    web = "".join(line(pts[i], pts[j], proj, DUR, "#fff", ".13", ".9") for i, j in sorted(edges))
    for c in range(len(TOOLKIT)):  # minimum spanning tree over each category's own stars
        mem = [i for i in range(n) if nodes[i][1] == c]
        done, todo = [mem[0]], mem[1:]
        while todo:
            i, j = min(((a, b) for a in done for b in todo), key=lambda e: math.dist(pts[e[0]], pts[e[1]]))
            web += line(pts[i], pts[j], proj, DUR, TOOLKIT[c][1], "1", "2.2", f"ln{c}")
            done.append(j); todo.remove(j)
    # wireframe icosahedron at the heart, counter-rotating
    ph = (1 + 5 ** .5) / 2
    iv = [v for a in (-1, 1) for b in (-ph, ph) for v in ((0, a, b), (a, b, 0), (b, 0, a))]
    sc = 74 / math.hypot(1, ph)
    iv = [(x * sc, y * sc, z * sc) for x, y, z in iv]
    iproj = lambda p, a: proj(p, -2 * a)
    ico = "".join(line(iv[i], iv[j], iproj, DUR, [BUTTER, TANG][(i + j) % 2], ".9", "1.5") for i in range(12) for j in range(i + 1, 12) if math.dist(iv[i], iv[j]) < 2 * sc * 1.01)
    ico += "".join(line(iv[i], tuple(-v * .0 for v in iv[i]), iproj, DUR, BUTTER, ".22", ".8") for i in range(12))
    body += (f'<g class="fade" style="animation-delay:.3s"><circle cx="{cx}" cy="{cy}" r="300" fill="url(#aura)"/>{web}<circle cx="{cx}" cy="{cy}" r="66" fill="url(#core)" opacity=".9"/>{ico}</g>')
    # nodes
    css = ""
    stars = ""
    for i, ((lab, c), p) in enumerate(zip(nodes, pts)):
        P = [proj(p, a) for a in ang]
        dp = [(1 - z / R) / 2 for _, _, z in P]
        tcol = TOOL_COLORS.get(lab, TOOLKIT[c][1])
        stars += (f'<g transform="translate({P[0][0]:.1f} {P[0][1]:.1f})"><animateTransform attributeName="transform" type="translate" '
                  f'values="{";".join(f"{x:.1f} {y:.1f}" for x, y, _ in P)}" dur="{DUR}s" repeatCount="indefinite"/>'
                  f'<g opacity="{.5 + .5 * dp[0]:.2f}"' + (f' class="hit" data-c="{c}"' if live else "") + '>' + anim("opacity", [f"{.5 + .5 * d:.2f}" for d in dp], DUR)
                  + (f'<circle r="24" fill="transparent"/>' if live else "")
                  + f'<circle r="20" fill="url(#ng{i})" class="gl gl{c}"/><circle r="3" fill="{tcol}" fill-opacity=".85"/><circle r="5" fill="{tcol}" class="gl cr{c}"/><circle r="2.2" fill="#fff" class="cr{c}"/>'
                    f'<text y="-15" text-anchor="middle" class="b lb{i}" font-weight="700" font-size="16.5" fill="#B1BAC4" stroke="{BG}" stroke-width="3.5" paint-order="stroke" stroke-linejoin="round">{esc(lab)}</text></g></g>')
    body += f'<g class="fade" style="animation-delay:.6s">{stars}</g>'
    # left: title + category index, highlighted in turn with its stars
    body += (f'<text x="40" y="74" class="m fade" font-size="12" letter-spacing="1" fill="{DIM}">(03)</text>'
             f'<text x="38" y="168" class="s rise" font-size="96" letter-spacing="-2" fill="{TEXT}">The <tspan font-style="italic" fill="url(#ttl)">Toolkit</tspan></text>')
    y0, rh, x1 = 222, 60, 470
    k = len(TOOLKIT)
    for c, (name, col, items) in enumerate(TOOLKIT):
        y = y0 + c * rh
        body += (f'<g class="rise" style="animation-delay:{.2 + c * .07:.2f}s"><rect x="40" y="{y}" width="{x1 - 40}" height="1" fill="{LINE}"/>'
                 f'<rect x="40" y="{y}" width="{x1 - 40}" height="1" fill="{col}" class="bar{c}"/>'
                 f'<rect x="40" y="{y + 1}" width="{x1 - 40}" height="{rh - 1}" fill="{col}" class="bg{c}"/>'
                 f'<text x="48" y="{y + 39}" class="m" font-size="13" fill="{col}">{c + 1:02d}</text>'
                 f'<circle cx="90" cy="{y + 32}" r="11" fill="url(#cg{c})" class="gl dt{c}"/><circle cx="90" cy="{y + 32}" r="4.5" fill="{col}"/>'
                 f'<text x="110" y="{y + 43}" class="b rw{c}" font-weight="700" font-size="30" letter-spacing="-.8" fill="{MUTE}">{esc(name)}</text>'
                 f'<rect x="{x1 - 44}" y="{y + 19}" width="34" height="24" rx="12" fill="{col}" fill-opacity=".16" stroke="{col}" stroke-opacity=".5"/>'
                 f'<text x="{x1 - 27}" y="{y + 36}" text-anchor="middle" class="m" font-size="13" fill="{col}">{len(items)}</text>'
                 + (f'<rect class="hit" data-c="{c}" x="40" y="{y}" width="{x1 - 40}" height="{rh}" fill="transparent"/>' if live else "") + '</g>')
        a0, a1 = 100 * c / k, 100 * (c + 1) / k
        e = 1.2
        pre = f"0%,{max(0, a0 - e):.2f}%" if c else "0%"
        post = f"{min(100, a1 + e):.2f}%,100%" if c < k - 1 else "100%"
        kf = lambda nm, idx, off, on: (f"@keyframes {nm}{idx}{{{pre}{{{off}}}{a0 + e:.2f}%,{a1 - e:.2f}%{{{on}}}{post}{{{off}}}}}" if c else
                                       f"@keyframes {nm}{idx}{{0%,{a1 - e:.2f}%{{{on}}}{a1 + e:.2f}%,{100 - e:.2f}%{{{off}}}100%{{{on}}}}}")
        states = [("rw", f"fill:{MUTE}", f"fill:{col}"),
                  ("gl", "transform:scale(.3);opacity:0", "transform:scale(2.4);opacity:1"),
                  ("cr", "opacity:0;transform:scale(.4)", "opacity:1;transform:scale(1)"),
                  ("dt", "transform:scale(.3);opacity:0", "transform:scale(2.4);opacity:1"),
                  ("bg", "opacity:0", "opacity:.13"), ("ln", "opacity:0", "opacity:1"),
                  ("bar", "transform:scaleX(0)", "transform:scaleX(1)")]
        for nm, off, on in states:
            if lock is None:
                css += f".{nm}{c}{{animation:{nm}{c} {HL}s linear infinite}}" + kf(nm, c, off, on)
            else:
                css += f".{nm}{c}{{{off};transition:all .45s ease}}svg.s{c} .{nm}{c}{{{on}}}"
        for i, (lab, nc) in enumerate(nodes):
            if nc != c:
                continue
            tcol = TOOL_COLORS.get(lab, col)
            if lock is None:
                css += f".lb{i}{{animation:lb{i} {HL}s linear infinite}}" + kf("lb", i, "fill:#B1BAC4", f"fill:{tcol}")
            else:
                css += f".lb{i}{{fill:#B1BAC4;transition:all .45s ease}}svg.s{c} .lb{i}{{fill:{tcol}}}"
        css += f".bar{c}{{transform-box:fill-box;transform-origin:left}}"
    body += f'<rect x="40" y="{y0 + k * rh}" width="{x1 - 40}" height="1" fill="{LINE}"/>'
    css += ".gl{transform-box:fill-box;transform-origin:center}.s{font-family:'Inst',Georgia,serif}"
    if live:
        css += ".hit{cursor:pointer}"
    return doc("03-stack.svg", W, H, body, css, fonts=("b7", "mo", "se", "si"), write=not live)


def stack_live():
    """toolkit.html — the same card with real click / hover (GitHub READMEs can't run this; the README card links here)."""
    svg = stack("live").replace('<svg ', '<svg id="tk" ', 1)
    page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{NAME} — The Toolkit</title><style>html,body{{margin:0;background:#0d1117}}body{{display:flex;min-height:100vh;align-items:center;justify-content:center}}'
            '#tk{width:100%;max-width:1280px;height:auto;display:block}</style></head><body>' + svg +
            """<script>
const svg = document.getElementById('tk'), N = %d;
let cur = 0, locked = null, hovering = false, timer = null;
const set = c => { cur = c; svg.setAttribute('class', 's' + c); };
const startTour = () => {
  clearInterval(timer);
  timer = setInterval(() => {
    if (locked === null && !hovering) set((cur + 1) %% N);
  }, 3000);
};
set(0);
startTour();
svg.querySelectorAll('.hit').forEach(h => {
  const c = +h.dataset.c;
  h.addEventListener('mouseenter', () => {
    hovering = true;
    clearInterval(timer);
    set(c);
  });
  h.addEventListener('mouseleave', () => {
    hovering = false;
    if (locked !== null) set(locked);
    startTour();
  });
  h.addEventListener('click', e => {
    e.stopPropagation();
    locked = (locked === c) ? null : c;
    set(c);
  });
});
svg.addEventListener('click', () => { locked = null; startTour(); });
</script></body></html>""" % len(TOOLKIT))
    (ROOT.parent / "toolkit.html").write_text(page, encoding="utf-8")
    print(f"  toolkit.html                 {len(page) / 1024:7.1f} KB  (interactive)")


# ─────────── 04 · STATS in 3D + 3D language donut ───────────
def iso_bar(x, y, w, d, h, col):
    """isometric prism standing on (x, y) — returns left, right and top faces"""
    a = [(x, y), (x + w, y + w * .5), (x + w, y + w * .5 - h), (x, y - h)]
    b = [(x + w, y + w * .5), (x + w + d, y + w * .5 - d * .5), (x + w + d, y + w * .5 - d * .5 - h), (x + w, y + w * .5 - h)]
    t = [(x, y - h), (x + w, y + w * .5 - h), (x + w + d, y + w * .5 - d * .5 - h), (x + d, y - d * .5 - h)]
    return (f'<path d="{poly(a)}" fill="{shade(col, .62)}"/><path d="{poly(b)}" fill="{shade(col, .42)}"/>'
            f'<path d="{poly(t)}" fill="{shade(col, 1.15)}"/>')


def stats_card(st):
    W, H = 630, 380
    score = min(100, st["commits"] / 10 + st["stars"] * 1.5 + st["prs"] * 2 + st["followers"] * .4 + st["contributed"] * 2)
    grade = "S" if score >= 95 else "A+" if score >= 80 else "A" if score >= 65 else "A-" if score >= 50 else "B+" if score >= 35 else "B"
    rows = [("Stars", st["stars"], BUTTER), ("Commits", st["commits"], TANG), ("PRs", st["prs"], SAGE),
            ("Issues", st["issues"], BLUSH), ("Contrib.", st["contributed"], "#A5B4FC")]
    body = card(W, H, f"{NAME.split()[0]}’s GitHub Stats")
    mxl = max(math.log10(v + 1) for _, v, _ in rows) or 1
    base = 312
    floor = poly([(34, base + 4), (34 + 5 * 66, base + 4 + 5 * 66 * 0), (34 + 5 * 66 + 40, base - 16), (74, base - 16)])
    body += f'<path d="{floor}" fill="{BG2}"/>'
    for k, (lab, v, col) in enumerate(rows):
        x = 44 + k * 66
        h = 26 + 150 * math.log10(v + 1) / mxl
        body += (f'<g class="bar3" style="animation-delay:{.25 + k * .1:.2f}s">{iso_bar(x, base, 30, 22, h, col)}</g>'
                 f'<text x="{x + 26}" y="{base - h - 20:.0f}" text-anchor="middle" class="b pop" font-weight="800" font-size="17" fill="{TEXT}" style="animation-delay:{.9 + k * .1:.2f}s">{v:,}</text>'
                 f'<text x="{x + 26}" y="{base + 40}" text-anchor="middle" class="m" font-size="11" fill="{MUTE}">{lab}</text>')
    # spinning 3D rank coin
    gx, gy, r = 500, 196, 66
    coin = (f'<ellipse cx="{gx}" cy="{gy + 92}" rx="58" ry="10" fill="#000" opacity=".45" class="shadow"/>'
            f'<g class="coin"><circle cx="{gx}" cy="{gy}" r="{r}" fill="url(#cg)"/><circle cx="{gx}" cy="{gy}" r="{r - 9}" stroke="{shade(BUTTER, .6)}" stroke-width="2"/>'
            f'<circle cx="{gx}" cy="{gy}" r="{r - 9}" fill="url(#cg2)"/>'
            f'<text x="{gx}" y="{gy + 17}" text-anchor="middle" class="b" font-weight="800" font-size="48" fill="{INK}">{grade}</text></g>'
            f'<text x="{gx}" y="{gy + 124}" text-anchor="middle" class="m" font-size="11" letter-spacing="1.5" fill="{DIM}">GITHUB RANK</text>')
    body += (f'<defs><linearGradient id="cg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{shade(BUTTER, 1.3)}"/><stop offset=".5" stop-color="{BUTTER}"/><stop offset="1" stop-color="{shade(TANG, .8)}"/></linearGradient>'
             f'<radialGradient id="cg2" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>' + coin)
    css = (".bar3{transform-box:fill-box;transform-origin:bottom;animation:b3 1.2s cubic-bezier(.34,1.4,.64,1) both}@keyframes b3{from{transform:scaleY(0)}}"
           f".coin{{transform-box:view-box;transform-origin:{gx}px {gy}px;animation:coinin 1s .3s cubic-bezier(.34,1.56,.64,1) both,flip 6s 1.5s ease-in-out infinite}}"
           "@keyframes coinin{from{transform:scale(0)}}@keyframes flip{0%,70%,100%{transform:scaleX(1)}80%{transform:scaleX(.06)}90%{transform:scaleX(1)}}"
           ".shadow{transform-box:fill-box;transform-origin:center;animation:sh 6s 1.5s ease-in-out infinite}@keyframes sh{0%,70%,100%{transform:scaleX(1)}80%{transform:scaleX(.3)}90%{transform:scaleX(1)}}")
    doc("04-stats.svg", W, H, body, css, fonts=("b7", "b8", "mo"), pad=7)


def langs_card(st):
    W, H = 630, 380
    langs = st["langs"][:7]
    tot = sum(l[1] for l in langs) or 1
    body = card(W, H, "Most Used Languages")
    cx, cy, rx, ry, th = 180, 220, 140, 70, 26
    k_in = .52
    segs_side, segs_top = "", ""
    a = -math.pi / 2
    for k, (n, v, col) in enumerate(langs):
        a1 = a + 2 * math.pi * v / tot
        steps = max(3, int((a1 - a) / .08))
        outer = [(cx + rx * math.cos(a + (a1 - a) * i / steps), cy + ry * math.sin(a + (a1 - a) * i / steps)) for i in range(steps + 1)]
        inner = [(cx + rx * k_in * math.cos(a + (a1 - a) * i / steps), cy + ry * k_in * math.sin(a + (a1 - a) * i / steps)) for i in range(steps + 1)]
        top = poly(outer + inner[::-1])
        # front wall: only where the outer edge faces the viewer (sin > 0)
        wall = ""
        lo, hi = max(a, 0), min(a1, math.pi)
        for (l0, l1) in [(lo, hi), (max(a, 2 * math.pi), min(a1, 3 * math.pi))]:
            if l1 > l0:
                s2 = max(2, int((l1 - l0) / .08))
                edge = [(cx + rx * math.cos(l0 + (l1 - l0) * i / s2), cy + ry * math.sin(l0 + (l1 - l0) * i / s2)) for i in range(s2 + 1)]
                wall += f'<path d="{poly(edge + [(x, y + th) for x, y in edge[::-1]])}" fill="{shade(col, .55)}"/>'
        lift = "lift" if k == 0 else ""
        segs_side += f'<g class="seg {lift}" style="animation-delay:{.2 + k * .12:.2f}s">{wall}</g>'
        segs_top += f'<g class="seg {lift}" style="animation-delay:{.2 + k * .12:.2f}s"><path d="{top}" fill="{col}" stroke="{BG}" stroke-width="1.5"/></g>'
        a = a1
    body += (f'<ellipse cx="{cx}" cy="{cy + th + 16}" rx="{rx + 6}" ry="{ry * .5}" fill="#000" opacity=".4"/>'
             f'<g>{segs_side}{segs_top}</g>'
             f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * k_in - 1:.0f}" ry="{ry * k_in - 1:.0f}" fill="{BG}"/>'
             f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" class="b pop" font-weight="800" font-size="20" fill="{TEXT}" style="animation-delay:1s">{len(st["langs"])} langs</text>')
    for k, (n, v, col) in enumerate(langs):
        ly = 110 + k * 36
        body += (f'<g class="rise" style="animation-delay:{.5 + k * .07:.2f}s"><rect x="372" y="{ly - 13}" width="14" height="14" rx="4" fill="{col}"/>'
                 f'<text x="396" y="{ly}" class="b" font-weight="500" font-size="16" fill="{TEXT}">{esc(n)}</text>'
                 f'<text x="{W - 34}" y="{ly}" text-anchor="end" class="m" font-size="13" fill="{MUTE}">{100 * v / tot:.1f}%</text></g>')
    if st["sample"]:
        body += f'<text x="{W - 32}" y="{H - 16}" text-anchor="end" class="m" font-size="9" fill="{DIM}">sample data</text>'
    css = (".seg{animation:seg 1s cubic-bezier(.34,1.56,.64,1) both}@keyframes seg{from{opacity:0;transform:translateY(-40px)}}"
           ".lift{animation:seg 1s .2s cubic-bezier(.34,1.56,.64,1) both,lift 4s 1.5s ease-in-out infinite}@keyframes lift{0%,100%{transform:none}50%{transform:translateY(-12px)}}")
    doc("04-languages.svg", W, H, body, css, fonts=("b5", "b8", "mo"), pad=7)


# ─────────── 05 · STREAK ───────────
def streak_card(st):
    W, H = 1280, 250
    days = st["days"][-365:]
    cur, cs, ce, longest, ls, le = streaks(days)
    body = card(W, H)
    cols = [(f"{st['total']:,}", "Total Contributions", f"{fmt(days[0][0])} – Present"),
            (f"{cur}", "Current Streak", f"{fmt(cs)} – {fmt(ce)}" if cur else "start one today"),
            (f"{longest}", "Longest Streak", f"{fmt(ls)} – {fmt(le)}")]
    for k, (v, lab, sub) in enumerate(cols):
        cx = 213 + k * 427
        if k == 1:
            C = 2 * math.pi * 60
            fire, gold = "#FF8A3D", "#FFD45C"
            body += (f'<circle cx="{cx}" cy="114" r="60" stroke="{BG2}" stroke-width="7"/>'
                     f'<circle cx="{cx}" cy="114" r="60" stroke="{fire}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{C * max(.03, min(1, cur / max(longest, 1))):.1f} {C:.1f}" '
                     f'transform="rotate(-90 {cx} 114)" class="arc" style="--c:{C:.1f}px"/>'
                     f'<g class="flame"><path d="M{cx} 30c10 12 18 20 18 32a18 18 0 0 1 -36 0c0 -8 5 -12 8 -18c2 6 5 8 8 8c0 -8 0 -14 2 -22z" fill="{fire}" stroke="{BG}" stroke-width="5"/>'
                     f'<path d="M{cx} 50c4 6 8 9 8 14a8 8 0 0 1 -16 0c0 -5 4 -8 8 -14z" fill="{gold}"/></g>'
                     f'<text x="{cx}" y="132" text-anchor="middle" class="b pop" font-weight="800" font-size="46" fill="{TEXT}" style="animation-delay:.8s">{v}</text>'
                     f'<text x="{cx}" y="208" text-anchor="middle" class="b" font-weight="700" font-size="18" fill="{fire}">{lab}</text>'
                     f'<text x="{cx}" y="230" text-anchor="middle" class="m" font-size="12" fill="{DIM}">{sub}</text>')
        else:
            body += (f'<g class="rise" style="animation-delay:{.2 + k * .1:.2f}s"><text x="{cx}" y="118" text-anchor="middle" class="b" font-weight="800" font-size="50" letter-spacing="-1.5" fill="{TEXT}">{v}</text>'
                     f'<text x="{cx}" y="156" text-anchor="middle" class="b" font-weight="700" font-size="18" fill="{TEXT}">{lab}</text>'
                     f'<text x="{cx}" y="180" text-anchor="middle" class="m" font-size="12" fill="{DIM}">{sub}</text></g>')
        if k < 2:
            body += f'<rect x="{cx + 213}" y="50" width="1" height="150" fill="{LINE}"/>'
    css = (".arc{animation:arc 1.6s .3s cubic-bezier(.16,1,.3,1) both}@keyframes arc{from{stroke-dashoffset:var(--c)}}"
           ".flame{transform-box:fill-box;transform-origin:bottom;animation:flame 1.2s ease-in-out infinite}@keyframes flame{50%{transform:scale(1.08,.94)}}")
    doc("05-streak.svg", W, H, body, css, fonts=("b7", "b8", "mo"))


# ─────────── 06 · CONTRIBUTION TETRIS (with a crane that drops the blocks) ───────────
def contrib(st):
    W, H = 1280, 470
    days = st["days"][-371:]
    first = dt.date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7
    nz = sorted(c for _, c in days if c)
    q = [nz[min(len(nz) - 1, int(len(nz) * p))] for p in (.25, .5, .75, .93)] if nz else [1, 2, 3, 4]
    lvl = lambda c: 0 if c == 0 else 1 + sum(c > t for t in q)
    cs, gap = 17, 4
    ncols = (pad + len(days) + 6) // 7
    gx = round((W - ncols * (cs + gap) + gap) / 2)
    gy, D, step = 184, 16, .045
    MN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    cells, mask, labels, last_m = "", "", "", None
    busiest = max(range(len(days)), key=lambda i: days[i][1])
    bxy = None
    for i, (ds, c) in enumerate(days):
        idx = i + pad
        col, row = idx // 7, idx % 7
        x, y = gx + col * (cs + gap), gy + row * (cs + gap)
        d = dt.date.fromisoformat(ds)
        if d.day <= 7 and d.month != last_m:
            labels += f'<text x="{x}" y="{gy - 12}" class="m" font-size="12" fill="{MUTE}">{MN[d.month - 1]}</text>'
            last_m = d.month
        cells += f'<rect class="c" x="{x}" y="{y}" width="{cs}" height="{cs}" rx="4" fill="{HEAT[lvl(c)]}" style="animation-delay:{col * step + (6 - row) * .05:.2f}s"/>'
        mask += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="4"/>'
        if i == busiest:
            bxy = (x + cs / 2, y + cs)
        if i == len(days) - 1:
            cells += f'<rect x="{x - 2}" y="{y - 2}" width="{cs + 4}" height="{cs + 4}" rx="5" stroke="{TEXT}" stroke-width="1.5" class="breathe"/>'
    for k, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        labels += f'<text x="{gx - 12}" y="{gy + k * (cs + gap) + 13}" text-anchor="end" class="m" font-size="11" fill="{DIM}">{lab}</text>'
    gh, gw = 7 * (cs + gap), ncols * (cs + gap)
    # the crane: gantry rail, trolley, cable and claw — travels over the grid as each column drops
    ry = 92
    crane = (f'<rect x="{gx - 30}" y="{ry - 3}" width="{gw + 60}" height="6" rx="3" fill="{BG2}" stroke="{LINE}"/>'
             + "".join(f'<rect x="{gx - 30 + k * 40}" y="{ry - 1}" width="18" height="2" fill="{LINE}"/>' for k in range(int((gw + 60) / 40)))
             + f'<rect x="{gx - 38}" y="{ry - 10}" width="12" height="{gy + gh - ry + 10}" rx="3" fill="{BG2}" stroke="{LINE}"/>'
               f'<rect x="{gx + gw + 26}" y="{ry - 10}" width="12" height="{gy + gh - ry + 10}" rx="3" fill="{BG2}" stroke="{LINE}"/>'
               f'<g class="trolley"><rect x="{gx - 14}" y="{ry - 12}" width="46" height="18" rx="5" fill="{BUTTER}"/>'
               f'<circle cx="{gx - 4}" cy="{ry + 6}" r="4" fill="{INK}"/><circle cx="{gx + 22}" cy="{ry + 6}" r="4" fill="{INK}"/>'
               f'<rect x="{gx - 6}" y="{ry - 8}" width="30" height="5" rx="2" fill="{INK}" opacity=".25"/>'
               f'<g class="cable"><path d="M{gx + 9} {ry + 6}V{ry + 34}" stroke="{MUTE}" stroke-width="2"/>'
               f'<path d="M{gx + 9} {ry + 34}l-10 8v8M{gx + 9} {ry + 34}l10 8v8" stroke="{TANG}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none" class="claw"/>'
               f'<rect x="{gx + 1}" y="{ry + 40}" width="16" height="16" rx="4" fill="{SAGE}" class="held"/></g>'
               f'<circle cx="{gx + 9}" cy="{ry - 3}" r="3" fill="{TANG}" class="blink"/></g>')
    sweep = (f'<defs><mask id="cm"><g fill="#fff">{mask}</g></mask><linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#FFF6D6" stop-opacity="0"/>'
             f'<stop offset=".5" stop-color="#FFF6D6" stop-opacity=".8"/><stop offset="1" stop-color="#FFF6D6" stop-opacity="0"/></linearGradient></defs>'
             f'<g mask="url(#cm)"><rect class="sweep" x="{gx - 160}" y="{gy}" width="160" height="{gh}" fill="url(#sw)"/></g>')
    call = ""
    if bxy and days[busiest][1]:
        bx, by = bxy
        lab = f"{days[busiest][1]} contributions on {fmt(days[busiest][0])}"
        lw = tw("mo", lab, 12) + 24
        lx = min(max(bx - lw / 2, 30), W - 30 - lw)
        ty = gy + gh + 16
        call = (f'<g class="tip"><path d="M{bx:.0f} {by + 2:.0f}V{ty}" stroke="{TEXT}" stroke-width="1.2" stroke-dasharray="2 3"/>'
                f'<rect x="{lx:.0f}" y="{ty}" width="{lw:.0f}" height="28" rx="8" fill="{TEXT}"/>'
                f'<text x="{lx + 12:.0f}" y="{ty + 18}" class="m" font-size="12" fill="{BG}">{esc(lab)}</text></g>')
    body = card(W, H, f"{st['total']:,} contributions in the last year", "CONTRIBUTION TETRIS")
    body += crane + labels + cells + sweep + call
    lx = W - 32 - 6 * 21 - 82
    body += f'<text x="{lx}" y="{H - 26}" class="m" font-size="12" fill="{DIM}">Less</text>'
    for k in range(6):
        body += f'<rect x="{lx + 40 + k * 21}" y="{H - 39}" width="16" height="16" rx="4" fill="{HEAT[k]}"/>'
    body += f'<text x="{lx + 46 + 6 * 21}" y="{H - 26}" class="m" font-size="12" fill="{DIM}">More</text>'
    body += f'<text x="32" y="{H - 26}" class="m" font-size="12" fill="{DIM}">the crane drops every day into place, then the year clears like a finished line</text>'
    t_end = ncols * step / D * 100
    css = (f".c{{transform-box:fill-box;transform-origin:center;animation:drop {D}s cubic-bezier(.3,.6,.4,1) infinite}}"
           "@keyframes drop{0%{transform:translateY(-110px);opacity:0}2%{opacity:1}6%{transform:translateY(0)}7.5%{transform:translateY(-5px)}9%{transform:translateY(0)}"
           "85%{transform:none;opacity:1}87%{transform:scale(1.3);opacity:1}91%,100%{transform:scale(0);opacity:0}}"
           f".trolley{{animation:trolley {D}s linear infinite}}@keyframes trolley{{0%{{transform:translateX(0)}}{t_end:.2f}%,84%{{transform:translateX({gw - cs}px)}}96%,100%{{transform:translateX(0)}}}}"
           f".held{{animation:held .72s steps(1) infinite}}@keyframes held{{50%{{opacity:0}}}}"
           f".claw{{transform-box:fill-box;transform-origin:top;animation:claw .72s ease-in-out infinite}}@keyframes claw{{50%{{transform:scaleX(1.35)}}}}"
           f".sweep{{animation:sweep 5s 3s linear infinite}}@keyframes sweep{{from{{transform:translateX(0)}}to{{transform:translateX({gw + 320}px)}}}}"
           f".tip{{animation:tip {D}s infinite}}@keyframes tip{{0%,22%{{opacity:0}}27%,82%{{opacity:1}}86%,100%{{opacity:0}}}}")
    doc("06-contributions.svg", W, H, body, css, fonts=("b7", "mo"))


# ─────────── 07 · ACTIVITY as a 3D extruded ribbon ───────────
def activity(st):
    W, H = 1280, 400
    days = st["days"][-60:]
    vals = [c for _, c in days]
    mx = max(vals) or 1
    x0, x1, y1, ht = 90, W - 110, H - 70, 210
    dx, dy = 42, -30
    pts = [(x0 + (x1 - x0) * i / (len(vals) - 1), y1 - ht * v / mx) for i, v in enumerate(vals)]
    body = card(W, H, "Contribution Activity", "LAST 60 DAYS · 3D")
    # isometric floor grid
    for k in range(0, 61, 5):
        x = x0 + (x1 - x0) * k / 60
        body += f'<path d="M{x:.0f} {y1}l{dx} {dy}" stroke="{LINE}"/>'
    for k in range(4):
        body += f'<path d="M{x0 + dx * k / 3:.0f} {y1 + dy * k / 3:.0f}H{x1 + dx * k / 3:.0f}" stroke="{LINE}"/>'
    for k in range(1, 5):
        y = y1 - ht * k / 4
        body += (f'<path d="M{x0 + dx} {y + dy:.0f}H{x1 + dx}" stroke="{LINE}" stroke-dasharray="3 6"/>'
                 f'<text x="{x1 + dx + 10}" y="{y + dy + 4:.0f}" class="m" font-size="11" fill="{DIM}">{round(mx * k / 4)}</text>')
    roofs = ""
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        hgt = (vals[i] + vals[i + 1]) / 2 / mx
        col = (shade(BUTTER, .35 + .65 * hgt) if hgt < .5 else shade(TANG, .6 + .4 * hgt)) if hgt > 0 else "#161B22"
        roofs += f'<path d="{poly([(xa, ya), (xb, yb), (xb + dx, yb + dy), (xa + dx, ya + dy)])}" fill="{col}" stroke="{BG}" stroke-width=".6"/>'
    front = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + f"L{x1} {y1}L{x0} {y1}Z"
    side = poly([pts[-1], (pts[-1][0] + dx, pts[-1][1] + dy), (x1 + dx, y1 + dy), (x1, y1)])
    ridge = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    body += (f'<defs><linearGradient id="fr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TANG}" stop-opacity=".55"/>'
             f'<stop offset="1" stop-color="{TANG}" stop-opacity=".05"/></linearGradient></defs>'
             f'<g class="up3">{roofs}<path d="{side}" fill="{shade(TANG, .35)}"/><path d="{front}" fill="url(#fr)"/>'
             f'<path d="{ridge}" stroke="{BUTTER}" stroke-width="2.2" stroke-linejoin="round"/></g>'
             f'<circle r="7" fill="{TEXT}" stroke="{TANG}" stroke-width="3"><animateMotion path="{ridge}" dur="8s" begin="1.6s" repeatCount="indefinite"/></circle>')
    for i in range(0, len(days), 7):
        body += f'<text x="{pts[i][0]:.0f}" y="{y1 + 26}" text-anchor="middle" class="m" font-size="11" fill="{DIM}">{dt.date.fromisoformat(days[i][0]):%d %b}</text>'
    pk = max(range(len(vals)), key=lambda i: vals[i])
    px_, py_ = pts[pk]
    body += (f'<g class="pop" style="animation-delay:1.6s"><path d="M{px_:.0f} {py_ - 8:.0f}V{py_ - 34:.0f}" stroke="{TEXT}" stroke-width="1.2"/>'
             f'<rect x="{px_ - 46:.0f}" y="{py_ - 62:.0f}" width="92" height="28" rx="8" fill="{TEXT}"/>'
             f'<text x="{px_:.0f}" y="{py_ - 43:.0f}" text-anchor="middle" class="m" font-size="12" fill="{BG}">peak · {vals[pk]}</text></g>')
    css = ".up3{transform-box:fill-box;transform-origin:bottom;animation:up3 1.6s .2s cubic-bezier(.34,1.3,.64,1) both}@keyframes up3{from{transform:scaleY(0)}}"
    doc("07-activity.svg", W, H, body, css, fonts=("b7", "mo"))


# ─────────── 08 · 3D TROPHIES on pedestals ───────────
def trophies(st):
    W, H = 1280, 360
    T = [("Commits", st["commits"], [1000, 500, 200, 100, 50, 10]), ("Stars", st["stars"], [200, 100, 50, 20, 10, 1]),
         ("Pull Requests", st["prs"], [200, 100, 50, 20, 10, 1]), ("Repositories", st["repos"], [80, 50, 30, 20, 10, 1]),
         ("Followers", st["followers"], [500, 200, 100, 50, 20, 1]), ("Issues", st["issues"], [100, 50, 30, 20, 10, 1]),
         ("Experience", st["years"], [6, 5, 4, 3, 2, 1])]
    ranks = ["SSS", "SS", "S", "AAA", "AA", "A"]
    metal = {"S": ("#FFE58A", "#D9A520", "#8A5A00"), "A": ("#FFFFFF", "#C9C4BC", "#6E6962"), "B": ("#FFC9A3", "#C9774A", "#6E3A1C")}
    body = card(W, H, "Trophy Cabinet", "AUTO-RANKED DAILY · 3D")
    w = (W - 64) / len(T)
    defs = "<defs>"
    for k, (name, v, th) in enumerate(T):
        r = next((ranks[i] for i, t in enumerate(th) if v >= t), "B")
        hi, mid, lo = metal[r[0]]
        cx = 32 + w * k + w / 2
        # cylindrical shading that slides sideways = the cup turning on a turntable
        defs += (f'<linearGradient id="m{k}" x1="0" x2="1"><stop offset="0" stop-color="{lo}"/><stop offset=".25" stop-color="{mid}"/>'
                 f'<stop offset=".42" stop-color="{hi}"/><stop offset=".6" stop-color="{mid}"/><stop offset="1" stop-color="{lo}"/>'
                 f'<animateTransform attributeName="gradientTransform" type="translate" values="-.25 0;.25 0;-.25 0" dur="5s" begin="{k * .3:.1f}s" repeatCount="indefinite"/></linearGradient>'
                 f'<radialGradient id="sp{k}" cx=".5" cy="0" r="1"><stop offset="0" stop-color="{hi}" stop-opacity=".22"/><stop offset="1" stop-color="{hi}" stop-opacity="0"/></radialGradient>')
        cup = (f'<path d="M{cx - 44:.0f} 70L{cx - 18:.0f} 70L{cx - 70:.0f} 300H{cx + 70:.0f}L{cx + 18:.0f} 70H{cx + 44:.0f}" fill="url(#sp{k})" opacity=".8"/>'
               f'<g class="float" style="animation-delay:{-k * .5:.1f}s">'
               f'<path d="M{cx - 40:.0f} 120a10 10 0 0 0 0 0c-22 0 -24 34 6 40M{cx + 40:.0f} 120c22 0 24 34 -6 40" stroke="url(#m{k})" stroke-width="6" fill="none" stroke-linecap="round"/>'
               f'<path d="M{cx - 40:.0f} 112h80c0 46 -16 70 -40 76c-24 -6 -40 -30 -40 -76z" fill="url(#m{k})"/>'
               f'<ellipse cx="{cx:.0f}" cy="112" rx="40" ry="9" fill="{hi}"/><ellipse cx="{cx:.0f}" cy="113" rx="33" ry="6" fill="{lo}"/>'
               f'<path d="M{cx - 6:.0f} 186h12l4 26h-20z" fill="url(#m{k})"/>'
               f'<ellipse cx="{cx:.0f}" cy="214" rx="24" ry="6" fill="url(#m{k})"/>'
               f'<text x="{cx:.0f}" y="{152}" text-anchor="middle" class="b" font-weight="800" font-size="{15 if len(r) > 2 else 19}" fill="{lo}" opacity=".9">{r}</text></g>'
               # pedestal (3D block)
               f'<path d="M{cx - 52:.0f} 232h104v50h-104z" fill="{BG2}"/><path d="M{cx - 52:.0f} 232l14 -12h104l-14 12z" fill="#22252A"/>'
               f'<path d="M{cx + 52:.0f} 232l14 -12v50l-14 12z" fill="#121315"/>'
               f'<text x="{cx:.0f}" y="252" text-anchor="middle" class="b" font-weight="700" font-size="14" fill="{TEXT}">{name}</text>'
               f'<text x="{cx:.0f}" y="272" text-anchor="middle" class="m" font-size="12" fill="{mid}">{v:,}{" yrs" if name == "Experience" else ""}</text>'
               f'<rect x="{cx - 40:.0f}" y="306" width="80" height="4" rx="2" fill="{LINE}"/>'
               f'<rect x="{cx - 40:.0f}" y="306" width="{max(4, 80 * min(1, v / th[0])):.0f}" height="4" rx="2" fill="{mid}" class="grow" style="animation-delay:{.6 + k * .08:.2f}s"/>')
        body += f'<g class="rise" style="animation-delay:{.15 + k * .08:.2f}s">{cup}</g>'
    body = body.replace(card(W, H, "Trophy Cabinet", "AUTO-RANKED DAILY · 3D"), card(W, H, "Trophy Cabinet", "AUTO-RANKED DAILY · 3D") + defs + "</defs>", 1)
    css = ".float{animation:float 4s ease-in-out infinite}@keyframes float{50%{transform:translateY(-6px)}}"
    doc("08-trophies.svg", W, H, body, css, fonts=("b7", "b8", "mo"))


# ─────────── 09 · ACHIEVEMENTS ───────────
def glyph(slug, cx, cy, col):
    if slug == "pull-shark":
        return f'<path d="M{cx - 20} {cy + 8}Q{cx - 4} {cy - 4} {cx + 3} {cy - 20}Q{cx + 7} {cy - 2} {cx + 20} {cy + 8}Z" fill="{col}"/><path d="M{cx - 24} {cy + 14}q6 -5 12 0t12 0t12 0t12 0" stroke="{col}" stroke-width="2.4"/>'
    if slug == "yolo":
        return f'<path d="M{cx + 4} {cy - 22}L{cx - 11} {cy + 3}H{cx}L{cx - 5} {cy + 22}L{cx + 12} {cy - 4}H{cx + 1}Z" fill="{col}"/>'
    if slug == "quickdraw":
        return f'<circle cx="{cx}" cy="{cy}" r="14" stroke="{col}" stroke-width="2.4"/><circle cx="{cx}" cy="{cy}" r="4" fill="{col}"/><path d="M{cx} {cy - 24}V{cy - 10}M{cx} {cy + 10}V{cy + 24}M{cx - 24} {cy}H{cx - 10}M{cx + 10} {cy}H{cx + 24}" stroke="{col}" stroke-width="2.4"/>'
    if slug == "pair-extraordinaire":
        return f'<circle cx="{cx - 8}" cy="{cy}" r="14" stroke="{col}" stroke-width="2.4"/><circle cx="{cx + 8}" cy="{cy}" r="14" fill="{col}" fill-opacity=".85"/>'
    if slug in ("starstruck", "open-sourcerer"):
        return star(cx, cy, 22, col)
    if slug == "galaxy-brain":
        return f'<path d="M{cx} {cy}m-3 0a3 3 0 1 1 6 0a8 8 0 1 1 -16 0a13 13 0 1 1 26 0a18 18 0 1 1 -36 0" stroke="{col}" stroke-width="2.4"/>'
    if slug.startswith("arctic"):
        return "".join(f'<path d="M{cx} {cy}L{cx + 22 * math.cos(math.radians(a)):.1f} {cy + 22 * math.sin(math.radians(a)):.1f}" stroke="{col}" stroke-width="2.4"/>' for a in range(0, 360, 60))
    if slug in ("public-sponsor", "heart-on-your-sleeve"):
        return f'<path d="M{cx} {cy + 16}C{cx - 28} {cy - 2} {cx - 13} {cy - 24} {cx} {cy - 9}C{cx + 13} {cy - 24} {cx + 28} {cy - 2} {cx} {cy + 16}Z" fill="{col}"/>'
    return f'<path d="M{cx} {cy - 18}L{cx + 15} {cy - 9}V{cy + 9}L{cx} {cy + 18}L{cx - 15} {cy + 9}V{cy - 9}Z" stroke="{col}" stroke-width="2.4"/>'


def achievements(achs, sample):
    W, H = 1280, 300
    body = card(W, H, "GitHub Achievements", f"{len(achs)} UNLOCKED")
    n = min(len(achs), 8)
    w = (W - 64) / max(n, 4)
    off = (W - 64 - w * n) / 2
    for k, (slug, tier) in enumerate(achs[:8]):
        cx, cy = 32 + off + w * k + w / 2, 158
        rc = {2: "#C98A5B", 3: "#D6D2CB", 4: BUTTER}.get(min(tier, 4), LINE)
        hx = lambda r: "M" + "L".join(f"{cx + r * math.cos(math.radians(a - 90)):.1f} {cy + r * math.sin(math.radians(a - 90)):.1f}" for a in range(0, 360, 60)) + "Z"
        icon_path = ROOT / "achievements" / f"{slug}.png"
        if icon_path.exists():
            b64 = base64.b64encode(icon_path.read_bytes()).decode()
            src = f"data:image/png;base64,{b64}"
            art = f'<image href="{src}" x="{cx - 44:.0f}" y="{cy - 44}" width="88" height="88"/>'
        else:
            art = glyph(slug, cx, cy, [TANG, BUTTER, SAGE, BLUSH][k % 4])
        b = (f'<path d="{hx(62)}" fill="{BG2}" stroke="{rc}" stroke-width="{3 if tier > 1 else 1.5}" stroke-linejoin="round"/>'
             f'<path d="{hx(52)}" stroke="{LINE}" stroke-dasharray="3 4"/>{art}')
        if tier > 1:
            b += (f'<rect x="{cx + 26:.0f}" y="{cy - 66}" width="38" height="24" rx="12" fill="{rc}"/>'
                  f'<text x="{cx + 45:.0f}" y="{cy - 49}" text-anchor="middle" class="m" font-size="12" fill="{BG}">x{tier}</text>')
        body += (f'<g class="flip" style="animation-delay:{.3 + k * .12:.2f}s,{2.5 + k * 1.3:.1f}s;transform-origin:{cx:.0f}px {cy}px">{b}</g>'
                 f'<text x="{cx:.0f}" y="{cy + 96}" text-anchor="middle" class="b rise" font-weight="700" font-size="15" fill="{TEXT}" style="animation-delay:{.5 + k * .12:.2f}s">'
                 f'{esc(ACH_NAMES.get(slug, slug.replace("-", " ").title()))}</text>')
    if sample:
        body += f'<text x="{W - 32}" y="{H - 14}" text-anchor="end" class="m" font-size="9" fill="{DIM}">sample — real achievements load in the GitHub Action</text>'
    css = (".flip{animation:fin 1s cubic-bezier(.34,1.56,.64,1) both,spin 12s ease-in-out infinite}"
           "@keyframes fin{from{opacity:0;transform:scale(.3) rotate(-40deg)}}"
           "@keyframes spin{0%,90%,100%{transform:scaleX(1)}93%{transform:scaleX(-1)}96%{transform:scaleX(1)}}")
    doc("09-achievements.svg", W, H, body, css, fonts=("b7", "mo"))


# ─────────── dark "glass" tile: hairline border, a corner of accent light, one light tracing the edge ───────────
def glass(uid, x, y, w, h, col, rx=10, delay=0.0):
    return (f'<defs><radialGradient id="gg{uid}" cx="1" cy="0" r="1"><stop offset="0" stop-color="{col}" stop-opacity=".20"/>'
            f'<stop offset=".55" stop-color="{col}" stop-opacity=".04"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="gs{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#161B22"/><stop offset="1" stop-color="#0F141C"/></linearGradient>'
            f'<clipPath id="gc{uid}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}"/></clipPath></defs>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="url(#gs{uid})"/>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="url(#gg{uid})"/>'
            f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" stroke="{LINE}"/>'
            f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" stroke="{col}" stroke-width="1.6" stroke-linecap="round" '
            f'pathLength="100" stroke-dasharray="12 88" class="run" style="animation-delay:{-delay:.1f}s"/>')


GLASS_CSS = ".run{animation:run 7s linear infinite}@keyframes run{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"


# ─────────── 10 · RIGHT NOW (minimal glass tiles) ───────────
def coding(st):
    W, H = 1280, 300
    P = [("vercel", "Live Deploys", f"{st.get('live', 20)}+", "apps shipped to production", .8, TANG),
         ("github", "Public Repos", f"{st['repos']}", "projects, built in public", .7, BLUSH),
         ("react", "Main Stack", "MERN", "+ Next.js & TypeScript", .9, SAGE),
         ("docker", "Exploring", "Docker", "+ system design & AI-powered dev", .45, BUTTER)]
    body = card(W, H, "Right Now", "FULL STACK @ SELORAX")
    w = (W - 64 - 3 * 16) / 4
    for k, (slug, name, num, lab, fr, col) in enumerate(P):
        x = 32 + k * (w + 16)
        body += (f'<g class="rise" style="animation-delay:{.15 + k * .1:.2f}s">{glass(k, x, 78, w, 196, col, delay=k * 1.7)}'
                 f'<g clip-path="url(#gc{k})" opacity=".07" transform="rotate(-14 {x + w - 50:.0f} 200)">{icon(slug, round(x + w - 118), 128, 132, col)}</g>'
                 f'<rect x="{x + 20:.0f}" y="98" width="42" height="42" rx="12" fill="{BG}" stroke="{col}" stroke-opacity=".45"/>{icon(slug, round(x + 30), 108, 22, col)}'
                 f'<text x="{x + 76:.0f}" y="118" class="m" font-size="11" letter-spacing="1.4" fill="{col}">{k + 1:02d}</text>'
                 f'<text x="{x + 76:.0f}" y="136" class="b" font-weight="700" font-size="16" fill="{TEXT}">{name}</text>'
                 f'<text x="{x + 20:.0f}" y="212" class="b" font-weight="800" font-size="52" letter-spacing="-2" fill="{TEXT}">{num}</text>'
                 f'<text x="{x + 22:.0f}" y="235" class="m" font-size="12" fill="{MUTE}">{esc(lab)}</text>'
                 f'<rect x="{x + 20:.0f}" y="252" width="{w - 40:.0f}" height="3" rx="1.5" fill="{LINE}"/>'
                 f'<rect x="{x + 20:.0f}" y="252" width="{(w - 40) * fr:.0f}" height="3" rx="1.5" fill="{col}" class="grow" style="animation-delay:{.6 + k * .1:.2f}s"/>'
                 f'<circle cx="{x + 20 + (w - 40) * fr:.0f}" cy="253.5" r="4" fill="{col}" class="breathe"/></g>')
    doc("10-coding.svg", W, H, body, GLASS_CSS, fonts=("b7", "b8", "mo"))


# ─────────── 11 · PINNED-STYLE REPO CARDS (minimal glass) ───────────
REPOS = [
    ("Alora", "Intelligent conversations for modern business — AI shop assistant with a searchable knowledge base.", "TypeScript", "#3178c6", ["nextdotjs", "postgresql", "tailwindcss", "claude"], TANG),
    ("Tale-Forge", "Personal AI storytelling platform that learns a Bangla writing style and forges new stories.", "TypeScript", "#3178c6", ["nextdotjs", "fastapi", "postgresql", "docker"], BUTTER),
    ("Employee-Management-System", "Employee records, HR operations and workforce management in one dashboard.", "TypeScript", "#3178c6", ["nextdotjs", "prisma", "firebase", "tailwindcss"], SAGE),
    ("Maya", "Voice-first AI desktop companion — live voice calls, screen share, desktop automation, Bangla fluent.", "JavaScript", "#f1e05a", ["tauri", "javascript", "googlegemini", "ollama"], BLUSH),
]


def repos():
    for i, (name, desc, lang, lc, ics, col) in enumerate(REPOS):
        W, H, GAP = 630, 172, 7
        lines, cur = [], ""
        for wd in desc.split():
            if tw("b5", (cur + " " + wd).strip(), 14.5) > W - 72:
                lines.append(cur.strip())
                cur = wd
            else:
                cur += " " + wd
        lines.append(cur.strip())
        nw = tw("b8", name, 20)
        body = (glass("r", 0, 0, W, H, col, delay=i * 1.7)
                + f'<text x="30" y="33" class="m" font-size="11" letter-spacing="1.4" fill="{col}">{i + 1:02d} / REPO</text>'
                  f'<text x="30" y="60" class="b" font-weight="800" font-size="20" fill="{TEXT}">{esc(name)}</text>'
                  f'<rect x="{40 + nw:.0f}" y="44" width="54" height="21" rx="10.5" stroke="{LINE}"/>'
                  f'<text x="{67 + nw:.0f}" y="58.5" text-anchor="middle" class="m" font-size="10.5" fill="{MUTE}">Public</text>'
                  f'<circle cx="{W - 40}" cy="40" r="15.5" fill="{BG}" stroke="{col}" stroke-opacity=".55"/>'
                  f'<path d="M{W - 45} 45l10 -10M{W - 42} 35h7v7" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="nudge"/>')
        for k, ln in enumerate(lines[:2]):
            body += f'<text x="30" y="{91 + k * 20}" class="b" font-weight="500" font-size="14.5" fill="{MUTE}">{esc(ln)}</text>'
        body += (f'<rect x="24.5" y="{H - 43.5}" width="{tw("mo", lang, 12) + 40:.0f}" height="25" rx="12.5" fill="{BG}" stroke="{LINE}"/>'
                 f'<circle cx="40" cy="{H - 31}" r="4.5" fill="{lc}"/><text x="52" y="{H - 27}" class="m" font-size="12" fill="{TEXT}">{lang}</text>')
        x = W - 24 - len(ics) * 34 + 6
        for k, s_ in enumerate(ics):
            body += (f'<g class="pop" style="animation-delay:{.3 + k * .08:.2f}s"><rect x="{x + .5}" y="{H - 45.5}" width="27" height="27" rx="8" fill="{BG}" stroke="{LINE}"/>'
                     f'{icon(s_, x + 6, H - 40, 16)}</g>')
            x += 34
        css = GLASS_CSS + ".nudge{animation:ng 2.4s ease-in-out infinite}@keyframes ng{0%,60%,100%{transform:none}30%{transform:translate(3px,-3px)}}"
        doc(f"11-repo-{i + 1}.svg", W, H, body, css, fonts=("b5", "b8", "mo"), pad=GAP)


# ─────────── 12 · CONNECT buttons + footer ───────────
LINKS = [("vercel", "Portfolio"), ("gmail", "Email"), ("linkedin", "LinkedIn"), ("github", "GitHub"), ("x", "X")]


def connect():
    for i, (slug, lab) in enumerate(LINKS):
        w, h = 180, 56
        ic = icon(slug, 18, 16, 24) if slug in ICONS else (f'<rect x="18" y="16" width="24" height="24" rx="5" fill="#0A66C2"/>'
                                                           f'<text x="30" y="34" text-anchor="middle" class="b" font-weight="700" font-size="14" fill="#fff">in</text>')
        body = (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="9" fill="{BG}" stroke="{LINE}"/>{ic}'
                f'<text x="54" y="34" class="b" font-weight="700" font-size="16" fill="{TEXT}">{lab}</text>'
                f'<rect x="14" y="{h - 4}" width="{w - 28}" height="3" rx="1.5" fill="{[TANG, BUTTER, SAGE, BLUSH][i % 4]}" class="glow" style="animation-delay:{i * .3:.1f}s"/>')
        css = ".glow{animation:glow 2.1s ease-in-out infinite}@keyframes glow{0%,100%{opacity:.25}50%{opacity:1}}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none"><style>'
               + face("b7", lab + "in") + BASE_CSS + css + REDUCED + f"</style>{body}</svg>")
        (OUT / f"12-link-{i + 1}-{lab.lower()}.svg").write_text(svg, encoding="utf-8")
    W, H = 1280, 110
    msg = "Thanks for stopping by — let’s build something worth shipping."
    wpx = tw("mo", msg, 18)
    x = (W - wpx) / 2
    body = (f'<clipPath id="ft"><rect x="{x - 2:.0f}" y="36" width="{wpx + 4:.0f}" height="40" class="type"/></clipPath>'
            f'<text x="{x:.0f}" y="62" class="m" font-size="18" fill="{MUTE}" clip-path="url(#ft)">{esc(msg)}</text>')
    css = f".type{{transform-box:fill-box;transform-origin:left;animation:type 4s steps({len(msg)}) infinite alternate}}@keyframes type{{from{{transform:scaleX(0)}}55%,to{{transform:scaleX(1)}}}}"
    doc("12-footer.svg", W, H, body, css, fonts=("mo",))
    print(f"  12-link-*.svg                {len(LINKS)} buttons")


if __name__ == "__main__":
    print("rendering →", OUT)
    st = load_stats()
    achs, asample = load_achievements()
    av = header(st)
    about(av); stack(); stack_live(); stats_card(st); langs_card(st); streak_card(st)
    activity(st); achievements(achs, asample); coding(st); repos(); connect()
