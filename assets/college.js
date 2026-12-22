// One college: ratings summary, approved reviews, and the student's own review form.
import { db, auth, onUser, signIn, esc, stars, toast, fmtINR, CATS, COURSES } from "./app.js";
import {
  doc, getDoc, setDoc, deleteDoc, collection, query, where, getDocs, serverTimestamp,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const ID = document.body.dataset.college;
const $ = (id) => document.getElementById(id);

/* ── Summary + reviews ─────────────────────────────────────────── */

async function loadSummary() {
  let st = null;
  try {
    const s = await getDoc(doc(db, "meta", "stats"));
    st = s.exists() ? (s.data().colleges || {})[ID] : null;
  } catch (e) {}
  const box = $("summary");
  if (!st || !st.n) {
    box.innerHTML = `<p class="empty">No ratings yet. Studied here? Your review helps juniors choose.</p>`;
    return;
  }
  const rows = CATS.map(([k, label]) => {
    const v = st.cat && st.cat[k];
    if (!v) return "";
    return `<div class="barrow"><span>${label}</span><span class="track"><i style="width:${(v / 5) * 100}%"></i></span><b>${v.toFixed(1)}</b></div>`;
  }).join("");
  box.innerHTML = `
    <div class="big"><span class="num">${st.avg.toFixed(1)}</span><div>${stars(st.avg, "lg")}<div class="meta">${st.n} student review${st.n > 1 ? "s" : ""}</div></div></div>
    <div class="bars">${rows}</div>
    ${st.fee || st.pkg ? `<div class="money">
      ${st.fee ? `<div><span class="meta">Fee (students report)</span><b>${fmtINR(st.fee.median)}<small>/year</small></b><span class="meta">${st.fee.n} report${st.fee.n > 1 ? "s" : ""}</span></div>` : ""}
      ${st.pkg ? `<div><span class="meta">Typical package</span><b>${st.pkg.median} LPA</b><span class="meta">${st.pkg.n} report${st.pkg.n > 1 ? "s" : ""}</span></div>` : ""}
    </div>` : ""}`;
}

function reviewHtml(r, mine = false) {
  const named = r.anon === false && r.name;
  const who = [named ? `<b class="who-name">${esc(r.name)}</b>` : `<span class="who-anon">Anonymous</span>`,
    `<span class="badge">✓ Verified student</span>`,
    r.course ? esc(r.course) : "", r.batch ? `${esc(r.batch)} batch` : ""].filter(Boolean).join(" · ");
  const extra = [r.fee ? `Fee: ${fmtINR(r.fee)}/year` : "", r.pkg ? `Typical package: ${esc(r.pkg)} LPA` : "", r.placement ? `Placements: ${esc(r.placement)}` : ""].filter(Boolean);
  return `<div class="review">
    <div class="who">${stars(r.overall)} ${who} ${mine && r.status !== "approved" ? `<span class="badge pend">${r.status === "rejected" ? "Not published" : "Waiting for approval"}</span>` : ""}</div>
    <div class="minis">${CATS.filter(([k]) => r.ratings && r.ratings[k]).map(([k, l]) => `<span>${l} <b>${r.ratings[k]}</b></span>`).join("")}</div>
    ${r.text ? `<p>${esc(r.text)}</p>` : ""}
    ${extra.length ? `<div class="minis" style="margin-top:6px">${extra.map((e) => `<span>${e}</span>`).join("")}</div>` : ""}
    ${r.status === "approved" && r.text ? `<button class="linkbtn share-rv" type="button" data-i="${SHARE.push(r) - 1}">↗ Share as image</button>` : ""}
  </div>`;
}

/* ── Share a review as an Instagram/WhatsApp image ─────────────── */
const SHARE = [];
const COLLEGE_NAME = document.querySelector("h1")?.textContent.trim() || "";
function wrap(ctx, text, maxW) {
  const words = text.split(/\s+/), lines = [];
  let line = "";
  for (const w of words) {
    const t = line ? line + " " + w : w;
    if (ctx.measureText(t).width > maxW && line) { lines.push(line); line = w; } else line = t;
  }
  if (line) lines.push(line);
  return lines;
}
async function shareReview(r) {
  const S = 1080, c = document.createElement("canvas");
  c.width = S; c.height = S;
  const x = c.getContext("2d");
  const g = x.createLinearGradient(0, 0, S, S); g.addColorStop(0, "#0b1b3f"); g.addColorStop(1, "#1a56db");
  x.fillStyle = g; x.fillRect(0, 0, S, S);
  try { await document.fonts.load('800 40px "Plus Jakarta Sans"'); } catch (e) {}
  const F = (w, px) => `${w} ${px}px "Plus Jakarta Sans", system-ui, sans-serif`;
  x.fillStyle = "#f59e0b"; x.beginPath(); x.roundRect(70, 70, 84, 84, 20); x.fill();
  x.fillStyle = "#0b1b3f"; x.font = F(800, 52); x.textAlign = "center"; x.fillText("K", 112, 131);
  x.textAlign = "left"; x.fillStyle = "#fff"; x.font = F(800, 40); x.fillText("KTU Campus", 176, 108);
  x.fillStyle = "#cfdcff"; x.font = F(500, 26); x.fillText("Student review", 178, 146);
  x.fillStyle = "#f59e0b"; x.font = F(800, 64);
  const full = Math.round(r.overall || 0);
  x.fillText("★".repeat(full) + "☆".repeat(5 - full), 70, 270);
  x.fillStyle = "#fff"; x.font = F(800, 64); x.fillText((r.overall || 0).toFixed(1), 470, 268);
  x.font = F(800, 44); x.fillStyle = "#fff";
  const nameLines = wrap(x, COLLEGE_NAME, S - 140).slice(0, 2);
  nameLines.forEach((l, i) => x.fillText(l, 70, 360 + i * 54));
  let y = 360 + nameLines.length * 54 + 40;
  x.font = F(500, 36); x.fillStyle = "#e6edff";
  const q = (r.text || "").replace(/\s+/g, " ").trim();
  let lines = wrap(x, "“" + q + "”", S - 140);
  const maxLines = Math.floor((S - 220 - y) / 50);
  if (lines.length > maxLines) { lines = lines.slice(0, maxLines); lines[maxLines - 1] = lines[maxLines - 1].replace(/\s*\S*$/, "") + " …”"; }
  lines.forEach((l, i) => x.fillText(l, 70, y + i * 50));
  x.fillStyle = "rgba(34,197,94,.25)"; x.beginPath(); x.roundRect(70, S - 170, 520, 60, 30); x.fill();
  x.fillStyle = "#dcfce7"; x.font = F(700, 28);
  x.fillText("✓ " + (r.anon === false && r.name ? r.name + " · " : "") + "Verified student", 96, S - 130);
  x.fillStyle = "#f59e0b"; x.font = F(800, 30); x.textAlign = "right"; x.fillText("campus.ktunotes.in", S - 70, S - 130);
  const blob = await new Promise((res) => c.toBlob(res, "image/png"));
  const file = new File([blob], "ktu-campus-review.png", { type: "image/png" });
  const url = location.origin + location.pathname;
  if (navigator.canShare && navigator.canShare({ files: [file] })) {
    try { await navigator.share({ files: [file], text: `${COLLEGE_NAME} — student reviews on KTU Campus ${url}` }); return; } catch (e) { if (e.name === "AbortError") return; }
  }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  toast("Image saved. Share it on Instagram or WhatsApp with the link " + url);
}
document.addEventListener("click", (e) => {
  const b = e.target.closest(".share-rv");
  if (b) shareReview(SHARE[Number(b.dataset.i)]);
});

async function loadReviews() {
  const box = $("reviews");
  try {
    const snap = await getDocs(query(collection(db, "reviews"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = snap.docs.map((d) => d.data()).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0));
    box.innerHTML = rows.length ? rows.map((r) => reviewHtml(r)).join("") : `<p class="empty">No reviews yet.</p>`;
  } catch (e) {
    box.innerHTML = `<p class="empty">Couldn't load reviews. Please refresh.</p>`;
  }
}

/* ── The student's own review ──────────────────────────────────── */

const form = $("rform");
const ratings = {};

function buildPickers() {
  $("pickers").innerHTML = CATS.map(([k, label]) => `
    <div class="rpick" data-k="${k}">
      <span>${label}${k === "hostel" ? " <small class='meta'>(optional)</small>" : ""}</span>
      <span class="pick">${[1, 2, 3, 4, 5].map((i) => `<button type="button" data-v="${i}" aria-label="${label}: ${i} star${i > 1 ? "s" : ""}">★</button>`).join("")}
      ${k === "hostel" ? `<button type="button" class="na" data-v="0">Didn't stay</button>` : ""}</span>
    </div>`).join("");
  $("pickers").querySelectorAll(".rpick").forEach((row) => {
    const k = row.dataset.k;
    row.querySelectorAll("button").forEach((b) => (b.onclick = () => { ratings[k] = Number(b.dataset.v); paint(); }));
  });
  $("course").innerHTML = `<option value="">Choose…</option>` + COURSES.map((c) => `<option>${c}</option>`).join("");
  const y = new Date().getFullYear();
  $("batch").innerHTML = `<option value="">Choose…</option>` + Array.from({ length: 16 }, (_, i) => y + 4 - i).map((v) => `<option>${v}</option>`).join("");
}

function paint() {
  $("pickers").querySelectorAll(".rpick").forEach((row) => {
    const v = ratings[row.dataset.k] || 0;
    row.querySelectorAll(".pick > button:not(.na)").forEach((b) => b.classList.toggle("on", Number(b.dataset.v) <= v));
  });
}

let existing = null;

async function showForm(u) {
  const gate = $("rgate"), mine = $("mine");
  if (!u) {
    form.classList.add("hide"); mine.classList.add("hide");
    gate.innerHTML = `<p class="note"><b>Only verified students can review.</b> Sign in, verify once with your college ID, then post anonymously or with your name.</p>
      <button class="btn" id="rsign">Sign in with Google</button>`;
    gate.classList.remove("hide");
    $("rsign").onclick = () => signIn().catch(() => {});
    return;
  }
  const snap = await getDoc(doc(db, "reviews", `${ID}__${u.uid}`)).catch(() => null);
  existing = snap && snap.exists() ? snap.data() : null;
  // Only students verified for THIS college can post or edit.
  const m = await getDoc(doc(db, "members", u.uid)).catch(() => null);
  const md = m && m.exists() ? m.data() : {};
  const verifiedHere = md.verified === true && md.college === ID;
  if (existing) {
    gate.classList.add("hide");
    mine.innerHTML = `<h3 style="margin:0 0 8px">Your review</h3>${reviewHtml(existing, true)}
      <div class="row" style="margin-top:8px"><button class="btn btn-ghost btn-sm" id="redit">Edit</button><button class="btn btn-bad btn-sm" id="rdel">Delete</button></div>`;
    mine.classList.remove("hide");
    form.classList.add("hide");
    $("redit").onclick = () => {
      if (!verifiedHere) { toast("Only verified students of this college can edit reviews."); return; }
      fill(existing); mine.classList.add("hide"); form.classList.remove("hide");
    };
    $("rdel").onclick = async () => {
      if (!confirm("Delete your review of this college?")) return;
      await deleteDoc(doc(db, "reviews", `${ID}__${u.uid}`));
      toast("Your review was deleted.");
      existing = null; showForm(u); loadReviews();
    };
  } else if (!verifiedHere) {
    mine.classList.add("hide");
    form.classList.add("hide");
    gate.innerHTML = md.verified
      ? `<p class="note">You're verified for a different college. Only verified students of <b>this</b> college can review it.</p>`
      : `<p class="note"><b>Only verified students can review.</b> Upload your college ID once — it's checked and deleted within a day or two. Then you can post anonymously or with your name.</p>
         <a class="btn" href="/verify?college=${encodeURIComponent(ID)}">Verify I study here</a>`;
    gate.classList.remove("hide");
  } else {
    gate.classList.add("hide");
    mine.classList.add("hide");
    form.classList.remove("hide");
    $("asname").textContent = u.displayName || "your Google name";
  }
}

function fill(r) {
  Object.assign(ratings, r.ratings || {});
  paint();
  $("text").value = r.text || "";
  $("course").value = r.course || "";
  $("batch").value = r.batch || "";
  $("fee").value = r.fee || "";
  $("placement").value = r.placement || "";
  $("pkg").value = r.pkg || "";
  const anonBox = form.querySelector(`input[name=ident][value=${r.anon === false ? "name" : "anon"}]`);
  if (anonBox) anonBox.checked = true;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const u = auth.currentUser;
  if (!u) return;
  const need = CATS.filter(([k]) => k !== "hostel").filter(([k]) => !ratings[k]);
  if (need.length) { toast(`Please rate: ${need.map(([, l]) => l).join(", ")}`); return; }
  const text = $("text").value.trim();
  if (text.length < 30) { toast("Please write at least a couple of sentences (30+ characters)."); return; }
  const fee = Number($("fee").value || 0);
  if (fee && (fee < 1000 || fee > 1000000)) { toast("Fee per year should be between ₹1,000 and ₹10,00,000."); return; }
  const pkg = Math.round(Number($("pkg").value || 0) * 10) / 10;
  if (pkg && (pkg < 1 || pkg > 100)) { toast("Package should be between 1 and 100 lakh per year."); return; }
  const r = {};
  CATS.forEach(([k]) => (r[k] = Number(ratings[k] || 0)));
  const rated = Object.values(r).filter(Boolean);
  const anon = (form.querySelector("input[name=ident]:checked") || {}).value !== "name";
  const data = {
    college: ID, uid: u.uid, status: "pending", verified: true,
    anon, name: anon ? "" : (u.displayName || "").slice(0, 80),
    ratings: r, overall: Math.round((rated.reduce((a, b) => a + b, 0) / rated.length) * 10) / 10,
    text: text.slice(0, 2000), course: $("course").value, batch: $("batch").value,
    fee: fee || 0, pkg: pkg || 0, placement: $("placement").value.trim().slice(0, 200),
    created: existing?.created || serverTimestamp(), updated: serverTimestamp(),
  };
  const btn = form.querySelector("button[type=submit]");
  btn.disabled = true;
  try {
    await setDoc(doc(db, "reviews", `${ID}__${u.uid}`), data);
    toast("Thanks! Your review will appear once it's approved.");
    existing = { ...data, created: null };
    showForm(u);
  } catch (err) {
    toast(err && err.code === "permission-denied" ? "Only verified students of this college can post a review." : "Couldn't save your review. Please try again.");
  } finally {
    btn.disabled = false;
  }
});

buildPickers();
loadSummary();
loadReviews();
onUser(showForm);
