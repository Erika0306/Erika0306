"""Builds README.md and its images from config.json."""
import base64, datetime as dt, json, os, re, textwrap, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
CFG = json.loads(Path("config.json").read_text(encoding="utf-8"))
USER, TOKEN = CFG["usuario"], os.getenv("GITHUB_TOKEN")
BG, CARD, FG, SOFT, PINK = "#241A2E", "#3A2C47", "#F8F4FB", "#CDBFDA", "#F59BB8"
SANS, SERIF = "system-ui,-apple-system,'Segoe UI',Ubuntu,sans-serif", "Georgia,'Times New Roman',serif"

def get(url, data=None):
    headers = {"User-Agent": "erika-space"}
    if TOKEN and url.startswith("https://api.github.com"):
        headers["Authorization"] = f"Bearer {TOKEN}"
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=30) as r:
        return r.read(), r.headers.get_content_type()

def text(x, y, s, size=18, color=FG, family=SANS, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-family="{family}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'

def svg(name, w, h, body, bg=BG):
    Path(f"assets/{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" rx="16" fill="{bg}"/>{body}</svg>', encoding="utf-8")

def header():
    try:
        raw, mime = get(f"https://github.com/{USER}.png?size=300")
        photo = f'<clipPath id="c"><circle cx="112" cy="156" r="68"/></clipPath><image href="data:{mime};base64,{base64.b64encode(raw).decode()}" x="44" y="88" width="136" height="136" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)"/>'
    except OSError as e:
        print("No photo:", e)
        path = Path("assets/header.svg")
        found = re.search(r'<clipPath id="c">.*?clip-path="url\(#c\)"/>', path.read_text(encoding="utf-8"), re.S) if path.exists() else None
        photo = found.group(0) if found else text(112, 176, CFG["name"][0], 60, PINK, SERIF, anchor="middle")
    b = text(36, 52, USER, 32, family=SERIF, weight=700) + text(804, 50, "erika.space ✧", 20, PINK, anchor="end")
    b += photo + f'<circle cx="112" cy="156" r="72" fill="none" stroke="{PINK}" stroke-width="4"/>'
    b += text(216, 132, f'{CFG["name"]}  ·  {CFG["location"]}', 26, weight=700)
    y = 170
    for row in textwrap.wrap(CFG["headline"], 52):
        b += text(216, y, row, 19, PINK)
        y += 28
    rows_text = [textwrap.wrap(p, 80) for p in CFG["about"]]
    height = 76 + sum(len(r) * 26 + 12 for r in rows_text)
    b += f'<rect x="36" y="256" width="768" height="{height}" rx="16" fill="{CARD}"/>'
    b += text(64, 298, "About me", 22, PINK, SERIF, 700)
    y = 336
    for rows in rows_text:
        for row in rows:
            b += text(64, y, row, 17)
            y += 26
        y += 12
    top = 256 + height + 64
    for i, (icon, label) in enumerate(CFG["stack"][:10]):
        x, cy = 100 + (i % 5) * 160, top + (i // 5) * 120
        data = base64.b64encode(Path(f"icons/{icon}.svg").read_bytes()).decode()
        b += f'<circle cx="{x}" cy="{cy}" r="40" fill="#F8F4FB" stroke="{PINK}" stroke-width="4"/>'
        b += f'<image href="data:image/svg+xml;base64,{data}" x="{x - 24}" y="{cy - 24}" width="48" height="48"/>'
        b += text(x, cy + 64, label, 16, SOFT, anchor="middle")
    rows = (len(CFG["stack"][:10]) + 4) // 5
    svg("header", 840, top + rows * 120 - 20, b)

def img(name, alt, url="", width="100%"):
    tag = f'<img src="assets/{name}.svg" width="{width}" alt="{escape(alt)}">'
    return f'<a href="{escape(url)}">{tag}</a>' if url else tag

def project_list():
    """Your projects from config.json first, then your newest public repos. Maximum 6."""
    mine = CFG["projects"]
    hidden = {n.lower() for n in CFG.get("hidden", []) + [USER]}
    try:
        data = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=created&direction=desc")[0])
        repos = {r["name"]: r for r in data if not r["fork"]}
    except (OSError, KeyError, ValueError) as e:
        print("Could not read GitHub, using config.json:", e)
        repos = {p["repo"]: {} for p in mine}
    names = [p["repo"] for p in mine] + list(repos)
    result = []
    for name in dict.fromkeys(names):
        if name not in repos or name.lower() in hidden:
            continue
        r, p = repos[name], next((p for p in mine if p["repo"] == name), {})
        demo = p.get("demo") or (r.get("homepage") or "").strip()
        if demo and not demo.startswith("http"):
            demo = "https://" + demo
        result.append({"repo": name, "title": p.get("title") or name, "icon": p.get("icon") or "✧",
                       "text": p.get("text") or r.get("description") or "Work in progress.",
                       "tech": p.get("tech") or r.get("language") or "", "demo": demo, "cover": p.get("cover", "")})
    return result[:6]

def projects():
    for pattern in ("reel-*.svg", "go-*.svg"):
        for old in Path("assets").glob(pattern):
            old.unlink()
    colors = [PINK, "#BFB2F0", "#A8DCCF", "#F2D58A", "#F6B59A", "#E9E2F3"]
    cells = []
    for i, p in enumerate(project_list()):
        b = f'<rect x="12" y="12" width="246" height="270" rx="14" fill="{colors[i]}"/>'
        cover = Path(p["cover"]) if p["cover"] else None
        if cover and cover.is_file():
            kind = {".png": "png", ".gif": "gif"}.get(cover.suffix.lower(), "jpeg")
            data = base64.b64encode(cover.read_bytes()).decode()
            b += f'<clipPath id="r"><rect x="12" y="12" width="246" height="270" rx="14"/></clipPath><image href="data:image/{kind};base64,{data}" x="12" y="12" width="246" height="270" preserveAspectRatio="xMidYMid slice" clip-path="url(#r)"/>'
        else:
            b += text(135, 172, p["icon"], 76, BG, anchor="middle")
        if p["demo"]:
            b += f'<rect x="24" y="24" width="112" height="30" rx="15" fill="{BG}"/>' + text(80, 44, "▶ Live demo", 13, weight=700, anchor="middle")
        title = p["title"] if len(p["title"]) <= 22 else p["title"][:21] + "…"
        b += text(20, 318, title, 21, family=SERIF, weight=700)
        for n, row in enumerate(textwrap.wrap(p["text"], 30, max_lines=3, placeholder="…")):
            b += text(20, 346 + n * 21, row, 15, SOFT)
        b += text(20, 424, p["tech"], 14, PINK, weight=700)
        top = '<path d="M0 16Q0 0 16 0H254Q270 0 270 16V440H0Z" fill="' + BG + '"/>'
        svg(f"reel-{i}", 270, 440, top + b, "none")
        repo = f"https://github.com/{USER}/{p['repo']}"
        buttons = ([("demo", "▶ Demo", p["demo"])] if p["demo"] else []) + [("code", "</> Code", repo)]
        strip = ""
        for n, (kind, label, url) in enumerate(buttons):
            w = 270 // len(buttons)
            left, right = n == 0, n == len(buttons) - 1
            base = f"M0 0H{w}V{44 if right else 60}" + (f"Q{w} 60 {w - 16} 60" if right else "") + (f"H16Q0 60 0 44Z" if left else "H0Z")
            x1, x2 = (12 if left else 4), (w - (12 if right else 4))
            shape = f'<path d="{base}" fill="{BG}"/><rect x="{x1}" y="4" width="{x2 - x1}" height="40" rx="12" fill="{PINK if kind == "demo" else CARD}"/>'
            shape += text((x1 + x2) / 2, 30, label, 16, BG if kind == "demo" else FG, weight=700, anchor="middle")
            svg(f"go-{i}-{kind}", w, 60, shape, "none")
            strip += f'<a href="{escape(url)}"><img src="assets/go-{i}-{kind}.svg" width="{100 // len(buttons)}%" align="top" alt="{p["title"]}: {kind}"></a>'
        cover_link = f'<a href="{escape(p["demo"] or repo)}"><img src="assets/reel-{i}.svg" width="100%" align="top" alt="{escape(p["title"] + ": " + p["text"])}"></a>'
        cells.append(f'<td width="33%" valign="top">{cover_link}<br>{strip}</td>')
    rows = "".join("<tr>" + "".join(cells[n:n + 3]) + "</tr>" for n in range(0, len(cells), 3))
    svg("title-projects", 840, 64, text(420, 42, "Projects ✧", 24, family=SERIF, weight=700, anchor="middle"))
    return "\n\n" + img("title-projects", "Projects") + "\n\n<table>" + rows + "</table>"

def main():
    header()
    buttons = []
    for old in Path("assets").glob("button-*.svg"):
        old.unlink()
    for i, (label, url) in enumerate(CFG["links"].items()):
        svg(f"button-{i}", 260, 48, text(130, 31, label, 18, weight=700, anchor="middle"), CARD)
        buttons.append(img(f"button-{i}", label, url, "31%"))
    alt = f'{CFG["name"]}. {CFG["headline"]}. ' + " ".join(CFG["about"])
    Path("README.md").write_text(img("header", alt) + '\n\n<p align="center">' + " ".join(buttons) + "</p>" + projects() + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
