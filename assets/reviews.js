// /reviews: reel reviews and written reviews from verified students, all colleges.
import { db, esc, reelHtml, wireReels, reviewCard, onUser, myMember } from "./app.js";
import { collection, query, where, getDocs } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const byId = Object.fromEntries(colleges.map((c) => [c.id, c]));
const newest = (a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0);
let reels = [], reviews = [];

function render() {
  const d = $("rvdist").value;
  const inD = (x) => !d || (byId[x.college] || {}).district === d;
  const rl = reels.filter(inD), rv = reviews.filter(inD);
  $("rvreels").innerHTML = rl.length ? rl.map((r) => reelHtml(r, (byId[r.college] || {}).name, r.college)).join("")
    : `<div class="reel reel-empty"><span>🎬</span><b>No reel reviews yet</b><small>Verified students can share an Instagram Reel or YouTube Short about their college.</small></div>`;
  wireReels($("rvreels"));
  $("rvlist").innerHTML = rv.length ? rv.map((r) => reviewCard(r, (byId[r.college] || {}).name, r.college)).join("")
    : `<div class="panel empty">No written reviews${d ? " in " + esc(d) : ""} yet. Be the first to review your college.</div>`;
  $("rvcount").textContent = `${rl.length} reel${rl.length === 1 ? "" : "s"} · ${rv.length} written review${rv.length === 1 ? "" : "s"}`;
}
$("rvdist").onchange = render;
try {
  const [a, b] = await Promise.all([
    getDocs(query(collection(db, "reels"), where("status", "==", "approved"))),
    getDocs(query(collection(db, "reviews"), where("status", "==", "approved"))),
  ]);
  reels = a.docs.map((x) => x.data()).sort(newest);
  reviews = b.docs.map((x) => x.data()).sort(newest);
} catch (e) { $("rvlist").innerHTML = `<p class="empty">Couldn't load reviews. Please refresh.</p>`; }
render();

onUser(async (u) => {
  const m = await myMember(u);
  const href = m.verified && m.college ? `/${m.college}#rate` : "/verify";
  document.querySelectorAll("[data-mycollege]").forEach((a) => (a.href = href));
});
