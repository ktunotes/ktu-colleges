// College page: events, public feedback and Q&A for one college.
import {
  db, auth, onUser, signIn, isAdmin, esc, toast, myMember, identHtml, readIdent, whoHtml, ago,
  eventCard, todayISO, EVENT_KINDS, FB_TOPICS, parseReel, reelHtml, wireReels,
} from "./app.js";
import {
  doc, getDocs, addDoc, setDoc, updateDoc, deleteDoc, collection, query, where, serverTimestamp,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const ID = document.body.dataset.college;
const $ = (id) => document.getElementById(id);
let user = null, member = {}, admin = false;
const verifiedHere = () => member.verified === true && member.college === ID;
const verifyLink = `<a class="btn btn-sm" href="/verify?college=${encodeURIComponent(ID)}">Verify I study here</a>`;
const signBtn = (id) => `<button class="btn btn-sm" id="${id}">Sign in with Google</button>`;
const hideBtn = (kind, id) => (admin ? `<button class="btn btn-bad btn-sm" data-hide="${kind}" data-id="${esc(id)}">Hide</button>` : "");

/* ── Tabs ─────────────────────────────────────────────────────── */
document.querySelectorAll(".ctabs button").forEach((b) => (b.onclick = () => {
  document.querySelectorAll(".ctabs button").forEach((x) => x.classList.toggle("on", x === b));
  document.querySelectorAll(".ctab").forEach((p) => p.classList.toggle("hide", p.id !== b.dataset.tab));
  history.replaceState(null, "", "#" + b.dataset.tab);
}));
const startTab = document.querySelector(`.ctabs button[data-tab="${location.hash.slice(1)}"]`);
if (startTab) startTab.click();

/* ── Events ───────────────────────────────────────────────────── */
async function loadEvents() {
  const box = $("evlist");
  try {
    const s = await getDocs(query(collection(db, "events"), where("college", "==", ID), where("status", "==", "approved")));
    const t = todayISO();
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() }));
    const up = rows.filter((e) => (e.end || e.start) >= t).sort((a, b) => a.start.localeCompare(b.start));
    const past = rows.filter((e) => (e.end || e.start) < t).sort((a, b) => b.start.localeCompare(a.start)).slice(0, 10);
    $("nev").textContent = up.length || "";
    box.innerHTML = (up.length ? up.map((e) => eventCard(e) + hideBtn("events", e.id)).join("") : `<p class="empty">No upcoming events listed.</p>`)
      + (past.length ? `<details class="past"><summary>Past events (${past.length})</summary>${past.map((e) => eventCard(e) + hideBtn("events", e.id)).join("")}</details>` : "");
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load events.</p>`; }
}

function eventGate() {
  const g = $("evgate"), f = $("evform");
  f.classList.add("hide");
  if (!user) { g.innerHTML = `<p class="meta">Verified students of this college can post its events.</p>${signBtn("evsign")}`; $("evsign").onclick = () => signIn().catch(() => {}); return; }
  if (!verifiedHere()) { g.innerHTML = `<p class="meta">Only verified students of this college can post its events.</p>${member.verified ? "" : verifyLink}`; return; }
  g.innerHTML = `<button class="btn btn-sm" id="evopen">+ Post an event</button>`;
  $("evopen").onclick = () => { g.innerHTML = ""; f.classList.remove("hide"); };
}

function buildEventForm() {
  $("evkind").innerHTML = EVENT_KINDS.map((k) => `<option>${k}</option>`).join("");
  $("evstart").min = $("evend").min = todayISO();
  $("evform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = $("evtitle").value.trim(), desc = $("evdesc").value.trim(), link = $("evlink").value.trim();
    const start = $("evstart").value, end = $("evend").value || start;
    if (title.length < 5) return toast("Add a clear event name.");
    if (!start) return toast("Choose the start date.");
    if (end < start) return toast("End date can't be before the start date.");
    if (desc.length < 20) return toast("Describe the event in a sentence or two.");
    if (link && !/^https:\/\/\S+\.\S+/.test(link)) return toast("The link must start with https://");
    const btn = e.submitter || $("evform").querySelector("button[type=submit]");
    btn.disabled = true;
    try {
      await addDoc(collection(db, "events"), {
        uid: user.uid, college: ID, status: "pending", title: title.slice(0, 120), kind: $("evkind").value,
        start, end, mode: $("evmode").value, venue: $("evvenue").value.trim().slice(0, 120),
        link: link.slice(0, 300), desc: desc.slice(0, 2000), created: serverTimestamp(), updated: serverTimestamp(),
      });
      $("evform").reset(); $("evform").classList.add("hide");
      $("evgate").innerHTML = `<p class="note">Thanks! Your event will appear here once it's approved.</p>`;
    } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can post events." : "Couldn't post. Please try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Feedback ─────────────────────────────────────────────────── */
let fbTopic = "";
async function loadFeedback() {
  const box = $("fblist");
  try {
    const s = await getDocs(query(collection(db, "feedback"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0));
    $("nfb").textContent = rows.length || "";
    const topics = [...new Set(rows.map((r) => r.topic))];
    $("fbfilter").innerHTML = topics.length > 1 ? [`<button class="chip ${fbTopic ? "" : "on"}" data-t="">All</button>`, ...topics.map((t) => `<button class="chip ${fbTopic === t ? "on" : ""}" data-t="${esc(t)}">${esc(t)}</button>`)].join("") : "";
    $("fbfilter").querySelectorAll("button").forEach((b) => (b.onclick = () => { fbTopic = b.dataset.t; loadFeedback(); }));
    const shown = rows.filter((r) => !fbTopic || r.topic === fbTopic);
    box.innerHTML = shown.length ? shown.map((r) => `<div class="review">
      <div class="who"><span class="tag">${esc(r.topic)}</span> ${whoHtml(r)} · ${ago(r.created)} ${hideBtn("feedback", r.id)}</div>
      <p>${esc(r.text)}</p></div>`).join("") : `<p class="empty">No feedback yet.</p>`;
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load feedback.</p>`; }
}

function feedbackGate() {
  const g = $("fbgate"), f = $("fbform");
  f.classList.add("hide");
  if (!user) { g.innerHTML = `<p class="meta">Verified students can share feedback about this college — anonymously or with their name.</p>${signBtn("fbsign")}`; $("fbsign").onclick = () => signIn().catch(() => {}); return; }
  if (!verifiedHere()) { g.innerHTML = `<p class="meta">Only verified students of this college can give feedback here.</p>${member.verified ? "" : verifyLink}`; return; }
  g.innerHTML = `<button class="btn btn-sm" id="fbopen">+ Give feedback</button>`;
  $("fbopen").onclick = () => { g.innerHTML = ""; $("fbident").innerHTML = identHtml("fb", user); f.classList.remove("hide"); };
}

function buildFeedbackForm() {
  $("fbtopic").innerHTML = FB_TOPICS.map((t) => `<option>${t}</option>`).join("");
  $("fbform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("fbtext").value.trim();
    if (text.length < 30) return toast("Please write at least a couple of sentences (30+ characters).");
    const btn = $("fbform").querySelector("button[type=submit]");
    btn.disabled = true;
    try {
      await addDoc(collection(db, "feedback"), {
        uid: user.uid, college: ID, status: "pending", ...readIdent($("fbform"), "fb", user),
        topic: $("fbtopic").value, text: text.slice(0, 1500), created: serverTimestamp(), updated: serverTimestamp(),
      });
      $("fbform").reset(); $("fbform").classList.add("hide");
      $("fbgate").innerHTML = `<p class="note">Thanks! Your feedback will appear once it's approved.</p>`;
    } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can give feedback." : "Couldn't send. Please try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Q&A ──────────────────────────────────────────────────────── */
async function loadQA() {
  const box = $("qalist");
  try {
    const s = await getDocs(query(collection(db, "questions"), where("college", "==", ID), where("status", "==", "approved")));
    const qs = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0));
    $("nqa").textContent = qs.length || "";
    if (!qs.length) { box.innerHTML = `<p class="empty">No questions yet. Ask something — verified students of this college will answer.</p>`; return; }
    const answers = await Promise.all(qs.map((q) =>
      getDocs(query(collection(db, "questions", q.id, "answers"), where("status", "==", "live"))).then((a) => a.docs.map((d) => ({ id: d.id, ...d.data() }))).catch(() => [])));
    box.innerHTML = qs.map((q, i) => {
      const as = answers[i].sort((a, b) => (a.created?.seconds || 0) - (b.created?.seconds || 0));
      const mine = user && as.some((a) => a.uid === user.uid);
      return `<div class="qa" data-q="${esc(q.id)}">
        <div class="q"><span class="qmark">Q</span><div><p>${esc(q.text)}</p><div class="meta">${whoHtml(q, false)} · ${ago(q.created)} ${hideBtn("questions", q.id)}</div></div></div>
        ${as.map((a) => `<div class="a"><span class="amark">A</span><div><p>${esc(a.text)}</p><div class="meta">${whoHtml(a)} · ${ago(a.created)}
          ${user && a.uid === user.uid ? `<button class="linkbtn" data-delans="${esc(q.id)}">Delete</button>` : ""}
          ${admin ? `<button class="btn btn-bad btn-sm" data-hideans="${esc(q.id)}" data-id="${esc(a.id)}">Hide</button>` : ""}</div></div></div>`).join("")}
        ${verifiedHere() && !mine ? `<form class="aform form"><textarea maxlength="1500" placeholder="Answer as a verified student of this college…"></textarea>${identHtml("a-" + q.id, user)}<button class="btn btn-sm" type="submit">Post answer</button></form>`
          : !as.length ? `<p class="meta" style="margin:6px 0 0 34px">Waiting for an answer from a verified student.</p>` : ""}
      </div>`;
    }).join("");
    box.querySelectorAll(".aform").forEach((f) => f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const qid = f.closest(".qa").dataset.q, text = f.querySelector("textarea").value.trim();
      if (text.length < 5) return toast("Write a bit more.");
      f.querySelector("button").disabled = true;
      try {
        await setDoc(doc(db, "questions", qid, "answers", user.uid), {
          uid: user.uid, college: ID, status: "live", ...readIdent(f, "a-" + qid, user), text: text.slice(0, 1500), created: serverTimestamp(),
        });
        toast("Answer posted."); loadQA();
      } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can answer." : "Couldn't post. Try again."); f.querySelector("button").disabled = false; }
    }));
    box.querySelectorAll("[data-delans]").forEach((b) => (b.onclick = async () => {
      if (!confirm("Delete your answer?")) return;
      await deleteDoc(doc(db, "questions", b.dataset.delans, "answers", user.uid)); loadQA();
    }));
    box.querySelectorAll("[data-hideans]").forEach((b) => (b.onclick = async () => {
      await updateDoc(doc(db, "questions", b.dataset.hideans, "answers", b.dataset.id), { status: "hidden" }); toast("Hidden."); loadQA();
    }));
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load questions.</p>`; }
}

function qaGate() {
  const g = $("qagate"), f = $("qaform");
  if (!user) { f.classList.add("hide"); g.innerHTML = `<p class="meta">Sign in to ask a question about this college.</p>${signBtn("qasign")}`; $("qasign").onclick = () => signIn().catch(() => {}); return; }
  g.innerHTML = "";
  $("qaident").innerHTML = identHtml("q", user);
  f.classList.remove("hide");
}

function buildQAForm() {
  $("qaform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("qatext").value.trim();
    if (text.length < 10) return toast("Write your question in a full sentence.");
    const btn = $("qaform").querySelector("button[type=submit]");
    btn.disabled = true;
    try {
      await addDoc(collection(db, "questions"), {
        uid: user.uid, college: ID, status: "pending", ...readIdent($("qaform"), "q", user), text: text.slice(0, 500), created: serverTimestamp(),
      });
      $("qatext").value = "";
      toast("Question sent. It appears here once approved.");
    } catch (err) { toast("Couldn't send. Please try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Reel reviews ─────────────────────────────────────────────── */
async function loadReels() {
  const box = $("reellist");
  try {
    const s = await getDocs(query(collection(db, "reels"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0));
    let mine = [];
    if (user) {
      const m = await getDocs(query(collection(db, "reels"), where("uid", "==", user.uid))).catch(() => null);
      mine = m ? m.docs.map((d) => ({ id: d.id, ...d.data() })).filter((r) => r.college === ID && r.status !== "approved") : [];
    }
    const all = [...mine, ...rows];
    box.innerHTML = all.length ? all.map((r) => reelHtml(r, "", "", hideBtn("reels", r.id))).join("")
      : `<div class="reel reel-empty"><span>🎬</span><b>No reel reviews yet</b><small>Made a reel about your college? Share it here.</small></div>`;
    wireReels(box); wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load reels.</p>`; }
}

function reelGate() {
  const g = $("reelgate"), f = $("reelform");
  f.classList.add("hide");
  if (!user) { g.innerHTML = `<button class="btn btn-sm btn-ghost" id="reelsign">🎬 Share a reel review</button>`; $("reelsign").onclick = () => signIn().catch(() => {}); return; }
  if (!verifiedHere()) { g.innerHTML = member.verified ? "" : `<a class="btn btn-sm btn-ghost" href="/verify?college=${encodeURIComponent(ID)}">🎬 Verify to share a reel review</a>`; return; }
  g.innerHTML = `<button class="btn btn-sm btn-ghost" id="reelopen">🎬 Share a reel review</button>`;
  $("reelopen").onclick = () => { g.innerHTML = ""; $("reelident").innerHTML = identHtml("rl", user); f.classList.remove("hide"); };
}

function buildReelForm() {
  $("reelurl").addEventListener("input", () => {
    const ok = parseReel($("reelurl").value);
    $("reelhint").textContent = $("reelurl").value && !ok ? "Paste a public Instagram Reel or YouTube Shorts link." : ok ? `✓ ${ok.platform === "youtube" ? "YouTube" : "Instagram"} link` : "";
  });
  $("reelform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = parseReel($("reelurl").value);
    if (!r) return toast("Paste a public Instagram Reel or YouTube Shorts link.");
    if (!$("reelown").checked) return toast("Please confirm the reel is yours and about this college.");
    const btn = $("reelform").querySelector("button[type=submit]");
    btn.disabled = true;
    try {
      await addDoc(collection(db, "reels"), {
        uid: user.uid, college: ID, status: "pending", ...readIdent($("reelform"), "rl", user),
        platform: r.platform, vid: r.vid, caption: $("reelcap").value.trim().slice(0, 120), created: serverTimestamp(),
      });
      $("reelform").reset(); $("reelform").classList.add("hide");
      $("reelgate").innerHTML = `<p class="note">Thanks! Your reel will appear once it's approved.</p>`;
      loadReels();
    } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can share reels." : "Couldn't share. Please try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Admin hide buttons ───────────────────────────────────────── */
function wireHide(root) {
  root.querySelectorAll("[data-hide]").forEach((b) => (b.onclick = async () => {
    await updateDoc(doc(db, b.dataset.hide, b.dataset.id), { status: "rejected" });
    toast("Hidden."); refresh();
  }));
}

function refresh() {
  loadEvents(); loadFeedback(); loadQA(); loadReels();
}

buildEventForm();
buildFeedbackForm();
buildQAForm();
buildReelForm();
onUser(async (u) => {
  user = u; admin = isAdmin(u);
  member = await myMember(u);
  eventGate(); feedbackGate(); qaGate(); reelGate();
  refresh();
});
