// /events: upcoming events at all KTU colleges.
import { db, esc, eventCard, todayISO, EVENT_KINDS, onUser, myMember } from "./app.js";
import { collection, query, where, getDocs } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const byId = Object.fromEntries(colleges.map((c) => [c.id, c]));
$("ekind").innerHTML = `<option value="">All types</option>` + EVENT_KINDS.map((k) => `<option>${k}</option>`).join("");

let rows = [];
function render() {
  const k = $("ekind").value, d = $("edist").value, past = $("epast").checked, t = todayISO();
  const list = rows.filter((e) => (!k || e.kind === k) && (!d || (byId[e.college] || {}).district === d) && (past ? (e.end || e.start) < t : (e.end || e.start) >= t))
    .sort((a, b) => past ? b.start.localeCompare(a.start) : a.start.localeCompare(b.start));
  $("ecount").textContent = `${list.length} ${past ? "past" : "upcoming"} event${list.length === 1 ? "" : "s"}`;
  $("elist").innerHTML = list.length ? list.map((e) => eventCard(e, (byId[e.college] || {}).name, e.college)).join("")
    : `<p class="empty">No ${past ? "past" : "upcoming"} events${k || d ? " for this filter" : ""} yet. Know of one? Verified students can post their college's events.</p>`;
}
["ekind", "edist", "epast"].forEach((id) => ($(id).onchange = render));
try {
  const s = await getDocs(query(collection(db, "events"), where("status", "==", "approved")));
  rows = s.docs.map((d) => ({ id: d.id, ...d.data() }));
} catch (e) { $("elist").innerHTML = `<p class="empty">Couldn't load events. Please refresh.</p>`; }
render();

onUser(async (u) => {
  const m = await myMember(u);
  $("epost").href = m.verified && m.college ? `/${m.college}#events` : "/verify";
});
