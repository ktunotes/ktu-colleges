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
V = "12"  # bump to refresh cached CSS/JS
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
<meta property="og:site_name" content="KTU Campus">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap">
<meta name="theme-color" content="#0b1b3f">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='%23f59e0b'/><text x='16' y='22' font-size='16' text-anchor='middle' font-family='Arial' font-weight='900' fill='%230b1b3f'>K</text></svg>">
<link rel="stylesheet" href="/assets/style.css?v={V}">
{extra_head}
</head>
<body{body_attr}>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="/"><span class="logo">K</span><span>KTU Campus<small>by KTUNotes</small></span></a>
    <nav><a href="/#all">Colleges</a><a href="/reviews">Reviews</a><a href="/ranking">Ranking</a><a href="/events">Events</a><a href="/qa">Q&amp;A</a><a class="nav-ext" href="https://ktunotes.in/">KTU Notes</a><span id="account"></span></nav>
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
META = json.load(open(os.path.join(ROOT, "data", "results-meta.json"), encoding="utf-8"))
ranked = sorted([c for c in colleges if c.get("result")], key=lambda c: c["result"]["rank"])
by_id = {c["id"]: c for c in colleges}


def where(c):
    return c["place"] if c["place"] == c["district"] else f'{c["place"]}, {c["district"]}'


def rank_row(c, i=None, show_type=True):
    r = c["result"]
    pos = i if i is not None else r["rank"]
    medal = {1: "gold", 2: "silver", 3: "bronze"}.get(pos, "")
    return (f'<a class="rk" href="/{c["id"]}"><span class="rk-n {medal}">{pos}</span>'
            f'<span class="rk-main"><b>{e(c["name"])}</b><small>{e(where(c))}'
            f'{" · Government" if show_type and is_gov(c) else ""}</small>'
            f'<span class="rk-bar"><i style="width:{r["pct"]}%"></i></span></span>'
            f'<span class="rk-pct">{r["pct"]:.1f}%<small>{r["passed"]}/{r["registered"]}</small></span></a>')


top10 = "".join(rank_row(c) for c in ranked[:10])
gov_top = "".join(rank_row(c, i + 1, False) for i, c in enumerate([c for c in ranked if is_gov(c)][:5]))
sf_top = "".join(rank_row(c, i + 1, False) for i, c in enumerate([c for c in ranked if not is_gov(c)][:5]))
dist_counts = {d: sum(1 for c in colleges if c["district"] == d) for d in DISTRICTS}
dist_chips = "".join(f'<a class="chip" href="/?d={d}#all">{d}<span>{n}</span></a>' for d, n in dist_counts.items() if n)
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
    <div class="hero-ctas"><a class="btn btn-amber" data-mycollege href="/verify">★ Review your college</a><a class="btn btn-light" href="/reviews">🎬 Watch reel reviews</a></div>
  </div>
  <div class="stats">
    <div><b>{len(colleges)}</b><span>colleges</span></div>
    <div><b>{n_gov}</b><span>government</span></div>
    <div><b>{META["total"]}</b><span>ranked by KTU results</span></div>
    <div><b id="nrev">–</b><span>student reviews</span></div>
  </div>
</div>"""
home_body = f"""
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
        <a class="btn btn-ghost btn-sm" href="/events">All events →</a></div>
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
  <div class="sec-head"><div><h2>Browse by district</h2></div></div>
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
for c in colleges:
    loc = c["place"] if c["place"] == c["district"] else f'{c["place"]}, {c["district"]}'
    hero = f"""<div class="wrap hero">
  <div class="crumbs"><a href="/">All colleges</a> › <a href="/?d={e(c["district"])}">{e(c["district"])}</a></div>
  <h1>{e(c["name"])}</h1>
  <p>{e(loc)} · {"Government" if is_gov(c) else "Self-financing"} · KTU affiliated</p>
  <div class="hero-ctas"><a class="btn btn-amber btn-sm" href="#rate">★ Write a review</a><a class="btn btn-light btn-sm" href="#reviews-sec">🎬 Reel reviews</a><a class="btn btn-light btn-sm" href="#community">Events · Feedback · Q&amp;A</a></div>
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
    body = f"""
<div class="layout">
  <div>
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
    <section class="panel" id="community">
      <div class="ctabs" role="tablist">
        <button class="on" data-tab="events">Events <span id="nev"></span></button>
        <button data-tab="feedback">Feedback <span id="nfb"></span></button>
        <button data-tab="qa">Q&amp;A <span id="nqa"></span></button>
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
    </section>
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
    write(f'{c["id"]}.html', page(
        f'{c["name"]} – KTU Result, Reviews, Fees & Placements | KTU Campus',
        (f'{c["name"]}, {loc}: KTU rank #{r["rank"]} with {r["pct"]}% B.Tech pass ({META["batch"]}). ' if r else f'{c["name"]}, {loc}. ')
        + 'Student reviews, events, feedback and Q&A on faculty, placements, labs, hostel and fees.',
        body, f'/{c["id"]}', hero=hero,
        script=f'<script type="module" src="/assets/college.js?v={V}"></script><script type="module" src="/assets/community.js?v={V}"></script>',
        extra_head=f'<script type="application/ld+json">{json.dumps(ld)}</script>',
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
    <section class="panel"><h2>Reel reviews waiting (<span id="n-reels">0</span>)</h2><div id="q-reels"></div></section>
    <section class="panel"><h2>Events waiting (<span id="n-events">0</span>)</h2><div id="q-events"></div></section>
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
write("events.html", page(
    "KTU College Events, Tech Fests & Hackathons | KTU Campus",
    "Upcoming tech fests, hackathons, workshops and cultural fests at KTU engineering colleges in Kerala, posted by verified students.",
    f"""
<section class="sec">
  <div class="filters f-events">
    <select id="ekind" aria-label="Event type"></select>
    <select id="edist" aria-label="District"><option value="">All districts</option>{dist_opts}</select>
    <label class="row" style="font-size:14px"><input type="checkbox" id="epast"> Past events</label>
    <a class="btn btn-sm f-btn" id="epost" href="/verify">+ Post your college's event</a>
  </div>
  <p class="count" id="ecount"></p>
  <div class="panel" id="elist"><p class="meta">Loading events…</p></div>
</section>""", "/events",
    hero='<div class="wrap hero"><div class="crumbs"><a href="/">Home</a> › Events</div><h1>Events at KTU colleges</h1><p>Tech fests, hackathons, workshops and cultural fests, posted by verified students</p></div>',
    script=f'<script type="module" src="/assets/events.js?v={V}"></script>'))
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

# ── 404, sitemap, robots ─────────────────────────────────────────
write("404.html", page("Page not found | KTU Campus", "Page not found.",
                       '<section class="panel" style="margin:18px 0 40px"><h2>Page not found</h2><p><a href="/">See all colleges</a></p></section>',
                       "/404.html", extra_head='<meta name="robots" content="noindex">'))
today = date.today().isoformat()
urls = [SITE + "/", SITE + "/reviews", SITE + "/ranking", SITE + "/events", SITE + "/qa"] + [f'{SITE}/{c["id"]}' for c in colleges] + [SITE + "/privacy"]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nDisallow: /admin\nDisallow: /verify\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(colleges)} college pages for {SITE}")
