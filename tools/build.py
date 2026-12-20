#!/usr/bin/env python3
"""Builds the static pages from data/colleges.json.

Run from the repository root:  python3 tools/build.py
Writes index.html, <id>.html for each college, verify.html, admin.html, privacy.html, 404.html,
sitemap.xml and robots.txt. Commit the output; GitHub Pages serves it as is.
"""
import html
import json
import os
import shutil
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://" + open(os.path.join(ROOT, "CNAME")).read().strip()
V = "5"  # bump to refresh cached CSS/JS
colleges = json.load(open(os.path.join(ROOT, "data", "colleges.json"), encoding="utf-8"))
DISTRICTS = ["Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha", "Kottayam", "Idukki", "Ernakulam",
             "Thrissur", "Palakkad", "Malappuram", "Kozhikode", "Wayanad", "Kannur", "Kasaragod"]
e = html.escape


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
<meta name="theme-color" content="#0b1b3f">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%23f59e0b'/><text x='16' y='22' font-size='16' text-anchor='middle' font-family='Arial' font-weight='900' fill='%230b1b3f'>K</text></svg>">
<link rel="stylesheet" href="/assets/style.css?v={V}">
{extra_head}
</head>
<body{body_attr}>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="/"><span class="logo">K</span><span>KTU Colleges<small>by KTUNotes</small></span></a>
    <nav><a href="/">All colleges</a><a href="https://ktunotes.in/">KTU Notes</a><span id="account"></span></nav>
  </div>
  {hero}
</header>
<main class="wrap">
{body}
</main>
<footer>
  <div class="wrap">
    <span>© {date.today().year} KTUNotes · Ratings are students' own opinions. Not affiliated with KTU or any college.</span>
    <span><a href="/privacy">Privacy</a> · <a href="https://ktunotes.in/">ktunotes.in</a></span>
  </div>
</footer>
<script type="module" src="/assets/app.js?v={V}"></script>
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
cards = "".join(
    f'<a class="card" href="/{c["id"]}"><h3>{e(c["name"])}</h3>'
    f'<div class="meta">{e(c["place"])}, {e(c["district"])}</div></a>'
    for c in sorted(colleges, key=lambda c: c["name"])
)
home_hero = """<div class="wrap hero"><h1>KTU engineering colleges, rated by students</h1>
<p>Honest ratings for faculty, placements, labs, hostel and campus life at every KTU-affiliated college in Kerala. Reviews are anonymous; verified students get a badge.</p></div>"""
home_body = f"""
<div class="filters">
  <input id="q" type="search" placeholder="Search by college name, code or place" aria-label="Search colleges">
  <select id="dist" aria-label="District"><option value="">All districts</option>{"".join(f"<option>{d}</option>" for d in DISTRICTS)}</select>
  <select id="type" aria-label="Type"><option value="">Government + self-financing</option><option value="gov">Government</option><option value="sf">Self-financing</option></select>
  <select id="sort" aria-label="Sort"><option value="name">A–Z</option><option value="rating">Top rated</option><option value="reviews">Most reviewed</option><option value="oldest">Oldest first</option></select>
</div>
<p class="count" id="count">{len(colleges)} colleges</p>
<div class="grid" id="grid">{cards}</div>
"""
ld_home = {"@context": "https://schema.org", "@type": "WebSite", "name": "KTU Colleges by KTUNotes", "url": SITE + "/"}
write("index.html", page(
    "KTU Colleges – Student Ratings & Reviews of Kerala Engineering Colleges",
    f"Compare all {len(colleges)} KTU-affiliated engineering colleges in Kerala. Student ratings for faculty, placements, labs, hostel and campus life, plus fees reported by students.",
    home_body, "/", hero=home_hero,
    script=f'<script type="module" src="/assets/home.js?v={V}"></script>',
    extra_head=f'<script type="application/ld+json">{json.dumps(ld_home)}</script>',
))

# ── College pages ────────────────────────────────────────────────
for d in ("c", "verify", "admin", "privacy"):
    shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
if os.path.exists(os.path.join(ROOT, ".nojekyll")):
    os.remove(os.path.join(ROOT, ".nojekyll"))
for c in colleges:
    loc = c["place"] if c["place"] == c["district"] else f'{c["place"]}, {c["district"]}'
    hero = f"""<div class="wrap hero">
  <div class="crumbs"><a href="/">All colleges</a> › <a href="/?d={e(c["district"])}">{e(c["district"])}</a></div>
  <h1>{e(c["name"])}</h1>
  <p>{e(loc)} · {"Government" if is_gov(c) else "Self-financing"} · KTU affiliated</p>
</div>"""
    facts = [("College code", c["code"]), ("Location", loc), ("District", c["district"]),
             ("Established", str(c["year"]) if c["year"] else ""), ("Type", c["type"]), ("Managed by", c["management"])]
    facts_html = "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in facts if v)
    body = f"""
<div class="layout">
  <div>
    <section class="panel" style="margin-bottom:18px"><h2>Student ratings</h2><div id="summary"><p class="meta">Loading ratings…</p></div></section>
    <section class="panel"><h2>Reviews</h2><div id="reviews"><p class="meta">Loading reviews…</p></div></section>
  </div>
  <aside>
    <section class="panel" style="margin-bottom:18px"><h2>About</h2><dl class="facts">{facts_html}</dl></section>
    <section class="panel" id="rate">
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
        <p class="note">Your name and email are never shown. Reviews appear as “Student” and are published after a quick check. <a href="/verify">Verify with your college ID</a> to get a “Verified student” badge.</p>
        <button class="btn" type="submit">Submit review</button>
      </form>
    </section>
  </aside>
</div>
"""
    ld = {"@context": "https://schema.org", "@type": "CollegeOrUniversity", "name": c["name"],
          "address": {"@type": "PostalAddress", "addressLocality": c["place"], "addressRegion": "Kerala", "addressCountry": "IN"},
          "url": f'{SITE}/{c["id"]}'}
    if c["year"]:
        ld["foundingDate"] = str(c["year"])
    write(f'{c["id"]}.html', page(
        f'{c["name"]} – Reviews, Ratings, Fees & Placements | KTU Colleges',
        f'Student ratings and reviews of {c["name"]}, {loc} (KTU code {c["code"]}): faculty, placements, labs, hostel, campus life and fees.',
        body, f'/{c["id"]}', hero=hero,
        script=f'<script type="module" src="/assets/college.js?v={V}"></script>',
        extra_head=f'<script type="application/ld+json">{json.dumps(ld)}</script>',
        body_attr=f' data-college="{c["id"]}"',
    ))

# ── Verify ───────────────────────────────────────────────────────
write("verify.html", page(
    "Verify you're a student | KTU Colleges", "Upload your college ID once to get a Verified student badge on your reviews.",
    """
<div class="layout" style="grid-template-columns:1fr"><section class="panel" style="max-width:640px">
  <h2>Verify you're a student</h2>
  <p class="meta">Optional. Verified students get a “✓ Verified student” badge on their reviews. Your name is still never shown.</p>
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
    "Admin | KTU Colleges", "Admin", """
<div style="margin:18px 0 40px">
  <div id="agate" class="panel"><p class="meta">Loading…</p></div>
  <div id="apanel" class="hide" style="display:grid;gap:18px">
    <section class="panel"><h2>Reviews waiting (<span id="nrev">0</span>)</h2><div id="areviews"></div></section>
    <section class="panel"><h2>ID verifications waiting (<span id="nver">0</span>)</h2><div id="aver"></div></section>
    <section class="panel"><h2>Published reviews</h2><select id="pcol" style="width:100%;padding:10px;border-radius:10px;border:1px solid var(--line);font:inherit"></select><div id="apub"></div></section>
  </div>
</div>""", "/admin", script=f'<script type="module" src="/assets/admin.js?v={V}"></script>',
    extra_head='<meta name="robots" content="noindex">'))

# ── Privacy ──────────────────────────────────────────────────────
write("privacy.html", page(
    "Privacy | KTU Colleges", "How KTU Colleges by KTUNotes handles sign-ins, reviews and ID photos.", """
<section class="panel" style="margin:18px 0 40px;max-width:760px">
  <h2>Privacy</h2>
  <p><b>Browsing</b> needs no account. To rate a college you sign in with Google; we receive your name and email address from Google, used only to manage your account and stop duplicate or fake reviews.</p>
  <p><b>Reviews are anonymous.</b> Your ratings, review text, course, batch, fee and placement details are shown publicly without your name or email. You can edit or delete your review at any time. Reviews are checked before they're published.</p>
  <p><b>College ID photos</b> (optional) are visible only to KTUNotes admins and are deleted as soon as they've been checked. We keep only whether you're verified and for which college. You can withdraw a waiting photo at any time on the Verify page.</p>
  <p>Data is stored in Google Firebase (Firestore, Mumbai region) under the KTUNotes project. We don't sell data or show it to colleges.</p>
  <p><b>Delete your account and data:</b> delete your reviews from each college page, then email <a href="mailto:ktunotes.in@gmail.com?subject=Delete%20my%20KTU%20Colleges%20account">ktunotes.in@gmail.com</a> from the same Google account; we delete everything within 7 days. See also the <a href="https://ktunotes.in/privacy-policy/">KTUNotes privacy policy</a>.</p>
</section>""", "/privacy"))

# ── 404, sitemap, robots ─────────────────────────────────────────
write("404.html", page("Page not found | KTU Colleges", "Page not found.",
                       '<section class="panel" style="margin:18px 0 40px"><h2>Page not found</h2><p><a href="/">See all colleges</a></p></section>',
                       "/404.html", extra_head='<meta name="robots" content="noindex">'))
today = date.today().isoformat()
urls = [SITE + "/"] + [f'{SITE}/{c["id"]}' for c in colleges] + [SITE + "/privacy"]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nDisallow: /admin\nDisallow: /verify\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(colleges)} college pages for {SITE}")
