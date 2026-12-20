// /qa: latest questions about KTU colleges.
import { db, esc, whoHtml, ago } from "./app.js";
import { collection, query, where, getDocs } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const byId = Object.fromEntries(colleges.map((c) => [c.id, c]));
$("qcol").innerHTML = `<option value="">Ask about a college…</option>` + colleges.slice().sort((a, b) => a.name.localeCompare(b.name)).map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
$("qcol").onchange = () => { if ($("qcol").value) location.href = `/${$("qcol").value}#qa`; };

try {
  const s = await getDocs(query(collection(db, "questions"), where("status", "==", "approved")));
  const qs = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0)).slice(0, 40);
  const counts = await Promise.all(qs.map((q) => getDocs(query(collection(db, "questions", q.id, "answers"), where("status", "==", "live"))).then((a) => a.size).catch(() => 0)));
  $("qlist").innerHTML = qs.length ? qs.map((q, i) => `<a class="qrow" href="/${esc(q.college)}#qa">
      <span class="qcount ${counts[i] ? "has" : ""}"><b>${counts[i]}</b>answer${counts[i] === 1 ? "" : "s"}</span>
      <span><b>${esc(q.text)}</b><small>${esc((byId[q.college] || {}).name || q.college)} · ${whoHtml(q, false)} · ${ago(q.created)}</small></span></a>`).join("")
    : `<p class="empty">No questions yet. Pick a college above and ask the first one.</p>`;
} catch (e) { $("qlist").innerHTML = `<p class="empty">Couldn't load questions. Please refresh.</p>`; }
