// College list: search, filters, sort, live ratings from meta/stats.
import { db, esc, stars } from "./app.js";
import { doc, getDoc } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const list = await fetch("/data/colleges.json").then((r) => r.json());
let stats = {};
try {
  const s = await getDoc(doc(db, "meta", "stats"));
  if (s.exists()) stats = s.data().colleges || {};
} catch (e) { /* ratings just stay hidden */ }

const $ = (id) => document.getElementById(id);
const q = $("q"), dist = $("dist"), type = $("type"), sort = $("sort"), grid = $("grid"), count = $("count");

const params = new URLSearchParams(location.search);
if (params.get("q")) q.value = params.get("q");
if (params.get("d")) dist.value = params.get("d");

function card(c) {
  const st = stats[c.id];
  const gov = c.type.startsWith("Government");
  return `<a class="card" href="/${c.id}">
    <h3>${esc(c.name)}</h3>
    <div class="meta">${esc(c.place)}${c.place !== c.district ? ", " + esc(c.district) : ""}${c.year ? " · Since " + c.year : ""}</div>
    <div class="tags"><span class="tag ${gov ? "gov" : ""}">${esc(gov ? "Government" : "Self-financing")}</span>${c.code ? `<span class="tag code">${esc(c.code)}</span>` : ""}</div>
    <div class="rate">${st && st.n ? `${stars(st.avg)} <b>${st.avg.toFixed(1)}</b> · ${st.n} review${st.n > 1 ? "s" : ""}` : "No reviews yet — be the first"}</div>
  </a>`;
}

function render() {
  const words = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  let rows = list.filter((c) => {
    if (dist.value && c.district !== dist.value) return false;
    if (type.value === "gov" && !c.type.startsWith("Government")) return false;
    if (type.value === "sf" && c.type.startsWith("Government")) return false;
    const hay = `${c.name} ${c.code} ${c.place} ${c.district} ${c.management}`.toLowerCase();
    return words.every((w) => hay.includes(w));
  });
  const avg = (c) => (stats[c.id] && stats[c.id].n ? stats[c.id].avg : -1);
  const n = (c) => (stats[c.id] ? stats[c.id].n || 0 : 0);
  if (sort.value === "rating") rows.sort((a, b) => avg(b) - avg(a) || n(b) - n(a));
  else if (sort.value === "reviews") rows.sort((a, b) => n(b) - n(a) || a.name.localeCompare(b.name));
  else if (sort.value === "oldest") rows.sort((a, b) => (a.year || 9999) - (b.year || 9999));
  else rows.sort((a, b) => a.name.localeCompare(b.name));
  count.textContent = `${rows.length} college${rows.length === 1 ? "" : "s"}`;
  grid.innerHTML = rows.length ? rows.map(card).join("") : `<p class="empty">No colleges match. Try a different name or district.</p>`;
}

[q, dist, type, sort].forEach((el) => el.addEventListener("input", render));
render();
