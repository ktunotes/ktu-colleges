#!/usr/bin/env python3
"""Builds the static pages from data/colleges.json.

Run from the repository root:  python3 tools/build.py
Writes index.html, <id>.html for each college, verify.html, admin.html, privacy.html, 404.html,
sitemap.xml and robots.txt. Commit the output; GitHub Pages serves it as is.
"""
import html
import json
import re
import os
import shutil
from datetime import date
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://" + open(os.path.join(ROOT, "CNAME")).read().strip()
V = "16"  # bump to refresh cached CSS/JS
colleges = json.load(open(os.path.join(ROOT, "data", "colleges.json"), encoding="utf-8"))
DISTRICTS = ["Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha", "Kottayam", "Idukki", "Ernakulam",
             "Thrissur", "Palakkad", "Malappuram", "Kozhikode", "Wayanad", "Kannur", "Kasaragod"]
e = html.escape


TABS = [("/", "🏫", "Colleges"), ("/reviews", "⭐", "Reviews"), ("/ranking", "🏆", "Ranking"), ("/keam", "🎯", "KEAM")]
MORE = [("/compare", "⚖️ Compare colleges"), ("https://events.ktunotes.in/", "🎉 Events"), ("/qa", "💬 Q&amp;A"),
        ("/keam-cutoff", "📊 KEAM cut-offs"), ("/verify", "✅ Verify as a student"), ("https://ktunotes.in/", "📚 KTU Notes")]


def tabbar(path):
    top = path.split("#")[0]
    tabs = "".join(f'<a href="{u}"{" class=\"on\" aria-current=\"page\"" if (u == top or (u != "/" and top.startswith(u))) else ""}><i>{ic}</i><span>{n}</span></a>' for u, ic, n in TABS)
    more_on = any(top == u for u, _ in MORE)
    more = "".join(f'<a href="{u}">{t}</a>' for u, t in MORE)
    return tabs + f'<details class="tb-more"><summary{" class=\"on\"" if more_on else ""}><i>☰</i><span>More</span></summary><div class="tb-sheet">{more}</div></details>'


def page(title, desc, body, path, hero="", script="", extra_head="", body_attr=""):
    canon = SITE + path
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="KTU Campus">
<meta property="og:image" content="{SITE}/assets/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap">
<meta name="theme-color" content="#0b1b3f">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/assets/site.webmanifest">
<link rel="stylesheet" href="/assets/style.css?v={V}">
{extra_head}
</head>
<body{body_attr}>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="/"><img class="logo-img" src="/assets/logo.svg" width="40" height="40" alt=""><span>KTU Campus<small>by KTUNotes</small></span></a>
    <nav><a href="/#all">Colleges</a><a href="/reviews">Reviews</a><a href="/ranking">Ranking</a><a href="/keam">KEAM</a><a href="/compare">Compare</a><a href="https://events.ktunotes.in/">Events</a><a href="/qa">Q&amp;A</a><a class="nav-ext" href="https://ktunotes.in/">KTU Notes</a><span id="account"></span></nav>
  </div>
  {hero}
</header>
<main class="wrap">
{body}
</main>
<footer>
  <div class="wrap">
    <span>© {date.today().year} KTUNotes · Ratings are students' own opinions. Not affiliated with KTU or any college.</span>
    <span><a href="/keam-cutoff">KEAM cut-offs</a> · <a href="/best-government-engineering-colleges-in-kerala">Best govt colleges</a> · <a href="/best-self-financing-engineering-colleges-in-kerala">Best self-financing</a> · <a href="/ranking">KTU ranking</a> · <a href="/privacy">Privacy</a> · <a href="https://ktunotes.in/">ktunotes.in</a></span>
  </div>
</footer>
<nav class="tabbar" aria-label="Sections">{tabbar(path)}</nav>
<script type="module" src="/assets/app.js"></script>
{script}
</body>
</html>
"""


def write(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)


def is_gov(c):
    return c["type"].startswith("Government")


# ── Home ──────────────────────────────────────────────────────────
META = json.load(open(os.path.join(ROOT, "data", "results-meta.json"), encoding="utf-8"))
_kp = os.path.join(ROOT, "data", "keam.json")
KEAM = json.load(open(_kp, encoding="utf-8")) if os.path.exists(_kp) else None
_sp = os.path.join(ROOT, "data", "seats.json")
SEATS = json.load(open(_sp, encoding="utf-8")) if os.path.exists(_sp) else {"colleges": {}, "labels": {}}


def inr(n):
    s = str(int(n))
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:]); head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts + [tail])


def seats_table(c):
    sc = SEATS["colleges"].get(c["id"])
    if not sc:
        return ""
    lab = SEATS["labels"].get(sc["group"] or "", (None, None))
    two = any(b.get("fee2") for b in sc["branches"])
    last = {r["course"]: r.get("sm") for r in keam_rows(c)}
    head = "<th>Branch</th><th>Seats</th>" + (f"<th>{e(lab[0] or 'Fee / year')}</th>" if any(b.get("fee") for b in sc["branches"]) else "") + (f"<th>{e(lab[1])}</th>" if two and lab[1] else "") + "<th>KEAM last rank (SM)</th>"
    rows = ""
    for b in sorted(sc["branches"], key=lambda x: (-x["seats"], x["name"])):
        rows += (f'<tr><th scope="row">{e(b["name"])}</th><td>{b["seats"]}</td>'
                 + (f'<td>{inr(b["fee"]) if b.get("fee") else "–"}</td>' if any(x.get("fee") for x in sc["branches"]) else "")
                 + (f'<td>{inr(b["fee2"]) if b.get("fee2") else "–"}</td>' if two and lab[1] else "")
                 + f'<td>{format(last[b["name"]], ",") if last.get(b["name"]) else "–"}</td></tr>')
    note = {"govt": "Government and aided colleges charge the same low fee for every CEE seat.",
            "cost": "Government cost-sharing college: CEE allots merit lower-fee and merit full-fee seats.",
            "kcec": "CEE allots 50% of seats at this fee; the rest are management / NRI seats at the college's own fee.",
            "ksf": "Self-financing college: of the 50% seats CEE allots, half are for lower-income families (tuition only) and half pay tuition plus a ₹35,176 special fee. Management and NRI seats cost more."}.get(sc["group"], "")
    return (f'<section class="panel" id="seats" style="margin-bottom:18px"><h2>Branches, seats &amp; fees</h2>'
            f'<p class="meta" style="margin-top:0">{sc["total"]} B.Tech seats in {len(sc["branches"])} branches. Fees are per year for seats allotted by CEE in 2026-27. {e(note)}</p>'
            f'<div class="tablewrap"><table class="keam seats"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="meta" style="margin-bottom:0">Sources: KEAM 2026 prospectus (seats) and CEE Kerala fee notification dated 02-07-2026. Fees can change by Government order.</p></section>')
KEAM_CATS = [("sm", "State merit"), ("ez", "Ezhava"), ("mu", "Muslim"), ("bh", "OBH"), ("la", "Latin Catholic"), ("dv", "Dheevara"),
             ("vk", "Viswakarma"), ("bx", "OBX"), ("kn", "Kusavan"), ("ku", "Kudumbi"), ("sc", "SC"), ("st", "ST"), ("ew", "EWS")]


def keam_rows(c):
    if not KEAM:
        return []
    return sorted([r for r in KEAM["rows"] if r.get("cid") == c["id"]], key=lambda r: r["course"])


def keam_table(c):
    rows = keam_rows(c)
    if not rows:
        return ""
    cats = [k for k, _ in KEAM_CATS if any(r.get(k) for r in rows)]
    head = "".join(f'<th title="{dict(KEAM_CATS)[k]}">{k.upper()}</th>' for k in cats)
    body = "".join(
        f'<tr><th scope="row">{e(r["course"])}</th>' + "".join(f'<td>{r[k]:,}</td>' if r.get(k) else "<td>–</td>" for k in cats) + "</tr>"
        for r in rows)
    return (f'<section class="panel" id="keam" style="margin-bottom:18px"><h2>KEAM last ranks</h2>'
            f'<p class="meta" style="margin-top:0">Last rank allotted in each branch and category — {e(KEAM["round"])} (CEE Kerala). '
            f'SM = State merit. A dash means no seat was allotted in that category. <a href="/keam?c={c["id"]}">Check your chances →</a></p>'
            f'<div class="tablewrap"><table class="keam"><thead><tr><th>Branch</th>{head}</tr></thead><tbody>{body}</tbody></table></div></section>')
ranked = sorted([c for c in colleges if c.get("result")], key=lambda c: c["result"]["rank"])
by_id = {c["id"]: c for c in colleges}


def where(c):
    return c["place"] if c["place"] == c["district"] else f'{c["place"]}, {c["district"]}'


def rank_row(c, i=None, show_type=True):
    r = c["result"]
    pos = i if i is not None else r["rank"]
    medal = {1: "gold", 2: "silver", 3: "bronze"}.get(pos, "")
    return (f'<a class="rk" data-id="{c["id"]}" href="/{c["id"]}"><span class="rk-n {medal}">{pos}</span>'
            f'<span class="rk-main"><b>{e(c["name"])}</b><small>{e(where(c))}'
            f'{" · Government" if show_type and is_gov(c) else ""}</small>'
            f'<span class="rk-bar"><i style="width:{r["pct"]}%"></i></span></span>'
            f'<span class="rk-pct">{r["pct"]:.1f}%<small>{r["passed"]}/{r["registered"]}</small></span></a>')


top10 = "".join(rank_row(c) for c in ranked[:10])
gov_top = "".join(rank_row(c, i + 1, False) for i, c in enumerate([c for c in ranked if is_gov(c)][:5]))
sf_top = "".join(rank_row(c, i + 1, False) for i, c in enumerate([c for c in ranked if not is_gov(c)][:5]))
dist_counts = {d: sum(1 for c in colleges if c["district"] == d) for d in DISTRICTS}
def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def best_path(d):
    return f"best-engineering-colleges-in-{slug(d)}"


dist_chips = "".join(f'<a class="chip" href="/{best_path(d)}">{d}<span>{n}</span></a>' for d, n in dist_counts.items() if n)
def card_html(c):
    r = c.get("result")
    tags = f'<span class="tag {"gov" if is_gov(c) else ""}">{"Government" if is_gov(c) else "Self-financing"}</span>'
    if c["code"]:
        tags += f'<span class="tag code">{e(c["code"])}</span>'
    if r:
        tags += f'<span class="res-tag">KTU #{r["rank"]} · {r["pct"]:.1f}% pass</span>'
    return (f'<a class="card" href="/{c["id"]}"><h3>{e(c["name"])}</h3>'
            f'<div class="meta">{e(where(c))}{" · Since " + str(c["year"]) if c["year"] else ""}</div><div class="tags">{tags}</div></a>')


cards = "".join(card_html(c) for c in sorted(colleges, key=lambda c: (c["result"]["rank"] if c.get("result") else 999, c["name"])))
best = ranked[0]
n_gov = sum(1 for c in colleges if is_gov(c))
home_hero = f"""<div class="wrap hero hero-home">
  <div class="hero-text">
    <h1>Everything about KTU colleges, from students</h1>
    <p>Official KTU results, reviews, events, feedback and answers for all {len(colleges)} KTU-affiliated engineering colleges in Kerala.</p>
    <p class="hero-badge">✓ Reviews only from verified students — posted anonymously or with their name</p>
    <form class="hero-search" action="/#all" onsubmit="location.href='/?q='+encodeURIComponent(this.q.value)+'#all';return false">
      <input name="q" type="search" placeholder="Search a college, code or town…" aria-label="Search colleges">
      <button class="btn btn-amber" type="submit">Search</button>
    </form>
    <div class="hero-ctas"><a class="btn btn-amber" data-mycollege href="/verify">★ Review your college</a><a class="btn btn-light" href="/keam">🎯 KEAM rank predictor</a><a class="btn btn-light" href="/reviews">🎬 Reel reviews</a></div>
  </div>
  <div class="stats">
    <div><b>{len(colleges)}</b><span>colleges</span></div>
    <div><b>{n_gov}</b><span>government</span></div>
    <div><b>{META["total"]}</b><span>ranked by KTU results</span></div>
    <div><b id="nrev">–</b><span>student reviews</span></div>
  </div>
</div>"""
home_body = f"""
<section class="sec hide" id="mine-sec">
  <div class="sec-head"><div><h2>Your colleges</h2><p class="meta">Colleges you follow, with their upcoming events</p></div></div>
  <div class="grid" id="mine"></div>
</section>

<section class="sec say">
  <div class="sec-head"><div><h2>What students say</h2><p class="meta">Reel reviews and written reviews — only from students verified with their college ID</p></div>
    <a class="btn btn-ghost btn-sm" href="/reviews">All reviews →</a></div>
  <div class="say-body">
  <div class="reels" id="hreels">
    <a class="reel reel-empty reel-cta" data-mycollege href="/verify"><span>🎬</span><b>Share a reel review</b><small>Made an Instagram Reel or YouTube Short about your college? Post it here.</small></a>
  </div>
  <div class="rgrid" id="hreviews">
    <a class="panel review-cta" data-mycollege href="/verify"><b>★ Studied at a KTU college? Review it.</b>
      <span>Juniors choosing a college trust students more than brochures. Verify once with your college ID, then rate teaching, placements, labs, hostel and campus life — anonymously or with your name.</span>
      <span class="btn btn-amber btn-sm" style="align-self:flex-start;margin-top:6px">Write a review →</span></a>
  </div>
  </div>
</section>

<section class="sec">
  <div class="sec-head"><div><h2>Top colleges by KTU results</h2>
    <p class="meta">B.Tech {META["batch"]} batch · pass percentage from KTU's official college-wise report</p></div>
    <a class="btn btn-ghost btn-sm" href="/ranking">Full ranking →</a></div>
  <div class="rank-grid">
    <div class="panel rk-list">{top10}</div>
    <div class="side-ranks">
      <div class="panel"><h3>Top government</h3><div class="rk-list compact">{gov_top}</div></div>
      <div class="panel"><h3>Top self-financing</h3><div class="rk-list compact">{sf_top}</div></div>
    </div>
  </div>
</section>

<section class="sec">
  <div class="two-col">
    <div>
      <div class="sec-head"><div><h2>Upcoming events</h2><p class="meta">Fests, hackathons and workshops posted by verified students</p></div>
        <a class="btn btn-ghost btn-sm" href="https://events.ktunotes.in/">All events →</a></div>
      <div class="panel" id="hevents"><p class="empty">No upcoming events yet. Verified students can post their college's fests and workshops.</p></div>
    </div>
    <div>
      <div class="sec-head"><div><h2>Latest questions</h2><p class="meta">Answered by verified students</p></div>
        <a class="btn btn-ghost btn-sm" href="/qa">All Q&amp;A →</a></div>
      <div class="panel qlist" id="hqa"><p class="empty">No questions yet. Open any college and ask.</p></div>
    </div>
  </div>
</section>

<section class="sec" id="toprated-sec">
  <div class="sec-head"><div><h2>Top rated by students</h2><p class="meta">Only students verified with their college ID can review · anonymous or named</p></div>
    <a class="btn btn-ghost btn-sm" href="/verify">Verify &amp; review →</a></div>
  <div class="grid" id="toprated"><div class="panel empty">Studied at a KTU college? <a href="#all">Find your college</a> and be the first to rate it.</div></div>
</section>

<section class="sec">
  <div class="sec-head"><div><h2>Best colleges by district</h2><p class="meta">Ranked by official KTU results, with student ratings</p></div>
    <a class="btn btn-ghost btn-sm" href="/compare">Compare colleges →</a></div>
  <div class="chips">{dist_chips}</div>
</section>

<section class="sec" id="all">
  <div class="sec-head"><div><h2>All colleges</h2></div></div>
  <div class="filters">
    <input id="q" type="search" placeholder="Search by college name, code or place" aria-label="Search colleges">
    <select id="dist" aria-label="District"><option value="">All districts</option>{"".join(f"<option>{d}</option>" for d in DISTRICTS)}</select>
    <select id="type" aria-label="Type"><option value="">Government + self-financing</option><option value="gov">Government</option><option value="sf">Self-financing</option></select>
    <select id="sort" aria-label="Sort"><option value="results">KTU results</option><option value="rating">Student rating</option><option value="reviews">Most reviewed</option><option value="name">A–Z</option><option value="oldest">Oldest first</option></select>
  </div>
  <p class="count" id="count">{len(colleges)} colleges</p>
  <div class="grid" id="grid">{cards}</div>
</section>
<p class="meta src">Results source: {e(META["source"])}. Colleges with fewer than 100 registered students aren't ranked by KTU.</p>
"""
ld_home = {"@context": "https://schema.org", "@type": "WebSite", "name": "KTU Campus by KTUNotes", "url": SITE + "/"}
write("index.html", page(
    f"KTU College Ranking by Results ({META['batch']}), Reviews & Events | KTU Campus",
    f"KTU college ranking by official B.Tech pass percentage ({META['batch']} batch), plus student ratings, reviews and fees for all {len(colleges)} KTU engineering colleges in Kerala. #1: {best['name']} ({best['result']['pct']}%).",
    home_body, "/", hero=home_hero,
    script=f'<script type="module" src="/assets/home.js?v={V}"></script>',
    extra_head=f'<script type="application/ld+json">{json.dumps(ld_home)}</script>',
))

# ── Full ranking page ────────────────────────────────────────────
rows = "".join(
    f'<tr data-d="{e(c["district"])}" data-t="{"gov" if is_gov(c) else "sf"}"><td class="num">{c["result"]["rank"]}</td>'
    f'<td><a href="/{c["id"]}">{e(c["name"])}</a><div class="meta">{e(where(c))} · {"Government" if is_gov(c) else "Self-financing"}</div></td>'
    f'<td class="num">{c["result"]["registered"]}</td><td class="num">{c["result"]["passed"]}</td>'
    f'<td class="num"><b>{c["result"]["pct"]:.2f}%</b><span class="rk-bar"><i style="width:{c["result"]["pct"]}%"></i></span></td></tr>'
    for c in ranked
)
unm = "".join(f"<li>{e(n.title())}</li>" for n in META.get("unmatched", []))
rank_body = f"""
<section class="panel" style="margin:18px 0">
  <div class="filters f-rank">
    <select id="rdist" aria-label="District"><option value="">All districts</option>{"".join(f"<option>{d}</option>" for d in DISTRICTS)}</select>
    <select id="rtype" aria-label="Type"><option value="">Government + self-financing</option><option value="gov">Government</option><option value="sf">Self-financing</option></select>
  </div>
  <div class="tablewrap"><table class="rtable">
    <thead><tr><th class="num">Rank</th><th>College</th><th class="num">Registered</th><th class="num">Passed</th><th class="num">Pass %</th></tr></thead>
    <tbody id="rbody">{rows}</tbody></table></div>
  <p class="meta" style="margin-top:12px">Source: {e(META["source"])}. Rank is KTU's order. {"Also in KTU's list but not matched to one college here: <ul>" + unm + "</ul>" if unm else ""}</p>
</section>
<script>
(function(){{var d=document.getElementById('rdist'),t=document.getElementById('rtype');
function f(){{document.querySelectorAll('#rbody tr').forEach(function(r){{r.style.display=((!d.value||r.dataset.d===d.value)&&(!t.value||r.dataset.t===t.value))?'':'none';}});}}
d.onchange=f;t.onchange=f;}})();
</script>
"""
write("ranking.html", page(
    f"KTU College Ranking by B.Tech Pass Percentage ({META['batch']}) | KTU Campus",
    f"All {len(ranked)} KTU engineering colleges ranked by official B.Tech pass percentage for the {META['batch']} batch, with registered and passed students.",
    rank_body, "/ranking",
    hero=f'<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › Ranking</div><h1>KTU college ranking by results</h1><p>B.Tech {META["batch"]} batch · official KTU college-wise pass percentage</p></div>'))

# ── College pages ────────────────────────────────────────────────
for d in ("c", "verify", "admin", "privacy"):
    shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
if os.path.exists(os.path.join(ROOT, ".nojekyll")):
    os.remove(os.path.join(ROOT, ".nojekyll"))
SHORT = {
    "Computer Science and Engineering": ("cse", "Computer Science (CSE)"),
    "Electronics and Communication Engineering": ("ece", "Electronics & Communication (ECE)"),
    "Electrical and Electronics Engineering": ("eee", "Electrical & Electronics (EEE)"),
    "Mechanical Engineering": ("mechanical", "Mechanical Engineering"),
    "Civil Engineering": ("civil", "Civil Engineering"),
    "Information Technology": ("it", "Information Technology (IT)"),
    "Artificial Intelligence and Data Science": ("ai-data-science", "AI & Data Science"),
    "Artificial Intelligence and Machine Learning": ("ai-ml", "AI & Machine Learning"),
    "Computer Science and Engineering (Artificial Intelligence and Machine Learning)": ("cse-ai-ml", "CSE (AI & ML)"),
    "Computer Science and Engineering (Artificial Intelligence)": ("cse-ai", "CSE (Artificial Intelligence)"),
    "Computer Science & Engineering (Data Science)": ("cse-data-science", "CSE (Data Science)"),
    "Computer Science and Engineering (Cyber Security)": ("cse-cyber-security", "CSE (Cyber Security)"),
    "Applied Electronics & Instrumentation": ("aei", "Applied Electronics & Instrumentation (AEI)"),
    "Electronics and Computer Engineering": ("electronics-computer", "Electronics & Computer Engineering"),
    "Robotics & Automation": ("robotics-automation", "Robotics & Automation"),
    "Mechatronics Engineering": ("mechatronics", "Mechatronics"),
    "Chemical Engineering": ("chemical", "Chemical Engineering"),
    "Bio Medical Engineering": ("biomedical", "Biomedical Engineering"),
    "Aeronautical Engineering": ("aeronautical", "Aeronautical Engineering"),
    "Computer Science and Business Systems": ("csbs", "CS & Business Systems (CSBS)"),
    "Food Technology": ("food-technology", "Food Technology"),
}
CUT_CATS = [("sm", "SM"), ("ez", "EZ"), ("mu", "MU"), ("bh", "BH"), ("la", "LA"), ("sc", "SC"), ("st", "ST"), ("ew", "EWS")]
CUT_PAGES = []  # (path, label, n)
RANGE_PAGES = []
KTYPE = {"G": "Government", "N": "Govt-controlled", "S": "Self-financing"}


def cut_path(course):
    return "keam-cutoff-" + (SHORT[course][0] if course in SHORT else slug(course))


def cut_label(course):
    return SHORT[course][1] if course in SHORT else course



for c in colleges:
    keam_html = keam_table(c)
    loc = c["place"] if c["place"] == c["district"] else f'{c["place"]}, {c["district"]}'
    hero = f"""<div class="wrap hero">
  <div class="crumbs"><a href="/">All colleges</a> › <a href="/?d={e(c["district"])}">{e(c["district"])}</a></div>
  <h1>{e(c["name"])}</h1>
  <p>{e(loc)} · {"Government" if is_gov(c) else "Self-financing"} · KTU affiliated</p>
  <div class="hero-ctas"><a class="btn btn-amber btn-sm" href="#rate">★ Write a review</a><button class="btn btn-light btn-sm follow" id="follow" type="button">＋ Follow</button><a class="btn btn-light btn-sm" href="/compare?c={c["id"]}">⇄ Compare</a>{'<a class="btn btn-light btn-sm" href="#seats">Seats &amp; fees</a>' if SEATS["colleges"].get(c["id"]) else ''}{'<a class="btn btn-light btn-sm" href="#keam">KEAM ranks</a>' if keam_html else ''}<a class="btn btn-light btn-sm" href="#community">Events · Q&amp;A · Photos</a></div>
</div>"""
    facts = [("College code", c["code"]), ("Location", loc), ("District", c["district"]),
             ("Established", str(c["year"]) if c["year"] else ""), ("Type", c["type"]), ("Managed by", c["management"])]
    facts_html = "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in facts if v)
    r = c.get("result")
    if r:
        res_html = (f'<div class="res"><div class="res-rank">#{r["rank"]}<small>of {META["total"]}</small></div>'
                    f'<div><div class="res-pct">{r["pct"]:.2f}% pass</div>'
                    f'<span class="rk-bar"><i style="width:{r["pct"]}%"></i></span>'
                    f'<div class="meta">{r["passed"]} of {r["registered"]} students passed · B.Tech {META["batch"]} batch</div></div></div>'
                    f'<p class="meta" style="margin:10px 0 0">Source: KTU college-wise pass percentage report. <a href="/ranking">See full ranking</a></p>')
    else:
        res_html = f'<p class="meta">Not in KTU\'s {META["batch"]} college-wise pass list (KTU ranked only colleges with 100 or more registered students). <a href="/ranking">See ranking</a></p>'
    seats_html = seats_table(c)
    sc = SEATS["colleges"].get(c["id"])
    krows = keam_rows(c)
    kmain = [x for x in krows if x.get("sm")]
    cse = next((x for x in kmain if x["course"] == "Computer Science and Engineering"), None)
    best_k = min(kmain, key=lambda x: x["sm"]) if kmain else None
    same = [x for x in colleges if x["district"] == c["district"] and x["id"] != c["id"]]
    same_r = sorted([x for x in same if x.get("result")], key=lambda x: x["result"]["rank"])
    drank = (sorted([x for x in colleges if x["district"] == c["district"] and x.get("result")], key=lambda x: x["result"]["rank"]).index(c) + 1) if r else None
    ov = [f'{c["name"]} is a {"government" if is_gov(c) else "self-financing"} engineering college in {loc}, affiliated to APJ Abdul Kalam Technological University (KTU)'
          + (f', established in {c["year"]}' if c["year"] else "") + "."]
    if r:
        ov.append(f'In the B.Tech {META["batch"]} batch, {r["pct"]:.1f}% of its students passed ({r["passed"]} of {r["registered"]}), ranking it #{r["rank"]} of {META["total"]} KTU colleges and #{drank} in {c["district"]} district.')
    if kmain:
        ov.append(f'It admitted KEAM students to {len({x["course"] for x in kmain})} B.Tech branches in the {KEAM["round"]}'
                  + (f'; the last State merit rank for Computer Science was {cse["sm"]:,}' if cse else "")
                  + (f'. The most competitive branch was {best_k["course"]} (last rank {best_k["sm"]:,}).' if best_k and best_k is not cse else "."))
    if sc:
        cse_s = next((b for b in sc["branches"] if b["b"] == "CS"), None)
        ov.append(f'It has {sc["total"]} B.Tech seats in {len(sc["branches"])} branches'
                  + (f', including {cse_s["seats"]} in Computer Science' if cse_s else "")
                  + (f'; the CEE-allotted fee for CSE is {inr(cse_s["fee"])} a year' if cse_s and cse_s.get("fee") else "") + ".")
    overview_html = f'<section class="panel" style="margin-bottom:18px"><h2>Overview</h2><p style="margin:0">{e(" ".join(ov))}</p></section>'
    faq = []
    if r:
        faq.append((f'What is the KTU pass percentage of {c["name"]}?',
                    f'{r["pct"]:.2f}% for the B.Tech {META["batch"]} batch ({r["passed"]} of {r["registered"]} students passed), KTU rank #{r["rank"]} of {META["total"]}.'))
    if cse:
        faq.append((f'What KEAM rank is needed for CSE at {c["name"]}?',
                    f'In the {KEAM["round"]}, the last State merit rank allotted for Computer Science and Engineering was {cse["sm"]:,}.'))
    if kmain:
        faq.append((f'Which branches does {c["name"]} offer through KEAM?',
                    ", ".join(sorted({x["course"] for x in kmain})) + "."))
    if sc:
        faq.append((f'How many B.Tech seats does {c["name"]} have?',
                    f'{sc["total"]} seats in {len(sc["branches"])} branches: ' + ", ".join(f'{b["name"]} {b["seats"]}' for b in sorted(sc["branches"], key=lambda x: -x["seats"])) + " (KEAM 2026 prospectus)."))
        fees = sorted({b["fee"] for b in sc["branches"] if b.get("fee")})
        if fees:
            faq.append((f'What is the fee at {c["name"]} for KEAM seats?',
                        (f'{inr(fees[0])} a year' if len(fees) == 1 else f'{inr(fees[0])} to {inr(fees[-1])} a year depending on the branch')
                        + " for the lowest-fee seats CEE allots in 2026-27"
                        + (", with higher full-fee seats in some branches" if any(b.get("fee2") for b in sc["branches"]) else "") + "."))
    faq.append((f'Is {c["name"]} a government college?',
                f'{"Yes" if is_gov(c) else "No"}. It is listed as {c["type"]}' + (f', managed by {c["management"]}' if c["management"] else "") + "."))
    faq_block = ('<section class="panel" style="margin-top:18px"><h2>Common questions</h2>'
                 + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>")
    near = same_r[:6] + sorted([x for x in same if not x.get("result")], key=lambda x: x["name"])[: max(0, 6 - len(same_r[:6]))]
    near_block = ('<section class="panel" style="margin-top:18px"><h2>Other colleges in ' + e(c["district"]) + '</h2><div class="near">'
                  + "".join(f'<a href="/{x["id"]}">{e(x["name"])}' + (f'<small>KTU #{x["result"]["rank"]} · {x["result"]["pct"]:.1f}% pass</small>' if x.get("result") else "<small>" + ("Government" if is_gov(x) else "Self-financing") + "</small>") + "</a>" for x in near)
                  + f'</div><p class="meta" style="margin:10px 0 0"><a href="/{best_path(c["district"])}">Best engineering colleges in {e(c["district"])} →</a></p></section>') if near else ""
    if kmain:
        near_block += ('<p class="meta" style="margin-top:12px">KEAM cut-offs by branch: '
                       + " · ".join(f'<a href="/{cut_path(x)}">{e(cut_label(x))}</a>' for x in sorted({x["course"] for x in kmain}) if x in SHORT) + "</p>")
    body = f"""
<div class="layout">
  <div>
    {overview_html}
    <section class="panel reviews-sec" id="reviews-sec" style="margin-bottom:18px">
      <div class="sec-head" style="margin-bottom:8px"><h2 style="margin:0">Student reviews</h2><a class="btn btn-sm" href="#rate">★ Write a review</a></div>
      <div id="summary"><p class="meta">Loading ratings…</p></div>
      <div class="sub-head"><h3>🎬 Reel reviews</h3><div id="reelgate"></div></div>
      <form id="reelform" class="form hide" novalidate>
        <div class="field"><label for="reelurl">Instagram Reel or YouTube Shorts link</label>
          <input id="reelurl" type="url" maxlength="300" placeholder="https://www.instagram.com/reel/… or https://youtube.com/shorts/…">
          <div class="hint" id="reelhint"></div></div>
        <div class="field"><label for="reelcap">One-line summary <span class="meta">optional</span></label><input id="reelcap" maxlength="120" placeholder="e.g. Honest review after 4 years at CET"></div>
        <div id="reelident"></div>
        <label class="row" style="font-size:14px"><input type="checkbox" id="reelown"> This reel is mine (or I have permission) and it's public.</label>
        <p class="note">Reels are checked before they're published. The video stays on Instagram/YouTube; we only show it here.</p>
        <button class="btn" type="submit">Share reel</button>
      </form>
      <div class="reels" id="reellist"><p class="meta">Loading reels…</p></div>
      <div class="sub-head"><h3>Written reviews</h3></div>
      <div id="reviews"><p class="meta">Loading reviews…</p></div>
    </section>
    <section class="panel" style="margin-bottom:18px"><h2>KTU results</h2>{res_html}</section>
    {seats_html}
    {keam_html}
    <section class="panel" id="community">
      <div class="ctabs" role="tablist">
        <button class="on" data-tab="events">Events <span id="nev"></span></button>
        <button data-tab="feedback">Feedback <span id="nfb"></span></button>
        <button data-tab="qa">Q&amp;A <span id="nqa"></span></button>
        <button data-tab="photos">Photos <span id="nph"></span></button>
        <button data-tab="placements">Placements <span id="npl"></span></button>
        <button data-tab="clubs">Clubs <span id="ncl"></span></button>
        <button data-tab="seniors">Seniors <span id="nsn"></span></button>
      </div>
      <div class="ctab" id="events">
        <div id="evgate"></div>
        <form id="evform" class="form hide" novalidate>
          <div class="field"><label for="evtitle">Event name</label><input id="evtitle" maxlength="120" placeholder="e.g. Dhwani 2026 – National Tech Fest"></div>
          <div class="two"><div class="field"><label for="evkind">Type</label><select id="evkind"></select></div>
            <div class="field"><label for="evmode">Mode</label><select id="evmode"><option>On campus</option><option>Online</option><option>Hybrid</option></select></div></div>
          <div class="two"><div class="field"><label for="evstart">Starts</label><input id="evstart" type="date"></div>
            <div class="field"><label for="evend">Ends <span class="meta">optional</span></label><input id="evend" type="date"></div></div>
          <div class="field"><label for="evvenue">Venue <span class="meta">optional</span></label><input id="evvenue" maxlength="120" placeholder="e.g. Main auditorium"></div>
          <div class="field"><label for="evdesc">About the event</label><textarea id="evdesc" maxlength="2000" placeholder="What's happening, who can join, prizes, fees…"></textarea></div>
          <div class="field"><label for="evlink">Registration or details link <span class="meta">optional</span></label><input id="evlink" type="url" maxlength="300" placeholder="https://…"></div>
          <p class="note">Events are published after a quick check.</p>
          <button class="btn" type="submit">Post event</button>
        </form>
        <div id="evlist"><p class="meta">Loading events…</p></div>
      </div>
      <div class="ctab hide" id="feedback">
        <p class="meta" style="margin-top:0">Specific feedback from verified students: exams, labs, hostel, administration and more.</p>
        <div id="fbgate"></div>
        <form id="fbform" class="form hide" novalidate>
          <div class="field"><label for="fbtopic">Topic</label><select id="fbtopic"></select></div>
          <div class="field"><label for="fbtext">Your feedback</label><textarea id="fbtext" maxlength="1500" placeholder="What works, what should change? Be specific and fair. Don't name teachers or students."></textarea></div>
          <div id="fbident"></div>
          <p class="note">Your email is never shown. Feedback is published after a quick check.</p>
          <button class="btn" type="submit">Send feedback</button>
        </form>
        <div class="chips fbfilter" id="fbfilter"></div>
        <div id="fblist"><p class="meta">Loading feedback…</p></div>
      </div>
      <div class="ctab hide" id="qa">
        <div id="qagate"></div>
        <form id="qaform" class="form hide" novalidate>
          <div class="field"><label for="qatext">Ask a question about this college</label><textarea id="qatext" maxlength="500" style="min-height:80px" placeholder="e.g. How strict is attendance? Is the hostel available for first years?"></textarea></div>
          <div id="qaident"></div>
          <button class="btn btn-sm" type="submit">Ask</button>
        </form>
        <div id="qalist"><p class="meta">Loading questions…</p></div>
      </div>
      <div class="ctab hide" id="photos">
        <p class="meta" style="margin-top:0">Campus, labs, hostel and fests, shared by verified students.</p>
        <div id="phgate"></div>
        <form id="phform" class="form hide" novalidate>
          <div class="field"><label for="phfile">Photo</label><input id="phfile" type="file" accept="image/*"></div>
          <div class="field"><label for="phcap">Caption <span class="meta">optional</span></label><input id="phcap" maxlength="120" placeholder="e.g. Main block from the canteen side"></div>
          <label class="row" style="font-size:14px"><input type="checkbox" id="phok"> I took this photo, and no one's face is shown up close.</label>
          <p class="note">Photos are checked before they're published.</p>
          <button class="btn btn-sm" type="submit">Upload photo</button>
        </form>
        <div id="phlist"><p class="meta">Loading photos…</p></div>
      </div>
      <div class="ctab hide" id="placements">
        <p class="meta" style="margin-top:0">Companies that recruited from this college, reported by verified students and checked before they appear.</p>
        <div id="plgate"></div>
        <form id="plform" class="form hide" novalidate>
          <div class="two"><div class="field"><label for="plcompany">Company</label><input id="plcompany" maxlength="80" placeholder="e.g. TCS, UST, Infosys"></div>
            <div class="field"><label for="plyear">Placement season (year)</label><input id="plyear" type="number" min="2015" max="2035" inputmode="numeric" placeholder="e.g. 2026"></div></div>
          <div class="field"><label for="plrole">Role <span class="meta">optional</span></label><input id="plrole" maxlength="80" placeholder="e.g. Software Engineer, Graduate Trainee"></div>
          <div class="two"><div class="field"><label for="plctc">Package <span class="meta">optional · lakh per year</span></label><input id="plctc" type="number" min="1" max="100" step="0.1" inputmode="decimal" placeholder="e.g. 3.6"></div>
            <div class="field"><label for="ploffers">Students hired <span class="meta">optional</span></label><input id="ploffers" type="number" min="1" max="500" inputmode="numeric" placeholder="e.g. 12"></div></div>
          <p class="note">Only add drives you know happened at this college. Entries are checked before they're published.</p>
          <button class="btn btn-sm" type="submit">Add placement</button>
        </form>
        <div id="plsum"></div>
        <div id="pllist"><p class="meta">Loading placements…</p></div>
      </div>
      <div class="ctab hide" id="clubs">
        <p class="meta" style="margin-top:0">Technical clubs, IEEE, IEDC, TinkerHub, NSS, arts and sports clubs at this college.</p>
        <div id="clgate"></div>
        <form id="clform" class="form hide" novalidate>
          <div class="two"><div class="field"><label for="clname">Club name</label><input id="clname" maxlength="80" placeholder="e.g. IEEE Student Branch"></div>
            <div class="field"><label for="clkind">Type</label><select id="clkind"><option>Technical</option><option>IEEE / professional</option><option>IEDC / startup</option><option>Coding</option><option>Arts &amp; culture</option><option>Sports</option><option>NSS / NCC / social</option><option>Other</option></select></div></div>
          <div class="field"><label for="cllink">Instagram or website <span class="meta">optional</span></label><input id="cllink" type="url" maxlength="300" placeholder="https://instagram.com/…"></div>
          <div class="field"><label for="cldesc">What do they do? <span class="meta">optional</span></label><textarea id="cldesc" maxlength="400" style="min-height:70px"></textarea></div>
          <button class="btn btn-sm" type="submit">Add club</button>
        </form>
        <div id="cllist"><p class="meta">Loading clubs…</p></div>
      </div>
      <div class="ctab hide" id="seniors">
        <p class="meta" style="margin-top:0">Verified seniors and alumni of this college who are happy to answer juniors' questions.</p>
        <div id="sngate"></div>
        <form id="snform" class="form hide" novalidate>
          <p class="note" style="margin-top:0">You'll be listed with your Google name (<b id="snname"></b>). Your email is never shown.</p>
          <div class="two"><div class="field"><label for="snbranch">Branch</label><input id="snbranch" maxlength="60" placeholder="e.g. Computer Science"></div>
            <div class="field"><label for="snyear">Passing-out year</label><input id="snyear" type="number" min="2000" placeholder="e.g. 2026"></div></div>
          <div class="field"><label for="sntopics">I can help with</label><input id="sntopics" maxlength="200" placeholder="e.g. Placements, GATE, hostel life, choosing CSE vs ECE"></div>
          <div class="field"><label for="snlink">LinkedIn or profile link <span class="meta">optional</span></label><input id="snlink" type="url" maxlength="300" placeholder="https://linkedin.com/in/…"></div>
          <button class="btn btn-sm" type="submit">List me as a senior</button>
        </form>
        <div id="snlist"><p class="meta">Loading seniors…</p></div>
      </div>
    </section>
    {faq_block}
    {near_block}
  </div>
  <aside>
    <section class="panel" id="rate" style="margin-bottom:18px">
      <h2>Rate this college</h2>
      <div id="rgate"><p class="meta">Loading…</p></div>
      <div id="mine" class="hide"></div>
      <form id="rform" class="form hide" novalidate>
        <div id="pickers" class="form"></div>
        <div class="field"><label for="text">Your review</label>
          <textarea id="text" maxlength="2000" placeholder="What's good, what isn't? Teaching, labs, placements, rules, hostel food…"></textarea>
          <div class="hint">Be fair and specific. Don't name teachers or other students.</div></div>
        <div class="two">
          <div class="field"><label for="course">Course</label><select id="course"></select></div>
          <div class="field"><label for="batch">Batch (passing year)</label><select id="batch"></select></div>
        </div>
        <div class="field"><label for="fee">Fee per year (₹) <span class="meta">optional</span></label>
          <input id="fee" type="number" inputmode="numeric" min="1000" max="1000000" placeholder="e.g. 75000"></div>
        <div class="field"><label for="placement">Placements <span class="meta">optional</span></label>
          <input id="placement" maxlength="200" placeholder="e.g. 40 of 60 placed, TCS/Infosys, highest 12 LPA"></div>
        <div class="field"><label for="pkg">Typical package in your batch <span class="meta">optional · lakh per year</span></label>
          <input id="pkg" type="number" min="1" max="100" step="0.1" inputmode="decimal" placeholder="e.g. 4.5"></div>
        <fieldset class="ident">
          <legend>Post as</legend>
          <label><input type="radio" name="ident" value="anon" checked> <span><b>Anonymous</b><small>Shown as “Anonymous · ✓ Verified student”</small></span></label>
          <label><input type="radio" name="ident" value="name"> <span><b>With my name</b><small>Shown as “<span id="asname">your Google name</span> · ✓ Verified student”</small></span></label>
        </fieldset>
        <p class="note">Every review here comes from a student verified with their college ID. Your email is never shown. Reviews are published after a quick check.</p>
        <button class="btn" type="submit">Submit review</button>
      </form>
    </section>
    <section class="panel"><h2>About</h2><dl class="facts">{facts_html}</dl></section>
  </aside>
</div>
"""
    ld = {"@context": "https://schema.org", "@type": "CollegeOrUniversity", "name": c["name"],
          "address": {"@type": "PostalAddress", "addressLocality": c["place"], "addressRegion": "Kerala", "addressCountry": "IN"},
          "url": f'{SITE}/{c["id"]}'}
    if c["year"]:
        ld["foundingDate"] = str(c["year"])
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    crumbs_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "KTU Campus", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": f'Colleges in {c["district"]}', "item": f'{SITE}/{best_path(c["district"])}'},
        {"@type": "ListItem", "position": 3, "name": c["name"], "item": f'{SITE}/{c["id"]}'}]}
    write(f'{c["id"]}.html', page(
        f'{c["name"]} – {"KEAM Cut-off, " if kmain else ""}Fees, Seats, KTU Result & Reviews | KTU Campus',
        (f'{c["name"]}, {loc}: KTU rank #{r["rank"]} with {r["pct"]}% B.Tech pass ({META["batch"]}). ' if r else f'{c["name"]}, {loc}. ')
        + (f'KEAM 2026 CSE last rank {cse["sm"]:,}. ' if cse else "")
        + 'Student reviews, fees, placements, events and Q&A.',
        body, f'/{c["id"]}', hero=hero,
        script=f'<script type="module" src="/assets/college.js?v={V}"></script><script type="module" src="/assets/community.js?v={V}"></script><script type="module" src="/assets/more.js?v={V}"></script>',
        extra_head=f'<script type="application/ld+json">{json.dumps(ld)}</script><script type="application/ld+json">{json.dumps(faq_ld)}</script><script type="application/ld+json">{json.dumps(crumbs_ld)}</script>',
        body_attr=f' data-college="{c["id"]}"',
    ))

# ── Verify ───────────────────────────────────────────────────────
write("verify.html", page(
    "Verify you're a student | KTU Campus", "Upload your college ID once to review your college on KTU Campus, anonymously or with your name.",
    """
<div class="layout" style="grid-template-columns:1fr"><section class="panel" style="max-width:640px">
  <h2>Verify you're a student</h2>
  <p class="meta">Only verified students can review colleges. Verify once, then post anonymously or with your name — every review carries a “✓ Verified student” badge.</p>
  <div id="vstatus"><p class="meta">Loading…</p></div>
  <form id="vform" class="form hide" novalidate>
    <div class="field"><label for="vcollege">Your college</label><select id="vcollege"></select></div>
    <div class="field"><label for="vfile">Photo of your college ID card</label>
      <input id="vfile" type="file" accept="image/*">
      <div class="hint">Make sure the college name and validity are readable. You can cover your ID number and address.</div></div>
    <img id="vprev" class="hide" alt="Your ID photo preview" style="max-height:260px;border-radius:10px;border:1px solid var(--line)">
    <label class="row" style="font-size:14px"><input type="checkbox" id="vok"> This is my own, current college ID.</label>
    <p class="note">Only KTUNotes admins see this photo. It is <b>deleted as soon as it's checked</b> — we keep only “verified: yes” and your college.</p>
    <button class="btn" type="submit">Send for verification</button>
  </form>
</section></div>
""", "/verify", script=f'<script type="module" src="/assets/verify.js?v={V}"></script>',
    extra_head='<meta name="robots" content="noindex">'))

# ── Admin ────────────────────────────────────────────────────────
write("admin.html", page(
    "Admin | KTU Campus", "Admin", """
<div style="margin:18px 0 40px">
  <div id="agate" class="panel"><p class="meta">Loading…</p></div>
  <div id="apanel" class="hide" style="display:grid;gap:18px">
    <section class="panel"><h2>Reviews waiting (<span id="nrev">0</span>)</h2><div id="areviews"></div></section>
    <section class="panel"><h2>ID verifications waiting (<span id="nver">0</span>)</h2><div id="aver"></div></section>
    <section class="panel"><h2>App: shared notes waiting (<span id="n-contrib">0</span>)</h2><div id="q-contrib"></div></section>
    <section class="panel"><h2>App: most-wanted note requests (<span id="n-requests">0</span>)</h2><div id="q-requests"></div></section>
    <section class="panel"><h2>Reel reviews waiting (<span id="n-reels">0</span>)</h2><div id="q-reels"></div></section>
    <section class="panel"><h2>Events waiting (<span id="n-events">0</span>)</h2><div id="q-events"></div></section>
    <section class="panel"><h2>Photos waiting (<span id="n-photos">0</span>)</h2><div id="q-photos"></div></section>
    <section class="panel"><h2>Clubs waiting (<span id="n-clubs">0</span>)</h2><div id="q-clubs"></div></section>
    <section class="panel"><h2>Placements waiting (<span id="n-placements">0</span>)</h2><div id="q-placements"></div></section>
    <section class="panel"><h2>Seniors waiting (<span id="n-mentors">0</span>)</h2><div id="q-mentors"></div></section>
    <section class="panel"><h2>Feedback waiting (<span id="n-feedback">0</span>)</h2><div id="q-feedback"></div></section>
    <section class="panel"><h2>Questions waiting (<span id="n-questions">0</span>)</h2><div id="q-questions"></div></section>
    <section class="panel"><h2>Published reviews</h2><select id="pcol" style="width:100%;padding:10px;border-radius:10px;border:1px solid var(--line);font:inherit"></select><div id="apub"></div></section>
  </div>
</div>""", "/admin", script=f'<script type="module" src="/assets/admin.js?v={V}"></script>',
    extra_head='<meta name="robots" content="noindex">'))

# ── Privacy ──────────────────────────────────────────────────────
write("privacy.html", page(
    "Privacy | KTU Campus", "How KTU Campus by KTUNotes handles sign-ins, reviews and ID photos.", """
<section class="panel" style="margin:18px 0 40px;max-width:760px">
  <h2>Privacy</h2>
  <p><b>Browsing</b> needs no account. To rate a college you sign in with Google; we receive your name and email address from Google, used only to manage your account and stop duplicate or fake reviews.</p>
  <p><b>Only verified students can review.</b> You verify once by uploading your college ID. When you post, you choose: <b>anonymous</b> (no name shown) or <b>with your name</b> (your Google account name is shown). Your email is never shown. Ratings, review text, course, batch, fee and placement details are public. You can edit or delete your review at any time. Reviews are checked before they're published.</p>
  <p><b>Events, feedback, questions and answers</b> work the same way: feedback and answers come only from verified students of that college, and you choose anonymous or named for feedback, questions and answers. Events, feedback and questions are checked before they're published. Admins may hide anything that breaks the rules.</p>
  <p><b>College ID photos</b> are visible only to KTUNotes admins and are deleted as soon as they've been checked. We keep only whether you're verified and for which college. You can withdraw a waiting photo at any time on the Verify page.</p>
  <p>Data is stored in Google Firebase (Firestore, Mumbai region) under the KTUNotes project. We don't sell data or show it to colleges.</p>
  <p><b>Delete your account and data:</b> delete your reviews from each college page, then email <a href="mailto:ktunotes.in@gmail.com?subject=Delete%20my%20KTU%20Colleges%20account">ktunotes.in@gmail.com</a> from the same Google account; we delete everything within 7 days. See also the <a href="https://ktunotes.in/privacy-policy/">KTUNotes privacy policy</a>.</p>
</section>""", "/privacy"))

# ── Events + Q&A ─────────────────────────────────────────────────
dist_opts = "".join(f"<option>{d}</option>" for d in DISTRICTS)
# Events moved to their own site; old /events links go there.
write("events.html", """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Events at KTU colleges moved to events.ktunotes.in</title>
<link rel="canonical" href="https://events.ktunotes.in/">
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0; url=https://events.ktunotes.in/">
<script>location.replace("https://events.ktunotes.in/" + location.hash);</script>
</head><body><p>Events at KTU colleges are now on <a href="https://events.ktunotes.in/">events.ktunotes.in</a>.</p></body></html>
""")
write("qa.html", page(
    "KTU College Q&A – Ask Students About Any College | KTU Campus",
    "Ask anything about a KTU engineering college — attendance, hostel, placements, faculty — and get answers from verified students of that college.",
    """
<section class="sec">
  <div class="panel" style="margin-bottom:18px"><h2>Ask about a college</h2>
    <p class="meta">Pick the college. Your question goes on its page, where verified students of that college answer.</p>
    <select id="qcol" style="width:100%;padding:11px;border-radius:10px;border:1px solid var(--line);font:inherit"></select></div>
  <div class="sec-head"><div><h2>Latest questions</h2></div></div>
  <div class="panel qlist" id="qlist"><p class="meta">Loading…</p></div>
</section>""", "/qa",
    hero='<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › Q&amp;A</div><h1>Questions &amp; answers</h1><p>Ask about any KTU college. Verified students of that college answer.</p></div>',
    script=f'<script type="module" src="/assets/qa.js?v={V}"></script>'))

# ── Reviews ──────────────────────────────────────────────────────
write("reviews.html", page(
    "KTU College Reviews & Reel Reviews by Verified Students | KTU Campus",
    "Honest reviews and Instagram/YouTube reel reviews of KTU engineering colleges in Kerala, only from students verified with their college ID.",
    f"""
<section class="sec">
  <div class="filters f-reviews">
    <select id="rvdist" aria-label="District"><option value="">All districts</option>{dist_opts}</select>
    <p class="count f-count" id="rvcount"></p>
    <a class="btn btn-sm f-btn" data-mycollege href="/verify">★ Review your college</a>
  </div>
  <div class="sec-head"><div><h2>🎬 Reel reviews</h2><p class="meta">Tap to play. Videos stay on Instagram / YouTube.</p></div></div>
  <div class="reels" id="rvreels"><p class="meta">Loading…</p></div>
  <div class="sec-head" style="margin-top:22px"><div><h2>Written reviews</h2></div></div>
  <div class="rgrid" id="rvlist"><p class="meta">Loading…</p></div>
</section>""", "/reviews",
    hero='<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › Reviews</div><h1>Student reviews</h1><p>Reels and written reviews of KTU colleges — only from verified students, anonymous or named</p><p class="hero-badge">✓ Every review is from a student verified with their college ID</p></div>',
    script=f'<script type="module" src="/assets/reviews.js?v={V}"></script>'))

# ── Compare ──────────────────────────────────────────────────────
write("compare.html", page(
    "Compare KTU Engineering Colleges Side by Side | KTU Campus",
    "Compare up to three KTU engineering colleges: KTU pass %, student ratings, fees, placements and KEAM last ranks, side by side.",
    """
<section class="sec">
  <div class="panel">
    <div class="cmp-pick" id="cmp-pick"></div>
    <button class="btn btn-ghost btn-sm hide" id="cmp-share" type="button" style="margin-top:10px">↗ Share this comparison</button>
  </div>
  <div id="cmp-table" style="margin-top:18px"><p class="meta">Loading…</p></div>
</section>""", "/compare",
    hero='<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › Compare</div><h1>Compare colleges</h1><p>KTU results, student ratings, fees, placements and KEAM last ranks — side by side</p></div>',
    script=f'<script type="module" src="/assets/compare.js?v={V}"></script>'))

# ── KEAM rank predictor ──────────────────────────────────────────
write("keam.html", page(
    "KEAM Rank Predictor 2027: Which College & Branch Can I Get? | KTU Campus",
    "Enter your KEAM rank and category to see which Kerala engineering colleges and branches you can get, from CEE Kerala's latest last-rank tables.",
    """
<section class="sec">
  <form class="panel kp-form" id="kp-form" novalidate>
    <div class="kp-grid">
      <div class="field"><label for="kp-rank">Your KEAM rank</label><input id="kp-rank" type="number" min="1" inputmode="numeric" placeholder="e.g. 12500"></div>
      <div class="field"><label for="kp-cat">Category</label><select id="kp-cat"></select></div>
      <div class="field"><label for="kp-branch">Branch</label><select id="kp-branch"></select></div>
      <div class="field"><label for="kp-dist">District</label><select id="kp-dist"></select></div>
      <div class="field"><label for="kp-type">College type</label><select id="kp-type"><option value="">All</option><option value="gov">Government / aided</option><option value="sf">Self-financing</option></select></div>
      <div class="field"><label for="kp-college">College</label><select id="kp-college"></select></div>
    </div>
    <button class="btn" type="submit">Show my options</button>
    <p class="meta" id="kp-src" style="margin:10px 0 0"></p>
  </form>
  <div id="kp-out" style="margin-top:18px"></div>
  <div class="panel" style="margin-top:18px">
    <h2>How this works</h2>
    <p>We compare your rank with the <b>last rank allotted</b> in each college and branch in CEE Kerala's latest allotment. <b>Likely</b>: your rank is well inside last year's cut-off. <b>Possible</b>: just inside. <b>Reach</b>: slightly outside, but these often open up in later rounds. If you're in a reserved category, you're matched on both State merit and your category, whichever is better.</p>
    <p class="meta">Cut-offs change every year with seats and applicants. Use this to shortlist, then fill your options on cee.kerala.gov.in. See the full <a href="/keam-cutoff">college-wise cut-off tables for every branch</a>.</p>
  </div>
</section>""", "/keam",
    hero='<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › KEAM</div><h1>KEAM rank predictor</h1><p>Your rank → the colleges and branches you can get, from official CEE Kerala last ranks</p></div>',
    script=f'<script type="module" src="/assets/keam.js?v={V}"></script>'))

# ── Best-of pages (one per district, government, self-financing) ──
BEST_PAGES = []


def best_page(path, h1, lead, group):
    withres = [c for c in ranked if c in group]
    rest = sorted([c for c in group if not c.get("result")], key=lambda c: c["name"])
    rows = "".join(rank_row(c, i + 1) for i, c in enumerate(withres))
    top3 = ",".join(c["id"] for c in withres[:3])
    items = ",".join(json.dumps({"@type": "ListItem", "position": i + 1, "url": f'{SITE}/{c["id"]}', "name": c["name"]}) for i, c in enumerate(withres))
    first = withres[0] if withres else None
    intro = (f'{e(first["name"])} has the highest KTU pass rate here, at {first["result"]["pct"]:.1f}% '
             f'({first["result"]["passed"]} of {first["result"]["registered"]} students passed, B.Tech {e(META["batch"])}). ' if first else "")
    body = f"""
<section class="sec">
  <div class="panel" style="margin-bottom:18px">
    <p style="margin:0">{intro}This list ranks {len(withres)} college{"s" if len(withres) != 1 else ""} by the official KTU college-wise pass percentage. Student ratings come from verified students on KTU Campus.</p>
    <div class="row" style="margin-top:12px">{f'<a class="btn btn-sm" href="/compare?c={top3}">Compare the top {min(3, len(withres))}</a>' if len(withres) > 1 else ""}<a class="btn btn-ghost btn-sm" href="/ranking">Full KTU ranking</a><a class="btn btn-ghost btn-sm" href="/keam">KEAM rank predictor</a></div>
  </div>
  {f'<div class="panel ranklist">{rows}</div>' if rows else ""}
  {f'<h2 style="margin-top:22px">Other colleges</h2><p class="meta">No KTU result data for this batch.</p><div class="grid">' + "".join(card_html(c) for c in rest) + "</div>" if rest else ""}
</section>
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"ItemList","name":{json.dumps(h1)},"itemListElement":[{items}]}}</script>"""
    write(path + ".html", page(
        f"{h1} ({META['batch'].replace('–', '-')} KTU results) | KTU Campus", lead, body, "/" + path,
        hero=f'<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › Best colleges</div><h1>{e(h1)}</h1><p>{e(lead)}</p></div>',
        script=f'<script type="module" src="/assets/best.js?v={V}"></script>'))
    BEST_PAGES.append(path)


for d in DISTRICTS:
    grp = [c for c in colleges if c["district"] == d]
    if grp:
        best_page(best_path(d), f"Best Engineering Colleges in {d}",
                  f"All {len(grp)} KTU engineering colleges in {d}, ranked by official KTU pass results, with student reviews and ratings.", grp)
best_page("best-government-engineering-colleges-in-kerala", "Best Government Engineering Colleges in Kerala",
          "Government and aided KTU engineering colleges ranked by official KTU pass results, with student reviews.", [c for c in colleges if is_gov(c)])
best_page("best-self-financing-engineering-colleges-in-kerala", "Best Self-financing Engineering Colleges in Kerala",
          "Self-financing KTU engineering colleges ranked by official KTU pass results, with student reviews.", [c for c in colleges if not is_gov(c)])


# ── KEAM cut-off pages (one per branch) ──────────────────────────
if KEAM:
    by_course = {}
    for r in KEAM["rows"]:
        if r.get("sm") and r.get("cid") in by_id:
            by_course.setdefault(r["course"], []).append(r)
    for course, rows in sorted(by_course.items(), key=lambda kv: -len(kv[1])):
        if len(rows) < 4:
            continue
        rows = sorted(rows, key=lambda r: r["sm"])
        label, path = cut_label(course), cut_path(course)
        def sf(r):
            sc_ = SEATS["colleges"].get(r["cid"])
            return next((b for b in sc_["branches"] if b["name"] == r["course"]), None) if sc_ else None
        trs = "".join(
            f'<tr><td>{i + 1}</td><th scope="row"><a href="/{r["cid"]}">{e(by_id[r["cid"]]["name"])}</a>'
            f'<small>{e(by_id[r["cid"]]["district"])} · {KTYPE.get(r["type"], "")}</small></th>'
            + "".join(f'<td>{r[k]:,}</td>' if r.get(k) else "<td>–</td>" for k, _ in CUT_CATS)
            + (f'<td>{sf(r)["seats"]}</td>' if sf(r) else "<td>–</td>")
            + (f'<td>{inr(sf(r)["fee"])}</td>' if sf(r) and sf(r).get("fee") else "<td>–</td>") + "</tr>"
            for i, r in enumerate(rows))
        gov = [r for r in rows if r["type"] in ("G", "N")]
        sf = [r for r in rows if r["type"] == "S"]
        top = rows[0]
        faq = [
            (f"Which college has the lowest KEAM cut-off for {label}?",
             f'{by_id[top["cid"]]["name"]}: the last State merit rank allotted was {top["sm"]:,} in the {KEAM["round"]}.'),
            (f"What KEAM rank do I need for {label} in a government college?",
             (f'In the {KEAM["round"]}, State merit last ranks for {label} in government and government-controlled colleges ranged from '
              f'{gov[0]["sm"]:,} ({by_id[gov[0]["cid"]]["name"]}) to {gov[-1]["sm"]:,} ({by_id[gov[-1]["cid"]]["name"]}).') if gov else
             f"No government college offered {label} in this allotment."),
            (f"What KEAM rank do I need for {label} in a self-financing college?",
             (f'Self-financing colleges closed {label} between ranks {sf[0]["sm"]:,} and {sf[-1]["sm"]:,} (State merit).') if sf else
             f"No self-financing college offered {label} in this allotment."),
        ]
        faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
        crumbs_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "KTU Campus", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "KEAM cut-offs", "item": SITE + "/keam-cutoff"},
            {"@type": "ListItem", "position": 3, "name": label, "item": f"{SITE}/{path}"}]}
        h1 = f"KEAM Cut-off for {label} in Kerala"
        lead = (f"College-wise KEAM last ranks for {label} in {len(rows)} KTU colleges, by category — "
                f"{KEAM['round']} (CEE Kerala, {KEAM['date']}).")
        body = f"""
<section class="sec">
  <div class="panel" style="margin-bottom:18px">
    <p style="margin:0">The table shows the <b>last rank allotted</b> in each college for {e(label)}. If your KEAM rank is lower (better) than a college's last rank in your category, you had a good chance of a seat there. Ranks are sorted by State merit (SM).</p>
    <div class="row" style="margin-top:12px"><a class="btn btn-sm" href="/keam?branch={quote(course)}">Check my rank</a><a class="btn btn-ghost btn-sm" href="/keam-cutoff">All branches</a></div>
  </div>
  <div class="panel"><div class="tablewrap"><table class="keam cut"><thead><tr><th>#</th><th>College</th>{"".join(f'<th>{l}</th>' for _, l in CUT_CATS)}<th>Seats</th><th>Fee / yr</th></tr></thead><tbody>{trs}</tbody></table></div>
  <p class="meta">SM = State merit, EZ = Ezhava, MU = Muslim, BH = OBC Hindu, LA = Latin Catholic, SC/ST, EWS. A dash means no seat in that category. Fee / yr = lowest CEE-allotted fee for 2026-27. Sources: CEE Kerala last-rank list ({e(KEAM["date"])}), KEAM 2026 prospectus and CEE fee notification.</p></div>
  <div class="panel" style="margin-top:18px"><h2>Common questions</h2>{faq_html}</div>
</section>
<script type="application/ld+json">{json.dumps(faq_ld)}</script>
<script type="application/ld+json">{json.dumps(crumbs_ld)}</script>"""
        write(path + ".html", page(
            f"KEAM 2026 Cut-off for {label}: College-wise Last Ranks | KTU Campus", lead, body, "/" + path,
            hero=f'<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › <a href="/keam-cutoff">KEAM cut-offs</a></div><h1>{e(h1)}</h1><p>{e(lead)}</p></div>'))
        CUT_PAGES.append((path, label, len(rows)))


    # ── Rank-range pages: "colleges for KEAM rank 10,000 to 20,000" ──
    RANGES = [(1, 5000), (5000, 10000), (10000, 20000), (20000, 30000), (30000, 40000), (40000, 50000), (50000, 70000)]
    RANGE_PAGES = []
    allrows = sorted([r for r in KEAM["rows"] if r.get("sm") and r.get("cid") in by_id], key=lambda r: r["sm"])
    for a, b in RANGES:
        band = [r for r in allrows if a <= r["sm"] < b]
        if not band:
            continue
        path = f"keam-rank-{a if a > 1 else 0}-to-{b}"
        lbl = f"{a:,} to {b:,}" if a > 1 else f"under {b:,}"
        h1 = f"Colleges for KEAM Rank {lbl[0].upper() + lbl[1:]}"
        trs = "".join(
            f'<tr><td>{r["sm"]:,}</td><th scope="row"><a href="/{r["cid"]}">{e(by_id[r["cid"]]["name"])}</a><small>{e(by_id[r["cid"]]["district"])} · {KTYPE.get(r["type"], "")}</small></th>'
            f'<td class="br">' + (f'<a href="/{cut_path(r["course"])}">{e(r["course"])}</a>' if r["course"] in SHORT else e(r["course"])) + '</td></tr>'
            for r in band)
        gov = [r for r in band if r["type"] in ("G", "N")]
        cse = [r for r in band if r["course"] == "Computer Science and Engineering"]
        lead = (f"{len(band)} college-branch options whose last State merit rank fell between {a:,} and {b:,} in the {KEAM['round']}"
                f" — {len(gov)} in government or government-controlled colleges.")
        faq = [(f"Which colleges can I get with a KEAM rank of {lbl}?",
                f"In the {KEAM['round']}, {len(band)} branches in {len({r['cid'] for r in band})} colleges closed with a State merit last rank in this range, "
                f"including {', '.join(list(dict.fromkeys(by_id[r['cid']]['name'] for r in band))[:5])}."),
               (f"Can I get Computer Science with a KEAM rank of {lbl}?",
                (f"Yes. {len(cse)} colleges closed CSE in this range, e.g. {by_id[cse[0]['cid']]['name']} (last rank {cse[0]['sm']:,})." if cse else
                 "No college closed CSE (State merit) within this range; check the next range or related branches."))]
        nav = " · ".join((f"<b>{('Under ' + format(y, ',')) if x == 1 else format(x, ',') + '–' + format(y, ',')}</b>" if (x, y) == (a, b) else
                          f'<a href="/keam-rank-{x if x > 1 else 0}-to-{y}">{("Under " + format(y, ",")) if x == 1 else format(x, ",") + "–" + format(y, ",")}</a>') for x, y in RANGES)
        body = f"""
<section class="sec">
  <div class="panel" style="margin-bottom:18px">
    <p style="margin:0">These branches closed (last rank allotted, State merit) between ranks {a:,} and {b:,}. With a rank in this range you can expect the options lower in the list; reserved-category students often get options above. Ranks rise and fall a little each year.</p>
    <p class="meta" style="margin:10px 0 0">Other ranges: {nav}</p>
    <div class="row" style="margin-top:12px"><a class="btn btn-sm" href="/keam?rank={a if a > 1 else ''}">Check my exact rank</a><a class="btn btn-ghost btn-sm" href="/keam-cutoff">Cut-offs by branch</a></div>
  </div>
  <div class="panel"><div class="tablewrap"><table class="keam cut rng"><thead><tr><th>Last rank (SM)</th><th>College</th><th>Branch</th></tr></thead><tbody>{trs}</tbody></table></div>
  <p class="meta">Source: CEE Kerala last-rank list, {e(KEAM["date"])}.</p></div>
  <div class="panel" style="margin-top:18px"><h2>Common questions</h2>{"".join(f"<h3>{e(q)}</h3><p>{e(x)}</p>" for q, x in faq)}</div>
</section>
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in faq]})}</script>"""
        write(path + ".html", page(f"{h1} – KEAM 2026 Last Ranks | KTU Campus", lead, body, "/" + path,
              hero=f'<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › <a href="/keam-cutoff">KEAM cut-offs</a></div><h1>{e(h1)}</h1><p>{e(lead)}</p></div>'))
        RANGE_PAGES.append((path, lbl, len(band)))

    links = "".join(f'<a class="cut-link" href="/{p}"><b>{e(l)}</b><small>{n} colleges</small></a>' for p, l, n in CUT_PAGES)
    rlinks = "".join(f'<a class="cut-link" href="/{p}"><b>Rank {e(l)}</b><small>{n} options</small></a>' for p, l, n in RANGE_PAGES)
    write("keam-cutoff.html", page(
        "KEAM 2026 Cut-off Ranks for Every Branch & College in Kerala | KTU Campus",
        f"KEAM last ranks for CSE, ECE, EEE, Mechanical, Civil, AI and more, college-wise and category-wise, from the {KEAM['round']}.",
        f'<section class="sec"><div class="panel" style="margin-bottom:18px"><p style="margin:0">Pick a branch to see the last KEAM rank allotted in every KTU college, for each category. Or <a href="/keam">enter your rank</a> to see where you can get in.</p></div><h2>By branch</h2><div class="cut-links">{links}</div><h2 style="margin-top:22px">By rank</h2><div class="cut-links">{rlinks}</div></section>',
        "/keam-cutoff",
        hero=f'<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › KEAM cut-offs</div><h1>KEAM cut-off ranks by branch</h1><p>College-wise last ranks from CEE Kerala — {e(KEAM["round"])}</p></div>'))

# ── 404, sitemap, robots ─────────────────────────────────────────
write("404.html", page("Page not found | KTU Campus", "Page not found.",
                       '<section class="panel" style="margin:18px 0 40px"><h2>Page not found</h2><p><a href="/">See all colleges</a></p></section>',
                       "/404.html", extra_head='<meta name="robots" content="noindex">'))
today = date.today().isoformat()
urls = [SITE + "/", SITE + "/reviews", SITE + "/ranking", SITE + "/compare", SITE + "/keam", SITE + "/keam-cutoff"] + [f"{SITE}/{p}" for p, _, _ in CUT_PAGES + RANGE_PAGES] + [SITE + "/qa"] + [f"{SITE}/{p}" for p in BEST_PAGES] + [f'{SITE}/{c["id"]}' for c in colleges] + [SITE + "/privacy"]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nDisallow: /admin\nDisallow: /verify\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(colleges)} college pages for {SITE}")
