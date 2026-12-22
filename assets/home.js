// Home: all-colleges search/filters, KTU-results sort, "Top rated by students" from meta/stats.
import { db, esc, stars } from "./app.js";
import { doc, getDoc } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const list = await fetch("/data/colleges.json").then((r) => r.json());
const byId = Object.fromEntries(list.map((c) => [c.id, c]));

const $ = (id) => document.getElementById(id);
const q = $("q"), dist = $("dist"), type = $("type"), sort = $("sort"), grid = $("grid"), count = $("count");

const params = new URLSearchParams(location.search);
if (params.get("q")) q.value = params.get("q");
if (params.get("d")) dist.value = params.get("d");
if ((params.get("q") || params.get("d")) && !location.hash) $("all").scrollIntoView();

let stats = {};

function card(c) {
  const st = stats[c.id];
  const gov = c.type.startsWith("Government");
  const r = c.result;
  return `<a class="card" href="/${c.id}">
    <h3>${esc(c.name)}</h3>
    <div class="meta">${esc(c.place)}${c.place !== c.district ? ", " + esc(c.district) : ""}${c.year ? " · Since " + c.year : ""}</div>
    <div class="tags"><span class="tag ${gov ? "gov" : ""}">${gov ? "Government" : "Self-financing"}</span>${c.code ? `<span class="tag code">${esc(c.code)}</span>` : ""}${r ? `<span class="res-tag">KTU #${r.rank} · ${r.pct.toFixed(1)}% pass</span>` : ""}</div>
    <div class="rate">${st && st.n ? `${stars(st.avg)} <b>${st.avg.toFixed(1)}</b> · ${st.n} review${st.n > 1 ? "s" : ""}` : "No reviews yet — be the first"}</div>
  </a>`;
}

const STEP = 12;
let shown = STEP;
const moreBtn = document.createElement("button");
moreBtn.type = "button";
moreBtn.className = "more-btn";
grid.after(moreBtn);
moreBtn.onclick = () => { shown += STEP * 2; render(true); };

function render(keep) {
  if (keep !== true) shown = STEP;
  const words = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const rows = list.filter((c) => {
    if (dist.value && c.district !== dist.value) return false;
    if (type.value === "gov" && !c.type.startsWith("Government")) return false;
    if (type.value === "sf" && c.type.startsWith("Government")) return false;
    const hay = `${c.name} ${c.code} ${c.place} ${c.district} ${c.management}`.toLowerCase();
    return words.every((w) => hay.includes(w));
  });
  const avg = (c) => (stats[c.id] && stats[c.id].n ? stats[c.id].avg : -1);
  const n = (c) => (stats[c.id] ? stats[c.id].n || 0 : 0);
  const rk = (c) => (c.result ? c.result.rank : 999);
  if (sort.value === "results") rows.sort((a, b) => rk(a) - rk(b) || a.name.localeCompare(b.name));
  else if (sort.value === "rating") rows.sort((a, b) => avg(b) - avg(a) || n(b) - n(a) || rk(a) - rk(b));
  else if (sort.value === "reviews") rows.sort((a, b) => n(b) - n(a) || a.name.localeCompare(b.name));
  else if (sort.value === "oldest") rows.sort((a, b) => (a.year || 9999) - (b.year || 9999));
  else rows.sort((a, b) => a.name.localeCompare(b.name));
  count.textContent = `${rows.length} college${rows.length === 1 ? "" : "s"}`;
  grid.innerHTML = rows.length ? rows.slice(0, shown).map(card).join("") : `<p class="empty">No colleges match. Try a different name or district.</p>`;
  const left = rows.length - shown;
  moreBtn.hidden = left <= 0;
  moreBtn.textContent = `Show ${Math.min(left, STEP * 2)} more (${left} left)`;
}

function renderTopRated() {
  const rated = Object.entries(stats).filter(([id, s]) => byId[id] && s.n > 0)
    .sort((a, b) => b[1].avg - a[1].avg || b[1].n - a[1].n).slice(0, 6);
  const total = Object.values(stats).reduce((a, s) => a + (s.n || 0), 0);
  $("nrev").textContent = total.toLocaleString("en-IN");
  if (rated.length) $("toprated").innerHTML = rated.map(([id]) => card(byId[id])).join("");
}

[q, dist, type, sort].forEach((el) => el.addEventListener("input", render));
render();

try {
  const s = await getDoc(doc(db, "meta", "stats"));
  if (s.exists()) stats = s.data().colleges || {};
} catch (e) { /* ratings stay hidden */ }
renderTopRated();
render();

/* ── Upcoming events + latest questions ───────────────────────── */
import { eventCard, todayISO, whoHtml, ago } from "./app.js";
import { collection, query, where, getDocs } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
(async () => {
  try {
    const t = todayISO();
    const s = await getDocs(query(collection(db, "events"), where("status", "==", "approved")));
    const up = s.docs.map((d) => d.data()).filter((e) => (e.end || e.start) >= t).sort((a, b) => a.start.localeCompare(b.start)).slice(0, 4);
    if (up.length) $("hevents").innerHTML = up.map((e) => eventCard(e, (byId[e.college] || {}).name, e.college)).join("");
  } catch (e) {}
  try {
    const s = await getDocs(query(collection(db, "questions"), where("status", "==", "approved")));
    const qs = s.docs.map((d) => d.data()).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0)).slice(0, 5);
    if (qs.length) $("hqa").innerHTML = qs.map((q) => `<a class="qrow" href="/${esc(q.college)}#qa"><span><b>${esc(q.text)}</b><small>${esc((byId[q.college] || {}).name || "")} · ${ago(q.created)}</small></span></a>`).join("");
  } catch (e) {}
})();

/* ── What students say: reels + latest reviews ────────────────── */
import { reelHtml, wireReels, reviewCard, onUser, myMember } from "./app.js";
(async () => {
  const newest = (a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0);
  try {
    const s = await getDocs(query(collection(db, "reels"), where("status", "==", "approved")));
    const rl = s.docs.map((d) => d.data()).sort(newest).slice(0, 10);
    if (rl.length) { $("hreels").innerHTML = rl.map((r) => reelHtml(r, (byId[r.college] || {}).name, r.college)).join(""); wireReels($("hreels")); }
  } catch (e) {}
  try {
    const s = await getDocs(query(collection(db, "reviews"), where("status", "==", "approved")));
    const rv = s.docs.map((d) => d.data()).sort(newest).slice(0, 6);
    if (rv.length) $("hreviews").innerHTML = rv.map((r) => reviewCard(r, (byId[r.college] || {}).name, r.college)).join("");
  } catch (e) {}
})();
onUser(async (u) => {
  const m = await myMember(u);
  const href = m.verified && m.college ? `/${m.college}#rate` : "/verify";
  document.querySelectorAll("[data-mycollege]").forEach((a) => (a.href = href));
});

/* ── Colleges this student follows ────────────────────────────── */
import { doc as _d, getDoc as _g } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
onUser(async (u) => {
  const sec = document.getElementById("mine-sec");
  if (!u || !sec) { sec && sec.classList.add("hide"); return; }
  try {
    const f = await _g(_d(db, "follows", u.uid));
    const ids = f.exists() ? (f.data().colleges || []).filter((id) => byId[id]) : [];
    if (!ids.length) { sec.classList.add("hide"); return; }
    const t = todayISO();
    const ev = await getDocs(query(collection(db, "events"), where("status", "==", "approved"))).then((s) => s.docs.map((d) => d.data())).catch(() => []);
    document.getElementById("mine").innerHTML = ids.map((id) => {
      const c = byId[id];
      const up = ev.filter((e) => e.college === id && (e.end || e.start) >= t).sort((a, b) => a.start.localeCompare(b.start));
      return `<a class="card" href="/${id}#events"><h3>${esc(c.name)}</h3>
        <div class="meta">${up.length ? `📅 ${up.length} upcoming event${up.length > 1 ? "s" : ""} · next: ${esc(up[0].title)} (${esc(up[0].start)})` : "No upcoming events"}</div></a>`;
    }).join("");
    sec.classList.remove("hide");
  } catch (e) { sec.classList.add("hide"); }
});
