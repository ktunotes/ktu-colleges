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
    ${st.fee ? `<p class="meta" style="margin:12px 0 0">Fee reported by students: about <b>${fmtINR(st.fee.median)}</b> a year (${st.fee.n} report${st.fee.n > 1 ? "s" : ""})</p>` : ""}`;
}

function reviewHtml(r, mine = false) {
  const named = r.anon === false && r.name;
  const who = [named ? `<b class="who-name">${esc(r.name)}</b>` : `<span class="who-anon">Anonymous</span>`,
    `<span class="badge">✓ Verified student</span>`,
    r.course ? esc(r.course) : "", r.batch ? `${esc(r.batch)} batch` : ""].filter(Boolean).join(" · ");
  const extra = [r.fee ? `Fee: ${fmtINR(r.fee)}/year` : "", r.placement ? `Placements: ${esc(r.placement)}` : ""].filter(Boolean);
  return `<div class="review">
    <div class="who">${stars(r.overall)} ${who} ${mine && r.status !== "approved" ? `<span class="badge pend">${r.status === "rejected" ? "Not published" : "Waiting for approval"}</span>` : ""}</div>
    <div class="minis">${CATS.filter(([k]) => r.ratings && r.ratings[k]).map(([k, l]) => `<span>${l} <b>${r.ratings[k]}</b></span>`).join("")}</div>
    ${r.text ? `<p>${esc(r.text)}</p>` : ""}
    ${extra.length ? `<div class="minis" style="margin-top:6px">${extra.map((e) => `<span>${e}</span>`).join("")}</div>` : ""}
  </div>`;
}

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
  const r = {};
  CATS.forEach(([k]) => (r[k] = Number(ratings[k] || 0)));
  const rated = Object.values(r).filter(Boolean);
  const anon = (form.querySelector("input[name=ident]:checked") || {}).value !== "name";
  const data = {
    college: ID, uid: u.uid, status: "pending", verified: true,
    anon, name: anon ? "" : (u.displayName || "").slice(0, 80),
    ratings: r, overall: Math.round((rated.reduce((a, b) => a + b, 0) / rated.length) * 10) / 10,
    text: text.slice(0, 2000), course: $("course").value, batch: $("batch").value,
    fee: fee || 0, placement: $("placement").value.trim().slice(0, 200),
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
