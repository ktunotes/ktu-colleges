// /compare?c=id1,id2,id3 — up to three colleges side by side.
import { db, esc, stars, fmtINR, CATS } from "./app.js";
import { doc, getDoc } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const byId = Object.fromEntries(colleges.map((c) => [c.id, c]));
const keam = await fetch("/data/keam.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
const seats = await fetch("/data/seats.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
let stats = {};
try { const s = await getDoc(doc(db, "meta", "stats")); if (s.exists()) stats = s.data().colleges || {}; } catch (e) {}

const sorted = colleges.slice().sort((a, b) => a.name.localeCompare(b.name));
let picks = (new URLSearchParams(location.search).get("c") || "").split(",").filter((id) => byId[id]).slice(0, 3);

function pickers() {
  $("cmp-pick").innerHTML = [0, 1, 2].map((i) => `<select data-i="${i}" aria-label="College ${i + 1}">
      <option value="">${i < 2 ? "Choose a college…" : "Add a third (optional)…"}</option>
      ${sorted.map((c) => `<option value="${c.id}" ${picks[i] === c.id ? "selected" : ""}>${esc(c.name)}</option>`).join("")}
    </select>`).join("");
  $("cmp-pick").querySelectorAll("select").forEach((s) => (s.onchange = () => {
    const next = [0, 1, 2].map((i) => $("cmp-pick").querySelector(`select[data-i="${i}"]`).value).filter(Boolean);
    picks = [...new Set(next)];
    history.replaceState(null, "", picks.length ? `?c=${picks.join(",")}` : location.pathname);
    render();
  }));
}

const best = (vals, higher = true) => {
  const nums = vals.filter((v) => typeof v === "number" && !isNaN(v));
  if (nums.length < 2) return null;
  return higher ? Math.max(...nums) : Math.min(...nums);
};

function keamRank(id, branchRe) {
  if (!keam) return null;
  const c = byId[id];
  const rows = (keam.rows || []).filter((r) => r.cid === c.id && branchRe.test(r.course) && r.sm);
  return rows.length ? Math.max(...rows.map((r) => r.sm)) : null;
}

function render() {
  const cs = picks.map((id) => byId[id]);
  if (cs.length < 2) {
    $("cmp-table").innerHTML = `<p class="empty">Choose at least two colleges to compare.</p>`;
    $("cmp-share").classList.add("hide");
    return;
  }
  const st = cs.map((c) => stats[c.id] || {});
  const rows = [];
  const row = (label, cells, hint = "") => rows.push(`<tr><th scope="row">${label}${hint ? `<small>${hint}</small>` : ""}</th>${cells.map((x) => `<td>${x}</td>`).join("")}</tr>`);
  const mark = (v, b, txt) => (b !== null && v === b ? `<span class="win">${txt} ✓</span>` : txt);

  row("Type", cs.map((c) => esc(c.type || "—")));
  row("Location", cs.map((c) => esc([c.place, c.district].filter((v, i, a) => v && a.indexOf(v) === i).join(", ") || "—")));
  row("Established", cs.map((c) => (c.year ? String(c.year) : "—")));
  const pct = cs.map((c) => c.result?.pct ?? null), bp = best(pct);
  row("KTU pass %", cs.map((c, i) => (pct[i] === null ? "—" : mark(pct[i], bp, `${pct[i].toFixed(1)}%`) + `<small>#${c.result.rank} · ${c.result.passed}/${c.result.registered}</small>`)), "B.Tech 2021–25");
  const avg = st.map((s) => (s.n ? s.avg : null)), ba = best(avg);
  row("Student rating", st.map((s, i) => (s.n ? mark(avg[i], ba, `${s.avg.toFixed(1)} ★`) + `<small>${s.n} review${s.n > 1 ? "s" : ""}</small>` : `<span class="meta">No reviews yet</span>`)));
  CATS.forEach(([k, label]) => {
    const v = st.map((s) => (s.cat && s.cat[k]) || null), b = best(v);
    if (v.some((x) => x !== null)) row(`&nbsp;&nbsp;${label}`, v.map((x) => (x === null ? "—" : mark(x, b, x.toFixed(1)))));
  });
  if (seats) {
    const sc = cs.map((c) => seats.colleges[c.id] || null);
    const tot = sc.map((x) => (x ? x.total : null)), bt = best(tot);
    row("Seats (B.Tech intake)", tot.map((t, i) => (t === null ? "—" : mark(t, bt, String(t)) + `<small>${sc[i].branches.length} branches</small>`)), "KEAM 2026 prospectus");
    const cseFee = sc.map((x) => { const b = x && x.branches.find((y) => y.b === "CS"); return b && b.fee ? b.fee : null; }), bc = best(cseFee, false);
    row("Govt-seat fee: CSE", cseFee.map((f) => (f === null ? "—" : mark(f, bc, fmtINR(f)))), "per year, CEE 2026-27 (lowest seat type)");
  }
  const fee = st.map((s) => (s.fee ? s.fee.median : null)), bf = best(fee, false);
  row("Fee per year", fee.map((f) => (f === null ? "—" : mark(f, bf, fmtINR(f)))), "median, as students report");
  const pk = st.map((s) => (s.pkg ? s.pkg.median : null)), bk = best(pk);
  row("Typical package", pk.map((p) => (p === null ? "—" : mark(p, bk, `${p} LPA`))), "median, as students report");
  if (keam) {
    [["CSE", /^computer science (and|&) engineering$/i], ["ECE", /^electronics (and|&) communication engineering$/i], ["Mechanical", /^mechanical engineering$/i], ["Civil", /^civil engineering$/i]].forEach(([lbl, re]) => {
      const v = cs.map((c) => keamRank(c.id, re)), b = best(v, false);
      if (v.some((x) => x !== null)) row(`KEAM last rank: ${lbl}`, v.map((x) => (x === null ? "—" : mark(x, b, x.toLocaleString("en-IN")))), `State merit, ${keam.round}`);
    });
    const nb = cs.map((c) => new Set((keam.rows || []).filter((r) => r.cid === c.id).map((r) => r.course)).size || null);
    row("Branches (KEAM)", nb.map((n) => (n ? String(n) : "—")));
  }
  $("cmp-table").innerHTML = `<div class="tablewrap"><table class="cmp">
    <thead><tr><th></th>${cs.map((c) => `<th><a href="/${c.id}">${esc(c.name)}</a></th>`).join("")}</tr></thead>
    <tbody>${rows.join("")}</tbody></table></div>
    <p class="meta">✓ marks the better value in each row. Ratings, fees and packages come from verified students' reviews; KTU pass % from KTU's official report${keam ? "; KEAM last ranks, seats and fees from CEE Kerala" : ""}.</p>`;
  $("cmp-share").classList.remove("hide");
  $("cmp-share").onclick = async () => {
    const url = location.href;
    if (navigator.share) { try { await navigator.share({ title: document.title, url }); return; } catch (e) { if (e.name === "AbortError") return; } }
    await navigator.clipboard.writeText(url).catch(() => {});
    $("cmp-share").textContent = "✓ Link copied";
  };
}

pickers();
render();
