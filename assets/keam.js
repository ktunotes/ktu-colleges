// /keam — KEAM rank predictor from CEE Kerala last-rank tables (data/keam.json).
import { esc } from "./app.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const byId = Object.fromEntries(colleges.map((c) => [c.id, c]));
const keam = await fetch("/data/keam.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
const seats = await fetch("/data/seats.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
const feeOf = (r) => {
  const c = seats && seats.colleges[r.cid];
  const b = c && c.branches.find((x) => x.name === r.course);
  return b && b.fee ? b : null;
};
const inr = (n) => "₹" + n.toLocaleString("en-IN");

const CATS = [["sm", "General (State merit)"], ["ez", "Ezhava (EZ)"], ["mu", "Muslim (MU)"], ["bh", "OBC Hindu (BH)"], ["la", "Latin Catholic (LA)"],
  ["dv", "Dheevara (DV)"], ["vk", "Viswakarma (VK)"], ["bx", "OBC Christian (BX)"], ["kn", "Kusavan (KN)"], ["ku", "Kudumbi (KU)"],
  ["sc", "SC"], ["st", "ST"], ["ew", "EWS"]];

if (!keam) {
  $("kp-out").innerHTML = `<p class="empty">The KEAM last-rank data is being added. Check back soon.</p>`;
  $("kp-form").classList.add("hide");
} else {
  $("kp-src").textContent = `Based on ${keam.round} last ranks published by CEE Kerala${keam.date ? " (" + keam.date + ")" : ""}.`;
  $("kp-cat").innerHTML = CATS.map(([k, l]) => `<option value="${k}">${l}</option>`).join("");
  const courses = [...new Set(keam.rows.map((r) => r.course))].sort();
  $("kp-branch").innerHTML = `<option value="">All branches</option>` + courses.map((c) => `<option>${esc(c)}</option>`).join("");
  const dists = [...new Set(colleges.map((c) => c.district))];
  $("kp-dist").innerHTML = `<option value="">All districts</option>` + dists.map((d) => `<option>${esc(d)}</option>`).join("");
  const q = new URLSearchParams(location.search);
  if (q.get("rank")) $("kp-rank").value = q.get("rank");
  if (q.get("cat")) $("kp-cat").value = q.get("cat");
  if (q.get("branch")) $("kp-branch").value = q.get("branch");
  $("kp-college").innerHTML = `<option value="">All colleges</option>` + colleges.filter((c) => keam.rows.some((r) => r.cid === c.id))
    .sort((a, b) => a.name.localeCompare(b.name)).map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
  if (q.get("c")) { const c = colleges.find((x) => x.id === q.get("c")); if (c) $("kp-college").value = c.id; }
  $("kp-form").addEventListener("submit", (e) => { e.preventDefault(); run(); });
  ["kp-cat", "kp-branch", "kp-dist", "kp-type", "kp-college"].forEach((id) => ($(id).onchange = () => { if ($("kp-rank").value) run(); }));
  if ($("kp-rank").value) run();
}

function run() {
  const rank = Number($("kp-rank").value);
  if (!rank || rank < 1) { $("kp-out").innerHTML = `<p class="empty">Enter your KEAM rank.</p>`; return; }
  const cat = $("kp-cat").value, branch = $("kp-branch").value, dist = $("kp-dist").value, type = $("kp-type").value, code = $("kp-college").value;
  history.replaceState(null, "", `?rank=${rank}&cat=${cat}${branch ? "&branch=" + encodeURIComponent(branch) : ""}`);
  const out = [];
  for (const r of keam.rows) {
    if (branch && r.course !== branch) continue;
    if (code && r.cid !== code) continue;
    const c = byId[r.cid];
    if (dist && (!c || c.district !== dist)) continue;
    if (type === "gov" && r.type !== "G") continue;
    if (type === "sf" && r.type === "G") continue;
    // A reserved-category student competes for state-merit seats too: the better of the two counts.
    const lasts = [r.sm, cat !== "sm" ? r[cat] : null].filter((x) => x > 0);
    if (!lasts.length) continue;
    const last = Math.max(...lasts);
    const ratio = rank / last;
    if (ratio > 1.2) continue;
    out.push({ r, c, last, chance: ratio <= 0.85 ? 3 : ratio <= 1 ? 2 : 1 });
  }
  out.sort((a, b) => b.chance - a.chance || a.last - b.last);
  const label = { 3: ["Likely", "ok"], 2: ["Possible", "mid"], 1: ["Reach", "low"] };
  const counts = [3, 2, 1].map((k) => out.filter((o) => o.chance === k).length);
  $("kp-out").innerHTML = out.length ? `
    <p class="kp-sum"><b>${out.length}</b> options for rank <b>${rank.toLocaleString("en-IN")}</b> — <span class="kp-ok">${counts[0]} likely</span>, <span class="kp-mid">${counts[1]} possible</span>, <span class="kp-low">${counts[2]} reach</span></p>
    <div class="tablewrap"><table class="kp">
      <thead><tr><th>College</th><th>Branch</th><th>Last rank</th><th>Fee / year</th><th>Chance</th></tr></thead>
      <tbody>${out.slice(0, 400).map((o) => `<tr>
        <td>${o.c ? `<a href="/${o.c.id}">${esc(o.c.name)}</a><small>${esc(o.c.district)} · ${o.r.type === "G" ? "Government" : o.r.type === "N" ? "Govt-controlled" : "Self-financing"}</small>` : esc(o.r.college)}</td>
        <td>${esc(o.r.course)}${feeOf(o.r) ? `<small>${feeOf(o.r).seats} seats</small>` : ""}</td><td>${o.last.toLocaleString("en-IN")}</td>
        <td>${feeOf(o.r) ? inr(feeOf(o.r).fee) + (feeOf(o.r).fee2 ? `<small>to ${inr(feeOf(o.r).fee2)}</small>` : "") : "—"}</td>
        <td><span class="kp-tag kp-${label[o.chance][1]}">${label[o.chance][0]}</span></td></tr>`).join("")}</tbody></table></div>
    ${out.length > 400 ? `<p class="meta">Showing the first 400. Narrow it down by branch or district.</p>` : ""}
    <p class="meta">Fee = yearly fee for seats CEE allots (2026-27). Where two fees are shown, the lower is for merit lower-fee / lower-income seats.</p>`
    : `<p class="empty">No colleges in the ${esc(keam.round)} last ranks reach rank ${rank.toLocaleString("en-IN")} with these filters. Seats often open up in later rounds and spot admissions — try "All branches" or check self-financing colleges.</p>`;
}
