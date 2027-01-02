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
import base64, colorsys, io, json, math, os, random, re, urllib.request, datetime as dt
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


# ─────────── light theme: every card is drawn once, in dark, and recoloured for GitHub's light mode ───────────
LIGHT = dict(p.split(">") for p in """
0D1117>F6F8FA 10151C>F6F8FA 161B22>FFFFFF 1C2128>E6EBF1 30363D>D1D9E0 232A33>D1D9E0 3F4A58>D1D9E0 2A2D32>D8DEE4 4A5563>B5BFCA 2A2320>E6DFD8
F0F6FC>1F2328 FFFFFF>1F2328 8B949E>59636E 6E7681>59636E 98A3B0>59636E A9B4C0>59636E B1BAC4>59636E B7C0CB>424A53 D6D2CB>818B98
1F6FEB>1F6FEB 58A6FF>0969DA 79C0FF>0550AE 0E2A4D>B6D7FF 15488A>6CB0FF 162B4D>DCEBFF
4ADE94>1A7F37 FFC24B>9A6700 B69CFF>7544D0 FF8A65>D9532C 4FD8F0>086B8A F1E05A>E3B505 F7DF1E>E3B505
7CF5C4>16A38A 2FB8EE>1C8FDB FFE29A>F5B52E F08A2C>E36F10 FFD45C>FFD45C FF8A3D>FF8A3D F4602A>F4602A
61DAFB>0A85A8 7BC96F>3C873A 4DB6A0>13806A 10232E>E6F6FC 15261C>EBF7EA 112724>E4F5F0
190F0D>FFF0EA 1A140A>FFF6DF 0B1912>E8F8EE 140F22>F2EDFF FFE7B3>D29922 F4EFFF>4B2A99 7F6DB2>B9A4EC
A9A4FF>6C63D9 9AA8FF>4A5BD4 6E9BFF>2468E5 7C9BE8>336791""".split())
LIGHT_TEXT = {"0D1117": "FFFFFF", "FF8A3D": "BC4C00", "F1E05A": "8F6B00"}  # where lettering needs a different answer than shapes


def _contrast(hx, bg="F6F8FA"):
    def rel(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return sum(w * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4) for w, v in zip((.2126, .7152, .0722), c))
    return (rel(bg) + .05) / (rel(hx) + .05)


def _light_hex(hx, text):
    hx = hx.upper()
    if text and hx in LIGHT_TEXT:
        return LIGHT_TEXT[hx]
    if hx in LIGHT:
        return LIGHT[hx]
    h, l, s = colorsys.rgb_to_hls(*(int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    while _contrast(hx) < (4 if text else 3) and l > .05:  # any other colour (languages, logos): darken until it reads on light
        l -= .02
        hx = "".join(f"{round(v * 255):02X}" for v in colorsys.hls_to_rgb(h, l, s))
    return hx


def lighten(svg, swap=()):
    """swap: (dark, light) fragments that are exchanged as they are instead of recoloured, such as the photo"""
    for k, (dark, _) in enumerate(swap):
        svg = svg.replace(dark, f"@@{k}@@")
    svg = (svg.replace('stroke="#fff"', f'stroke="{TEXT}"')                               # constellation lines
              .replace('fill="#fff" opacity', 'fill="#8C959F" opacity')                    # dust
              .replace(f'fill="{TEXT}" stroke="none"', 'fill="#0969DA" stroke="none"'))    # own chat bubbles

    def tag(m):
        text = m[0].startswith(("<text", "<tspan", "<style"))
        return re.sub(r"#([0-9a-fA-F]{6})\b", lambda c: "#" + _light_hex(c[1], text), m[0])
    svg = re.sub(r"<style>.*?</style>|<[^>]+>", tag, svg, flags=re.S)
    for k, (_, light) in enumerate(swap):
        svg = svg.replace(f"@@{k}@@", light)
    return svg


def save(name, svg, swap=()):
    (OUT / name).write_text(svg, encoding="utf-8")
    (OUT / "light").mkdir(exist_ok=True)
    (OUT / "light" / name).write_text(lighten(svg, swap), encoding="utf-8")


def doc(name, w, h, body, css="", fonts=("b7", "mo"), pad=0, write=True, swap=()):
    text = "".join(re.findall(r">([^<>]+)<", body)).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    style = "".join(face(k, text) for k in fonts) + BASE_CSS + css + REDUCED + ("*{animation:none!important}" if STATIC else "")
    if pad:  # transparent margin baked in, so side-by-side cards never touch on GitHub
        body, w, h = f'<g transform="translate({pad} {pad})">{body}</g>', w + 2 * pad, h + 2 * pad
    if STATIC:
        body = re.sub(r"<(animate|animateTransform|animateMotion|set)\b[^>]*/>", "", body)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}" fill="none"><style>{style}</style>{body}</svg>')
    if write:
        save(name, svg, swap)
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
    # PROFILE_TOKEN (optional, your own) can see private repos; an expired one must not take the cards down with it
    toks = [t for t in map(os.environ.get, ("PROFILE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN")) if t]
    if not toks:
        raise RuntimeError("no token")
    for tok in toks[:-1]:
        try:
            return _gql(q, v, tok)
        except Exception as e:
            print(f"  graphql: first token failed ({type(e).__name__}) — trying the next")
    return _gql(q, v, toks[-1])


def _gql(q, v, tok):
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q, "variables": v}).encode(),
                                 headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "profile-render"})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def lifetime(days):
    """All-time contribution count and the first active day, from (date, count) pairs."""
    seen = {d: c for d, c in days if c}
    return dict(lifetime=sum(seen.values()), first=min(seen, default=None))


def load_stats():
    q = """query($u:String!){user(login:$u){createdAt followers{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
      pullRequests{totalCount} issues{totalCount}
      repositories(ownerAffiliations:OWNER,first:100,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
        nodes{stargazerCount homepageUrl languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{contributionYears totalCommitContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    try:
        u = gql(q, {"u": USER})["user"]
        cc = u["contributionsCollection"]
        days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
        # the API returns at most one year per query, so lifetime is every active year added up
        years = cc["contributionYears"]
        parts = " ".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                         "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}" for y in years)
        every = gql(f"query($u:String!){{user(login:$u){{{parts}}}}}", {"u": USER})["user"] if years else {}
        life = lifetime((d["date"], d["contributionCount"]) for y in every.values()
                        for w in y["contributionCalendar"]["weeks"] for d in w["contributionDays"])
        langs = {}
        for n in u["repositories"]["nodes"]:
            for e in n["languages"]["edges"]:
                k = e["node"]["name"]
                langs.setdefault(k, [0, e["node"]["color"] or "#888888"])
                langs[k][0] += e["size"]
        print(f"  stats: live GraphQL — {cc['totalCommitContributions']} commits + {cc['restrictedContributionsCount']} private contributions of unknown type")
        return dict(days=days, total=cc["contributionCalendar"]["totalContributions"], **life,
                    commits=cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
                    private=cc["restrictedContributionsCount"],  # may hold PRs and reviews too, so the card says so
                    prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"],
                    repos=u["repositories"]["totalCount"], stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
                    followers=u["followers"]["totalCount"], contributed=u["repositoriesContributedTo"]["totalCount"],
                    years=max(1, (dt.date.today() - dt.date.fromisoformat(u["createdAt"][:10])).days // 365),
                    langs=sorted(((k, v[0], v[1]) for k, v in langs.items()), key=lambda x: -x[1]),
                    live=sum(1 for n in u["repositories"]["nodes"] if n["homepageUrl"]), yearly=True, sample=False)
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
    head = {"User-Agent": "Mozilla/5.0 profile-render", "Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and url.startswith("https://api.github.com/"):  # unauthenticated calls from a shared runner are often rate limited
        head["Authorization"] = f"bearer {tok}"
    req = urllib.request.Request(url, headers=head)
    raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    return json.loads(raw) if js else raw


# who I am, as last written by hand; load_profile() replaces it with what the GitHub profile says today
ME = dict(role="Full Stack Web Developer", company="Selorax", location="Dhaka, Bangladesh", bio=["React · Next.js · Node.js"], repos={})


def load_profile():
    """Role, company, location and bio from the GitHub profile, plus every repo's description and topics."""
    def clean(s):  # drop what the card fonts cannot draw, such as emoji
        tw("b5", "", 1), tw("mo", "", 1)
        ok = _tt["b5"].getBestCmap().keys() & _tt["mo"].getBestCmap().keys()
        return " ".join("".join(c if ord(c) in ok else " " for c in s or "").split())
    try:
        u = _get(f"https://api.github.com/users/{USER}")
        rp = _get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&sort=pushed")
        new = dict(company=clean(u["company"]).lstrip("@"), repos={r["name"]: (clean(r["description"]), r.get("topics") or []) for r in rp})
        if clean(u["location"]):
            new["location"] = clean(u["location"])
        bio = [p for p in map(clean, re.split(r"[|\n]", u["bio"] or "")) if p]
        if bio:  # "Full Stack Web Developer at @selorax | React · Next.js" → role, then the rest
            new.update(role=re.sub(r"\s+(at\s+|@\s*)@?\S+$", "", bio[0]), bio=bio[1:])
        ME.update(new)
        print("  profile: live")
    except Exception as e:
        print(f"  profile: as written in render.py ({type(e).__name__})")


def _calendar(query=""):
    """(date, count) for each day on the public contributions page; the last 12 months unless query picks a range."""
    html = _get(f"https://github.com/users/{USER}/contributions{query}", js=False)
    ids = dict(re.findall(r'data-date="([0-9-]+)" id="(contribution-day-component-[0-9-]+)"', html))
    tips = {m.group(1): m.group(2) for m in re.finditer(r'for="(contribution-day-component-[0-9-]+)"[^>]*>([^<]*)', html)}
    days = []
    for d in sorted(ids):
        m = re.match(r"\s*(\d+) contribution", tips.get(ids[d], ""))
        days.append((d, int(m.group(1)) if m else 0))
    return days


def load_public():
    """No token needed: public REST API + the public contributions calendar page."""
    u = _get(f"https://api.github.com/users/{USER}")
    rp = [r for r in _get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]
    days = _calendar()
    if len(days) < 300:
        raise RuntimeError("calendar not parsed")
    life = lifetime(d for y in range(int(u["created_at"][:4]), dt.date.today().year + 1)
                    for d in _calendar(f"?from={y}-01-01&to={y}-12-31"))
    colors = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#663399", "Python": "#3572A5",
              "SCSS": "#c6538c", "Rust": "#dea584", "Swift": "#F05138", "PowerShell": "#012456", "Shell": "#89e051", "Dockerfile": "#384d54", "PLpgSQL": "#336790", "Jupyter Notebook": "#DA5B0B"}
    langs = {}
    for r in rp:
        try:
            for k, v in _get(r["languages_url"]).items():
                langs[k] = langs.get(k, 0) + v
        except Exception:  # a partial count would show wrong percentages, so keep the last complete one
            old = json.loads(CACHE.read_text(encoding="utf-8"))["langs"] if CACHE.exists() else []
            langs = {k: v for k, v, _ in old}
            break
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
    return dict(days=days, total=total, **life, commits=commits, prs=prs, issues=issues, repos=len(rp),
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


def _tint_avatar_bg(im, base=BG, glow=TANG):
    """Replace smooth neutral-gray studio backdrop with a radial glow over the base colour."""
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
    bg_c = tuple(int(base.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    ac_c = tuple(int(glow.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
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
    out = []
    for tinted in (_tint_avatar_bg(im), _tint_avatar_bg(im, "#D3E6FF", "#9CC8FF")):  # dark mode, light mode
        b = io.BytesIO()
        tinted.save(b, "JPEG", quality=86, optimize=True)
        out.append(("data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode(), tinted))
    return out, live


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
    photos, live = load_avatar()
    src = photos[0][0]
    cx, cy, R = 300, 288, 150
    D = 14  # seconds per assemble → hold → dissolve loop
    # mosaic tiles sampled from the photo
    N = 24
    cell = 2 * R / N

    def mosaic(im):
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
        return tiles

    tiles, light_tiles = (mosaic(im) for _, im in photos)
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
    at = ME["company"]
    roles = [ME["role"], *ME["bio"], "Building AI-powered products"] + ([f"Shipping at {at}"] if at else [])
    roles = [r for r in roles if tw("mo", r, 22) < W - 60 - x0] or ["Building AI-powered products"]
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
    chips = [("pin", ME["location"]), ("cap", ME["role"] + (f" @ {at}" if at else "")), ("bolt", "Learning: System Design · Docker · AI-powered Dev")]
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
    faces = (src, photos[1][0])
    doc("01-header.svg", W, H, body, css, fonts=("b5", "b8", "mo"), swap=[faces, (tiles, light_tiles)])
    return faces


# ─────────── 02 · ABOUT as a live chat (minimal glass bubbles over a dotted, softly lit backdrop) ───────────
def about(faces):
    avatar_src = faces[0]
    W, H = 1280, 716
    msgs = [
        ("in", "Hey! Quick intro?"),
        ("out", f"Hi, I’m Fardin — {'an' if ME['role'][0] in 'AEIOaeio' else 'a'} {ME['role']}{' at ' + ME['company'] if ME['company'] else ''}, based in {ME['location'].split(',')[0]}."),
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
        css += (f".d{k}{{opacity:0;animation:d{k} {D}s @start@ infinite}}@keyframes d{k}{{0%,{p_dots:.2f}%{{opacity:0}}{p_dots + .5:.2f}%,{p_show - .3:.2f}%{{opacity:1}}{p_show:.2f}%,100%{{opacity:0}}}}"
                f".m{k}{{transform-box:fill-box;transform-origin:{'right' if out else 'left'} bottom;animation:m{k} {D}s cubic-bezier(.34,1.56,.64,1) @start@ infinite}}"
                f"@keyframes m{k}{{0%,{p_show:.2f}%{{opacity:0;transform:scale(.6) translateY(10px)}}{p_show + 2.5:.2f}%,93%{{opacity:1;transform:none}}97%,100%{{opacity:0;transform:none}}}}")
        y += bh + 14
        t += 1.1 + len(txt) * .025
    css = css.replace("@start@", f"{-(p_show + 2.6) / 100 * D:.1f}s")  # open just after the last message lands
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
    doc("02-about.svg", W, H, body, css, fonts=("b5", "b7", "mo", "si"), swap=[faces])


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


# ─────────── shared look of the stats / languages / activity / right-now / repo cards ───────────
# These cards are drawn in real README pixels (1012 wide, or 498 for the side-by-side pairs), so 8 here is 8px.
TILE, EDGE, SOFT, BODY = "#10151C", "#232A33", "#98A3B0", "#B7C0CB"
BLUE, GREEN, GOLD, VIOLET, CORAL, CYAN = "#58A6FF", "#4ADE94", "#FFC24B", "#B69CFF", "#FF8A65", "#4FD8F0"

GLYPHS = {  # 24px line icons
    "commit": '<circle cx="12" cy="12" r="4"/><path d="M2 12h6M16 12h6"/>',
    "pr": '<circle cx="6" cy="5" r="2.6"/><circle cx="6" cy="19" r="2.6"/><circle cx="18" cy="19" r="2.6"/><path d="M6 7.6v8.8M18 16.4V9a4 4 0 0 0-4-4h-3M13.5 2.5L11 5l2.5 2.5"/>',
    "star": '<path d="M12 3l2.8 5.8 6.2.9-4.5 4.4 1.1 6.3L12 17.4l-5.6 3 1.1-6.3L3 9.7l6.2-.9z"/>',
    "code": '<path d="M8 6l-6 6 6 6M16 6l6 6-6 6"/>',
    "pulse": '<path d="M2 12h4l3-8 5 16 3-8h5"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "flame": '<path d="M12 2c1 4 6 6 6 12a6 6 0 0 1-12 0c0-2 1-3.5 2-4.5 0 2 1 3 2 3 1.5-3 0-6 2-10.5z"/>',
    "nodes": '<rect x="8.5" y="2" width="7" height="6" rx="1.5"/><rect x="2" y="16" width="7" height="6" rx="1.5"/><rect x="15" y="16" width="7" height="6" rx="1.5"/><path d="M12 8v4M5.5 16v-4h13v4"/>',
    "server": '<rect x="3" y="3" width="18" height="7" rx="2"/><rect x="3" y="14" width="18" height="7" rx="2"/><path d="M7 6.5h.01M7 17.5h.01"/>',
    "spark": '<path d="M12 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2z"/>',
    "trophy": '<path d="M7 4h10v6a5 5 0 0 1-10 0zM7 6H3.5c0 3 1 5 3.9 5.3M17 6h3.5c0 3-1 5-3.9 5.3M12 15v4M8 20.5h8"/>',
    "arrow": '<path d="M6 18L18 6M8 6h10v10"/>',
}


def line_icon(name, x, y, size, col, sw=1.8):
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" stroke="{col}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round">{GLYPHS[name]}</g>')


def label(x, y, s, size=15, col=SOFT, wt=500, anchor="start", ls=0.0, extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    sp = f' letter-spacing="{ls:.2f}"' if ls else ""
    return f'<text x="{x:.1f}" y="{y:.1f}"{a} class="b" font-weight="{wt}" font-size="{size:g}"{sp} fill="{col}"{extra}>{esc(s)}</text>'


def tile(w, h, title=None, ico=None, col=BLUE, x=36, y=43):
    """card background, lit from the top edge, with an icon + title"""
    s = (f'<defs><linearGradient id="edge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3F4A58"/>'
         f'<stop offset=".2" stop-color="{EDGE}"/></linearGradient></defs>'
         f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="8" fill="{TILE}" stroke="url(#edge)"/>')
    if title:
        s += line_icon(ico, x, y - 10, 20, col) + label(x + 31, y + 6, title, 17, TEXT, 700)
    return s


def wrap(key, s, size, width):
    lines, cur = [], ""
    for wd in s.split():
        if cur and tw(key, f"{cur} {wd}", size) > width:
            lines.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}".strip()
    lines.append(cur)
    if len(lines) > 1 and " " not in cur:  # never leave one word alone on the last line
        tighter = wrap(key, s, size, width - 8)
        return tighter if len(tighter) == len(lines) else lines
    return lines


FLOW_CSS = ".flow{animation:flow 4s linear infinite}@keyframes flow{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"


# ─────────── 04 · STATS beside a git graph + LANGUAGES as 100 ticks ───────────
def stats_card(st):
    W, H = 498, 372
    body = tile(W, H, "GitHub Stats", "commit", GREEN)
    # decorative git graph: commits travelling down three branches
    branches = [("M0 0V372", BLUE), ("M0 45C0 90 50 79 50 124V214C50 270 0 259 0 304", VIOLET), ("M50 135C50 169 98 163 98 203V372", GREEN)]
    g = ""
    for i, (d, c) in enumerate(branches):
        g += (f'<path d="{d}" stroke="{c}" stroke-opacity=".45" stroke-width="2"/>'
              f'<path d="{d}" pathLength="100" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-dasharray="7 93" class="flow" style="animation-delay:{-i * 1.3:.1f}s"/>')
    for x, y, c in [(0, 45, BLUE), (50, 126, VIOLET), (0, 169, BLUE), (50, 200, VIOLET), (98, 221, GREEN), (0, 304, BLUE), (98, 295, GREEN)]:
        g += f'<circle cx="{x}" cy="{y}" r="6" fill="{TILE}" stroke="{c}" stroke-width="2.6"/>'
    body += f'<g transform="translate(362 0)">{g}</g>'
    num = f"{st['commits']:,}"
    size = min(108, 108 * 290 / tw("b5", num, 108, -5))
    body += label(34, 176, num, round(size, 1), TEXT, 500, ls=-.046 * size)
    what = ("public commits, all time" if not st.get("yearly") else "commits + private work, last 12 months" if st.get("private")
            else "commits in the last 12 months")
    body += label(36, 220, what, 16)
    for k, (v, lab, ic, c) in enumerate([(st["prs"], "pull requests", "pr", VIOLET), (st["stars"], "stars", "star", GOLD)]):
        y = 291 + k * 41
        n = f"{v:,}"
        body += line_icon(ic, 36, y - 21, 23, c) + label(69, y, n, 28, TEXT, 500, ls=-.8) + label(69 + tw("b5", n, 28, -.8) + 10, y - 1, lab, 15.5)
    doc("04-stats.svg", W, H, body, FLOW_CSS, fonts=("b5", "b7"), pad=6)


LANG_ICONS = {"TypeScript": "typescript", "JavaScript": "javascript", "Python": "python", "HTML": "html5", "CSS": "css", "Go": "go",
              "Java": "openjdk", "C++": "cplusplus", "Dockerfile": "docker", "Solidity": "solidity", "Vue": "vuedotjs"}


def langs_card(st):
    W, H = 498, 372
    langs = [(n, v, shade(c, 1.35 if _lum(c) < .32 else 1.18) if _lum(c) < .5 else c) for n, v, c in st["langs"][:7]]
    tot = sum(v for _, v, _ in langs) or 1
    body = tile(W, H, "Most Used Languages", "code", CYAN)
    # one tick per percent; largest remainders make it exactly 100
    pct = [100 * v / tot for _, v, _ in langs]
    ticks = [int(p) for p in pct]
    for k in sorted(range(len(pct)), key=lambda k: ticks[k] - pct[k])[:100 - sum(ticks)]:
        ticks[k] += 1
    cols = [c for (_, _, c), t in zip(langs, ticks) for _ in range(t)]
    for k, c in enumerate(cols):
        body += f'<rect x="{36 + k * 4.278:.1f}" y="78" width="2.4" height="72" rx="1.2" fill="{c}" class="tick" style="animation-delay:{k * .03 - 4:.2f}s"/>'

    def logo(n, c, x, y, z):
        if n in LANG_ICONS:
            return icon(LANG_ICONS[n], x, y, z, c)
        return (f'<rect x="{x}" y="{y}" width="{z}" height="{z}" rx="{z * .2:.1f}" fill="{c}"/>'
                + label(x + z / 2, y + z * .71, n[:2], z * .56, INK, 700, "middle"))

    for k, ((n, _, c), p) in enumerate(zip(langs, pct)):
        if k < 2:
            y = 196 + k * 38
            body += logo(n, c, 36, y - 20, 26) + label(75, y, n, 23, TEXT, 500, ls=-.4) + label(W - 36, y, f"{p:.1f}%", 23, c, 500, "end", -.4)
        else:
            x, y = 36 + (k - 2) % 2 * 230, 279 + (k - 2) // 2 * 29
            body += logo(n, c, x, y - 14, 18) + label(x + 28, y, n, 15.5, TEXT) + label(x + 196, y, f"{p:.1f}%", 15, SOFT, 500, "end")
    if st["sample"]:
        body += label(W - 36, 48, "sample data", 13, SOFT, 500, "end")
    css = ".tick{animation:tick 4s ease-in-out infinite}@keyframes tick{0%,24%,100%{opacity:1}12%{opacity:.35}}"
    doc("04-languages.svg", W, H, body, css, fonts=("b5", "b7"), pad=6)


# ─────────── 05 · STREAK: every day of the record is a tick, and the current streak burns along it ───────────
def streak_card(st):
    W, H = 1012, 250
    days = st["days"][-365:]
    cur, cs, ce, longest, ls, le = streaks(days)
    fire, gold = "#FF8A3D", "#FFD45C"
    when = lambda d: (lambda x: f"{x.day} {x:%b}")(dt.date.fromisoformat(d)) if d else "—"
    span = lambda a, b: when(a) if a == b else f"{when(a)} to {when(b)}"
    body = tile(W, H)
    # flame with rising embers
    embers = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{gold}" opacity="0" class="ember" style="animation-delay:{d}s"/>'
                     for x, y, r, d in [(34, 40, 2.2, 0), (62, 34, 1.8, .9), (74, 48, 2.4, 1.6), (45, 26, 1.6, 2.2)])
    body += (f'<g transform="translate(26 24) scale(1.04)" opacity="{1 if cur else .35}">{embers if cur else ""}'
             f'<path d="M50 4C56 26 84 38 84 72A34 34 0 0 1 16 72C16 56 24 46 32 36C34 46 38 52 45 54C42 36 42 18 50 4Z" fill="#F4602A" class="f1"/>'
             f'<path d="M52 38C56 53 71 59 71 78A21 21 0 0 1 29 78C29 68 35 62 40 56C42 62 45 65 49 66C48 56 48 47 52 38Z" fill="{fire}" class="f2"/>'
             f'<path d="M50 66C53 74 60 78 60 87A10 10 0 0 1 40 87C40 79 46 76 50 66Z" fill="{gold}" class="f3"/></g>')
    num = str(cur)
    body += label(130, 122, num, 104, TEXT, 500, ls=-5)
    x = 130 + tw("b5", num, 104, -5) + 16
    body += label(x, 92, "Current Streak", 19, fire, 700) + label(x, 116, f"days, {span(cs, ce)}" if cur > 1 else f"day, {when(cs)}" if cur else "start one today", 15.5)
    # the two totals (an old cache has no lifetime figure, so fall back to the last 12 months)
    first = st.get("first")
    total, since = ((st["lifetime"], f"lifetime, since {when(first)} {first[:4]}") if first
                    else (st["total"], "in the last 12 months"))
    for x, ic, c, v, lab, sub in [(520, "pulse", CYAN, f"{total:,}", "Total Contributions", since),
                                  (772, "trophy", GOLD, str(longest), "Longest Streak", f"days, {span(ls, le)}")]:
        body += (line_icon(ic, x, 52, 24, c) + label(x + 36, 75, v, 40, TEXT, 500, ls=-1.6)
                 + label(x + 37, 101, lab, 16, TEXT, 700) + label(x + 37, 123, sub, 15))
    # one tick per day of the record
    n = max(longest, 1)
    step = 932 / n
    w = min(9, step * .6)
    gap = (932 - w) / max(n - 1, 1)
    for i in range(n):
        lit = i < cur
        c = f'url(#burn)' if lit else "#2A2320"
        body += f'<rect x="{40 + i * gap:.1f}" y="164" width="{w:.1f}" height="32" rx="{min(3, w / 2):.1f}" fill="{c}"'
        body += f' class="lit" style="animation-delay:{i * .12:.2f}s"/>' if lit else "/>"
    body += (f'<defs><linearGradient id="burn" gradientUnits="userSpaceOnUse" x1="0" y1="164" x2="0" y2="196"><stop offset="0" stop-color="{gold}"/><stop offset="1" stop-color="#F4602A"/></linearGradient></defs>'
             f'<rect x="40" y="164" width="{w:.1f}" height="32" rx="{min(3, w / 2):.1f}" fill="{gold}" opacity="0" class="run"/>')
    left = longest - cur
    body += label(40, 224, f"{left} more {'day' if left == 1 else 'days'} to match the record" if left else "This is the longest streak yet", 15)
    body += label(W - 40, 224, f"{longest} days", 15, GOLD, 700, "end")
    css = (".f1,.f2,.f3{transform-box:fill-box;transform-origin:50% 100%}.f1{animation:f1 1.7s ease-in-out infinite}.f2{animation:f2 1.3s ease-in-out infinite}.f3{animation:f1 .9s ease-in-out infinite}"
           "@keyframes f1{50%{transform:scale(1.04,.95) skewX(2deg)}}@keyframes f2{50%{transform:scale(.95,1.07) skewX(-3deg)}}"
           ".ember{animation:ember 2.8s ease-out infinite}@keyframes ember{0%{transform:none;opacity:0}15%{opacity:.9}100%{transform:translate(6px,-34px);opacity:0}}"
           ".lit{animation:lit 2.4s ease-in-out infinite}@keyframes lit{50%{opacity:.65}}"
           f".run{{animation:run 5s steps({max(n - 1, 1)}) infinite}}@keyframes run{{from{{transform:none;opacity:.6}}to{{transform:translateX({932 - w:.1f}px);opacity:.3}}}}")
    doc("05-streak.svg", W, H, body, css, fonts=("b5", "b7"))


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


# ─────────── 07 · ACTIVITY: one bar a day, the best day in gold ───────────
def activity(st):
    W, H = 1012, 318
    days = st["days"][-60:]
    vals = [c for _, c in days]
    n, mx, total, active = len(vals), max(vals) or 1, sum(vals), sum(1 for v in vals if v)
    x0, step, base, ht = 40, 932 / len(vals), 270, 136
    px = lambda i: x0 + (i + .5) * step
    top = lambda i: base - ht * vals[i] / mx
    when = lambda i: (lambda d: f"{d.day} {d:%b}")(dt.date.fromisoformat(days[i][0]))
    body = tile(W, H, "Contribution Activity", "pulse", CYAN, x=40, y=38)
    num = f"{total:,}"
    body += label(38, 109, num, 60, TEXT, 500, ls=-2.6)
    tx = 38 + tw("b5", num, 60, -2.6) + 18

    def chip(y, lead, s, c):
        """a line of text ending in a highlighted phrase"""
        x, w = tx + tw("b5", lead + " ", 16), tw("b7", s, 16)
        return (label(tx, y, lead, 16) + f'<rect x="{x + 1:.1f}" y="{y - 15.5}" width="{w + 14:.1f}" height="21" rx="4" fill="{c}" fill-opacity=".16"/>'
                + label(x + 8, y, s, 16, c, 700))

    body += chip(84, "contributions in the last", f"{n} days", CYAN) + chip(109, "active on", f"{active} of them", GREEN)
    body += (f'<defs><linearGradient id="cool" gradientUnits="userSpaceOnUse" x1="0" y1="{base - ht + 18}" x2="0" y2="{base}"><stop offset="0" stop-color="#7CF5C4"/>'
             f'<stop offset=".5" stop-color="#2FB8EE"/><stop offset="1" stop-color="{TANG}"/></linearGradient>'
             f'<linearGradient id="gold" gradientUnits="userSpaceOnUse" x1="0" y1="{base - ht}" x2="0" y2="{base}"><stop offset="0" stop-color="#FFE29A"/><stop offset="1" stop-color="#F08A2C"/></linearGradient></defs>')
    pk = max(range(n), key=lambda i: vals[i])
    for i, v in enumerate(vals):
        if v:
            h = max(ht * v / mx, 5)
            body += (f'<rect x="{px(i) - 3.5:.1f}" y="{base - h:.1f}" width="7" height="{h:.1f}" rx="{min(3.5, h / 2):.1f}" fill="url(#{"gold" if i == pk else "cool"})" '
                     f'class="day" style="animation-delay:{i * .018:.2f}s"/>')
        else:
            body += f'<circle cx="{px(i):.1f}" cy="{base - 2.5}" r="2" fill="#4A5563"/>'
    for i in range(0, n, 7):
        body += label(px(i) - 3.5, base + 30, when(i), 14)

    def side(i, room):
        """which side of bar i has room for a label: -1 left, 1 right, 0 neither"""
        for s in (-1, 1):
            near = [i + s * k for k in range(1, 2 + int(room / step))]
            if all(0 <= j < n and top(j) > top(i) + 42 for j in near):
                return s
        return 0

    if vals[pk]:
        s, num = side(pk, 66), str(vals[pk])
        if s:
            a, x = ("end" if s < 0 else "start"), px(pk) + s * 13
            fx = x + s * (tw("b7", num, 17) + 8) - (19 if s < 0 else 0)
            body += label(x, top(pk) + 16, num, 17, TEXT, 700, a) + label(x, top(pk) + 35, when(pk), 14, SOFT, 500, a) + line_icon("flame", fx, top(pk) + .5, 19, GOLD, 2)
        else:  # neighbours are just as tall: one line above the bar instead
            nw = tw("b7", num, 17)
            wd = 25 + nw + 7 + tw("b5", when(pk), 14)
            x = min(max(px(pk) - wd / 2, x0), W - 40 - wd)
            if x > tx + 270:  # further left it would run into the headline; the gold bar speaks for itself
                body += line_icon("flame", x, top(pk) - 30, 19, GOLD, 2) + label(x + 25, top(pk) - 14, num, 17, TEXT, 700) + label(x + 32 + nw, top(pk) - 14, when(pk), 14)
        body += f'<circle cx="{px(pk):.1f}" cy="{top(pk) + 3.5:.1f}" r="7" stroke="{GOLD}" stroke-width="2" class="ring"/>'
        # the runner-up, when it is far enough from the peak and has room
        rest = [i for i in range(n) if abs(i - pk) > 9 and vals[i] > mx * .3]
        if rest:
            i = max(rest, key=lambda i: vals[i])
            s = side(i, 46)
            if s:
                a, x = ("end" if s < 0 else "start"), px(i) + s * 13
                body += label(x, top(i) + 16, str(vals[i]), 17, TEXT, 700, a) + label(x, top(i) + 35, when(i), 14, SOFT, 500, a)
    css = (".day{transform-box:fill-box;transform-origin:bottom;animation:day .9s cubic-bezier(.16,1,.3,1) backwards}@keyframes day{from{transform:scaleY(.02)}}"
           ".ring{transform-box:fill-box;transform-origin:center;animation:ring 2.2s ease-out infinite}@keyframes ring{from{transform:scale(.6);opacity:1}to{transform:scale(2.4);opacity:0}}")
    doc("07-activity.svg", W, H, body, css, fonts=("b5", "b7"))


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


# ─────────── 10 · RIGHT NOW: the stack as a running system ───────────
def coding(st):
    W, H = 1012, 368
    body = tile(W, H, "Right Now", "bolt", GOLD, x=40) + label(W - 40, 49, f"Full stack at {ME['company']}" if ME["company"] else ME["role"], 16.5, SOFT, 500, "end")

    def wire(x, y, w, c, delay):
        return (f'<path d="M{x} {y}h{w}" stroke="{c}" stroke-opacity=".55" stroke-width="2"/>'
                f'<circle cx="{x + w / 2}" cy="{y}" r="4.5" fill="{c}" class="go{w}" style="animation-delay:{delay}s"/>')

    # both ends: repos in, deploys out
    body += icon("github", 40, 124, 26, TEXT) + label(38, 208, str(st["repos"]), 60, TEXT, 500, ls=-2.6) + label(40, 242, "public repos", 15.5)
    body += icon("vercel", 867, 124, 26, TEXT) + label(865, 208, f"{st.get('live') or 20}+", 60, TEXT, 500, ls=-2.6)
    body += (f'<circle cx="871" cy="237" r="4" fill="{GREEN}"/><circle cx="871" cy="237" r="4" stroke="{GREEN}" stroke-width="1.5" class="live"/>'
             + label(883, 242, "live deploys", 15.5))
    body += wire(151, 203, 50, BLUE, 0) + wire(803, 203, 50, GREEN, 1.5)
    body += label(210, 115, "Main stack:", 15.5) + label(210 + tw("b5", "Main stack: ", 15.5), 115, "MERN", 15.5, TEXT, 700)
    dw = tw("b7", "Docker", 15.5)
    ex = 794 - dw - tw("b5", "Exploring: ", 15.5)
    body += label(794, 115, "Docker", 15.5, TEXT, 700, "end") + label(ex, 115, "Exploring:", 15.5) + icon("docker", round(ex - 34), 98, 24, "#6E9BFF")
    nodes = [(("react", "nextdotjs", "typescript"), "React", "Next.js, TypeScript", "#61DAFB", "#10232E"),
             (("nodedotjs", "express"), "Node.js", "Express", "#7BC96F", "#15261C"),
             (("mongodb",), "MongoDB", "Database", "#4DB6A0", "#112724")]
    for k, (ics, name, sub, c, bg) in enumerate(nodes):
        x = 210 + k * 203
        body += (f'<rect x="{x}" y="138" width="178" height="130" rx="8" fill="{bg}" stroke="{c}" stroke-opacity=".4" stroke-width="1.5"/>'
                 f'<rect x="{x}" y="138" width="178" height="130" rx="8" stroke="{c}" stroke-width="2" opacity="0" class="on" style="animation-delay:{k * .5}s"/>'
                 + "".join(icon(s, x + 18 + i * 44, 157, 32) for i, s in enumerate(ics))
                 + label(x + 18, 225, name, 20, TEXT, 500, ls=-.3) + label(x + 18, 247, sub, 14.5, "#A9B4C0"))
        if k < 2:
            body += wire(x + 178, 203, 25, c, .5 + k * .5)
    x = 40
    for ic, c, s in [("nodes", VIOLET, "System design"), ("server", CYAN, "Backend architecture"), ("spark", CORAL, "AI-powered development")]:
        body += line_icon(ic, x, 315, 20, c) + label(x + 29, 331, s, 16, BODY)
        x += 29 + tw("b5", s, 16) + 32
    body += label(W - 40, 331, "Open to collabs!", 16, GREEN, 700, "end")
    css = ("".join(f".go{w}{{animation:go{w} 2s linear infinite}}@keyframes go{w}{{from{{transform:translateX(-{w / 2}px);opacity:0}}20%,80%{{opacity:1}}to{{transform:translateX({w / 2}px);opacity:0}}}}" for w in (50, 25))
           + ".on{animation:on 2s ease-in-out infinite}@keyframes on{0%,40%,100%{opacity:0}15%{opacity:1}}"
           ".live{transform-box:fill-box;transform-origin:center;animation:live 1.8s ease-out infinite}@keyframes live{from{transform:scale(1);opacity:.9}to{transform:scale(2.8);opacity:0}}")
    doc("10-coding.svg", W, H, body, css, fonts=("b5", "b7"))


# ─────────── 11 · REPO CARDS: each with its own colour and moving artwork (120 × 160) ───────────
# "গল্প" (story), outlined from Noto Serif Bengali SemiBold (OFL) so it needs no font; 1 unit = 1em, centred on x = 0
GOLPO = "M-0.133 0.031 -0.203 -0.002L-0.203 -0.408L-0.188 -0.345C-0.213 -0.396 -0.237 -0.435 -0.261 -0.463 -0.285 -0.491 -0.308 -0.511 -0.330 -0.521 -0.353 -0.532 -0.376 -0.538 -0.399 -0.538 -0.415 -0.538 -0.432 -0.534 -0.448 -0.526 -0.464 -0.519 -0.479 -0.507 -0.493 -0.492 -0.507 -0.476 -0.521 -0.456 -0.532 -0.432L-0.552 -0.452C-0.540 -0.459 -0.525 -0.465 -0.508 -0.472 -0.490 -0.479 -0.468 -0.482 -0.444 -0.482 -0.404 -0.482 -0.373 -0.469 -0.351 -0.444 -0.328 -0.419 -0.317 -0.389 -0.317 -0.353 -0.317 -0.327 -0.323 -0.302 -0.333 -0.278 -0.343 -0.254 -0.360 -0.231 -0.384 -0.210 -0.407 -0.188 -0.438 -0.167 -0.478 -0.146L-0.547 -0.258C-0.501 -0.273 -0.466 -0.290 -0.441 -0.309 -0.416 -0.327 -0.403 -0.347 -0.403 -0.369 -0.403 -0.385 -0.408 -0.397 -0.418 -0.406 -0.427 -0.415 -0.441 -0.419 -0.459 -0.419 -0.480 -0.419 -0.501 -0.414 -0.522 -0.405 -0.542 -0.396 -0.563 -0.383 -0.584 -0.367L-0.668 -0.450C-0.633 -0.514 -0.596 -0.560 -0.554 -0.589 -0.512 -0.618 -0.469 -0.632 -0.425 -0.632 -0.395 -0.632 -0.365 -0.625 -0.337 -0.611 -0.309 -0.597 -0.282 -0.575 -0.256 -0.545 -0.230 -0.515 -0.206 -0.476 -0.183 -0.429L-0.194 -0.428C-0.196 -0.443 -0.197 -0.459 -0.198 -0.476 -0.200 -0.493 -0.201 -0.511 -0.202 -0.529 -0.202 -0.547 -0.203 -0.564 -0.203 -0.581L-0.203 -0.705L-0.196 -0.707 -0.138 -0.673 -0.131 -0.622L-0.054 -0.622L-0.015 -0.558L-0.127 -0.558L-0.127 0.030L-0.133 0.031ZM0.545 0.243 0.489 0.207C0.473 0.143 0.453 0.090 0.430 0.049 0.408 0.008 0.384 -0.023 0.359 -0.044 0.334 -0.064 0.309 -0.074 0.284 -0.074 0.270 -0.074 0.257 -0.071 0.243 -0.065 0.230 -0.059 0.218 -0.050 0.205 -0.037 0.193 -0.025 0.182 -0.010 0.172 0.009L0.118 -0.007C0.125 -0.014 0.136 -0.019 0.149 -0.023 0.162 -0.027 0.175 -0.029 0.188 -0.029 0.212 -0.029 0.231 -0.023 0.246 -0.010 0.262 0.003 0.269 0.022 0.269 0.049 0.269 0.062 0.267 0.075 0.263 0.087 0.259 0.099 0.254 0.110 0.248 0.121L0.231 0.095 0.386 -0.053 0.455 0.027 0.241 0.221 0.166 0.139C0.176 0.134 0.185 0.128 0.193 0.121 0.201 0.115 0.208 0.108 0.213 0.100 0.218 0.092 0.220 0.083 0.220 0.073 0.220 0.060 0.216 0.050 0.208 0.044 0.200 0.038 0.190 0.035 0.179 0.035 0.166 0.035 0.154 0.038 0.142 0.042 0.131 0.048 0.121 0.054 0.112 0.062L0.032 -0.017C0.053 -0.052 0.077 -0.080 0.103 -0.101 0.129 -0.122 0.155 -0.138 0.181 -0.148 0.207 -0.158 0.231 -0.163 0.252 -0.163 0.289 -0.163 0.323 -0.154 0.354 -0.135 0.385 -0.117 0.413 -0.090 0.437 -0.054 0.462 -0.018 0.483 0.028 0.500 0.083L0.491 0.104C0.489 0.082 0.486 0.060 0.483 0.038 0.481 0.017 0.479 -0.005 0.477 -0.027 0.475 -0.049 0.474 -0.071 0.474 -0.092L0.474 -0.326L0.483 -0.266C0.471 -0.315 0.456 -0.349 0.440 -0.368 0.424 -0.387 0.406 -0.397 0.386 -0.397 0.369 -0.397 0.355 -0.390 0.343 -0.375 0.332 -0.360 0.327 -0.337 0.327 -0.304L0.299 -0.313C0.288 -0.344 0.271 -0.367 0.247 -0.382 0.224 -0.397 0.198 -0.405 0.168 -0.405 0.135 -0.405 0.110 -0.397 0.092 -0.382 0.074 -0.366 0.065 -0.345 0.065 -0.318 0.065 -0.302 0.068 -0.289 0.073 -0.277 0.078 -0.266 0.085 -0.258 0.094 -0.252 0.104 -0.246 0.114 -0.243 0.125 -0.243 0.130 -0.243 0.135 -0.243 0.141 -0.244 0.147 -0.245 0.152 -0.245 0.157 -0.246L0.121 -0.208C0.114 -0.215 0.109 -0.224 0.105 -0.233 0.102 -0.242 0.101 -0.252 0.101 -0.263 0.101 -0.287 0.108 -0.306 0.122 -0.319 0.137 -0.332 0.155 -0.339 0.177 -0.339 0.202 -0.339 0.222 -0.331 0.237 -0.316 0.253 -0.300 0.261 -0.279 0.261 -0.253 0.261 -0.225 0.252 -0.203 0.234 -0.187 0.216 -0.171 0.192 -0.163 0.161 -0.163 0.129 -0.163 0.101 -0.170 0.075 -0.185 0.049 -0.200 0.028 -0.222 0.012 -0.250 -0.004 -0.279 -0.011 -0.313 -0.011 -0.354 -0.011 -0.406 0.002 -0.447 0.030 -0.478 0.058 -0.509 0.093 -0.524 0.136 -0.524 0.165 -0.524 0.190 -0.518 0.210 -0.507 0.231 -0.495 0.248 -0.479 0.262 -0.460 0.276 -0.441 0.285 -0.419 0.291 -0.395L0.276 -0.390C0.275 -0.432 0.282 -0.464 0.298 -0.486 0.314 -0.509 0.335 -0.520 0.358 -0.520 0.376 -0.520 0.392 -0.514 0.408 -0.501 0.424 -0.489 0.438 -0.471 0.452 -0.447 0.466 -0.424 0.478 -0.394 0.489 -0.358L0.485 -0.348C0.482 -0.373 0.479 -0.396 0.477 -0.417 0.475 -0.439 0.474 -0.463 0.474 -0.489L0.474 -0.558L-0.041 -0.558L-0.080 -0.622L0.627 -0.622L0.668 -0.558L0.552 -0.558L0.552 0.241L0.545 0.243Z"


def art_chat(c, bg):
    s = "".join(f'<path d="M60 {77 + o * 9}l43 16-43 16-43-16z" fill="{bg}" stroke="{c}" stroke-opacity="{1 if o == 0 else .5}" stroke-width="1.4" class="sheet" style="animation-delay:{o * .12:.2f}s"/>'
                for o in (4, 3, 2, 1, 0))
    s += f'<rect x="30" y="30" width="60" height="27" rx="8" fill="{c}"/><path d="M60 62v22" stroke="{c}" stroke-width="1.8" stroke-dasharray="2 5" stroke-linecap="round"/>'
    return s + "".join(f'<circle cx="{x}" cy="43.5" r="2.8" fill="{bg}" class="typing" style="animation-delay:{j * .18:.2f}s"/>' for j, x in enumerate((49, 60, 71)))


def art_story(c, bg):
    return ("".join(f'<path d="M1 {y}H120" stroke="{c}" stroke-opacity=".2"/>' for y in range(17, 160, 17))
            + f'<path transform="translate(60 91) scale(56)" d="{GOLPO}" fill="{c}"/>'
              f'<path d="M22 122H98" pathLength="100" stroke="#FFE7B3" stroke-width="3" stroke-linecap="round" stroke-dasharray="100 100" class="write"/>')


def art_team(c, bg):
    def person(x, y, r, fill):
        return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/><circle cx="{x}" cy="{y - r * .22:.1f}" r="{r * .3:.1f}" fill="{bg}"/>'
                f'<path d="M{x - r * .52:.1f} {y + r * .58:.1f}a{r * .52:.1f} {r * .46:.1f} 0 0 1 {r * 1.04:.1f} 0z" fill="{bg}"/>')
    legs = [f"M60 48V80H{x}V107" for x in (23, 60, 97)]
    return ("".join(f'<path d="{d}" stroke="{c}" stroke-opacity=".4" stroke-width="1.6"/>' for d in legs)
            + "".join(f'<path d="{d}" pathLength="100" stroke="{c}" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="12 88" class="flow"/>' for d in legs)
            + person(60, 47, 18, TEXT) + "".join(person(x, 107, 14.5, c) for x in (23, 60, 97)))


def art_voice(c, bg):
    s = ""
    for i in range(15):
        h = 14 + 84 * math.exp(-1.9 * ((i - 7) / 7) ** 2) * (.55 + .45 * abs(math.sin(i * 1.9 + .6)))
        col = "#F4EFFF" if abs(i - 7) < 2 else c if abs(i - 7) < 5 else shade(c, .7)
        s += f'<rect x="{58.2 + (i - 7) * 7.3:.1f}" y="{80 - h / 2:.1f}" width="3.6" height="{h:.1f}" rx="1.8" fill="{col}" class="voice" style="animation-delay:{-(i * 7 % 23) / 10:.1f}s"/>'
    return s


REPOS = [
    ("Alora", "Intelligent conversations for modern business — AI shop assistant with a searchable knowledge base.",
     ["nextdotjs", "postgresql", "tailwindcss", "claude"], CORAL, "#190F0D", art_chat),
    ("Tale-Forge", "Personal AI storytelling platform that learns a Bangla writing style and forges new stories.",
     ["nextdotjs", "fastapi", "postgresql", "docker"], GOLD, "#1A140A", art_story),
    ("Employee-Management-System", "Employee records, HR operations and workforce management in one dashboard.",
     ["nextdotjs", "prisma", "firebase", "tailwindcss"], GREEN, "#0B1912", art_team),
    ("Maya", "Voice-first AI desktop companion — live voice calls, screen share, desktop automation, Bangla fluent.",
     ["tauri", "javascript", "googlegemini", "ollama"], VIOLET, "#140F22", art_voice),
]
# GitHub's descriptions when the texts above were written: once one is edited on GitHub, the card follows GitHub
WRITTEN_FOR = {"Alora": "Alora — Intelligent conversations for modern business.", "Tale-Forge": "Tale Forge — Personal Storytelling AI", "Maya": "",
               "Employee-Management-System": "Employee Management System for efficient employee records, HR operations, and workforce management."}
TOPICS = {"nextjs": "nextdotjs", "next-js": "nextdotjs", "postgres": "postgresql", "tailwind": "tailwindcss", "gemini": "googlegemini"}  # topic → icon
TECH = {  # label, and a lighter logo colour where the brand one is too dark on this background
    "nextdotjs": ("Next.js", None), "postgresql": ("PostgreSQL", "#7C9BE8"), "tailwindcss": ("Tailwind", None), "claude": ("Claude", None),
    "fastapi": ("FastAPI", None), "docker": ("Docker", "#6E9BFF"), "prisma": ("Prisma", "#9AA8FF"), "firebase": ("Firebase", "#FF8A3D"),
    "tauri": ("Tauri", None), "javascript": ("JavaScript", None), "googlegemini": ("Gemini", "#A9A4FF"), "ollama": ("Ollama", None),
}


def repos():
    W, H, X = 498, 160, 139
    css = (FLOW_CSS + ".trace{animation:flow 7s linear infinite}"
           ".sheet{animation:sheet 3s ease-in-out infinite}@keyframes sheet{50%{transform:translateY(4px)}}"
           ".typing{animation:typing 1.2s ease-in-out infinite}@keyframes typing{40%{transform:translateY(-4px)}}"
           ".write{animation:write 4s ease-in-out infinite}@keyframes write{0%{stroke-dashoffset:100}55%,90%{stroke-dashoffset:0}100%{stroke-dashoffset:-100}}"
           ".voice{transform-box:fill-box;transform-origin:center;animation:voice 2.3s ease-in-out infinite}@keyframes voice{50%{transform:scaleY(.55)}}"
           ".nudge{animation:nudge 2.6s ease-in-out infinite}@keyframes nudge{30%{transform:translate(3px,-3px)}60%{transform:none}}")
    for i, (name, desc, ics, col, bg, art) in enumerate(REPOS):
        now, topics = ME["repos"].get(name, ("", []))
        if now and now != WRITTEN_FOR.get(name):
            desc = now
        tagged = list(dict.fromkeys(s for s in (TOPICS.get(t, t) for t in topics) if s in TECH))
        if len(tagged) > 1:  # topics set on the repo decide the tech row
            ics = tagged[:4]
        body = (tile(W, H) + f'<path d="M121 1H9A8 8 0 0 0 1 9V{H - 9}A8 8 0 0 0 9 {H - 1}H121Z" fill="{bg}"/><path d="M121.5 1V{H - 1}" stroke="{EDGE}"/>'
                + art(col, bg) + label(X, 38, name, 21, TEXT, 700, ls=-.5)
                + f'<g class="nudge">{line_icon("arrow", W - 35, 22, 18, col, 2.2)}</g>')
        for k, ln in enumerate(wrap("b5", desc, 14.5, W - X - 20)[:3]):
            body += label(X, 63 + k * 20.5, ln, 14.5, BODY)
        gap = 11
        size = 13.5
        need = sum(19 + tw("b5", TECH[s][0], size) for s in ics) + gap * (len(ics) - 1)
        size *= min(1, (W - X - 16) / need)
        x = X
        for s in ics:
            lab, c = TECH[s]
            body += icon(s, round(x, 1), H - 33, 14, c) + label(x + 19, H - 21.5, lab, round(size, 1), BODY)
            x += 19 + tw("b5", lab, size) + gap
        body += (f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="7.5" pathLength="100" stroke="{col}" stroke-width="2" stroke-linecap="round" '
                 f'stroke-dasharray="14 86" class="trace" style="animation-delay:{-i * 1.75:.2f}s"/>')
        doc(f"11-repo-{i + 1}.svg", W, H, body, css, fonts=("b5", "b7"), pad=6)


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
        save(f"12-link-{i + 1}-{lab.lower()}.svg", svg)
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
    load_profile()
    st = load_stats()
    achs, asample = load_achievements()
    av = header(st)
    about(av); stack(); stack_live(); stats_card(st); langs_card(st); streak_card(st)
    activity(st); achievements(achs, asample); coding(st); repos(); connect()
