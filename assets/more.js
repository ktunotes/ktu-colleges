// College page: campus photos, placements, clubs, seniors you can ask, and "Follow this college".
import { db, onUser, signIn, isAdmin, esc, toast, myMember, ago } from "./app.js";
import {
  doc, getDoc, getDocs, addDoc, setDoc, updateDoc, deleteDoc, collection, query, where, serverTimestamp, arrayUnion, arrayRemove,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const ID = document.body.dataset.college;
const $ = (id) => document.getElementById(id);
let user = null, member = {}, admin = false;
const verifiedHere = () => member.verified === true && member.college === ID;
const verifyBtn = (what) => `<a class="btn btn-sm" href="/verify?college=${encodeURIComponent(ID)}">Verify to ${what}</a>`;
const signBtn = (id) => `<button class="btn btn-sm" id="${id}">Sign in with Google</button>`;
const hide = (kind, id) => (admin ? `<button class="btn btn-bad btn-sm" data-mhide="${kind}" data-id="${esc(id)}">Hide</button>` : "");

function gate(box, what, onOpen) {
  if (!user) { box.innerHTML = `<p class="meta">Verified students of this college can ${what}.</p>${signBtn(box.id + "-s")}`; $(box.id + "-s").onclick = () => signIn().catch(() => {}); return false; }
  if (!verifiedHere()) { box.innerHTML = `<p class="meta">Only verified students of this college can ${what}.</p>${member.verified ? "" : verifyBtn(what.split(" ")[0])}`; return false; }
  box.innerHTML = `<button class="btn btn-sm" type="button">+ ${what[0].toUpperCase() + what.slice(1)}</button>`;
  box.querySelector("button").onclick = () => { box.innerHTML = ""; onOpen(); };
  return true;
}

/** Image file → JPEG data URL no wider than maxSide and no bigger than maxLen characters. */
function shrink(file, maxSide, maxLen) {
  return new Promise((res, rej) => {
    const img = new Image();
    img.onload = () => {
      const k = Math.min(1, maxSide / Math.max(img.width, img.height));
      const cv = document.createElement("canvas");
      cv.width = Math.round(img.width * k); cv.height = Math.round(img.height * k);
      cv.getContext("2d").drawImage(img, 0, 0, cv.width, cv.height);
      let q = 0.82, out = cv.toDataURL("image/jpeg", q);
      while (out.length > maxLen && q > 0.3) { q -= 0.08; out = cv.toDataURL("image/jpeg", q); }
      URL.revokeObjectURL(img.src);
      out.length > maxLen ? rej(new Error("too big")) : res(out);
    };
    img.onerror = () => rej(new Error("not an image"));
    img.src = URL.createObjectURL(file);
  });
}

/* ── Photos ───────────────────────────────────────────────────── */
async function loadPhotos() {
  const box = $("phlist");
  try {
    const s = await getDocs(query(collection(db, "photos"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (b.created?.seconds || 0) - (a.created?.seconds || 0));
    $("nph").textContent = rows.length || "";
    box.innerHTML = rows.length ? `<div class="gallery">${rows.map((p) => `<figure class="ph">
        <button type="button" class="ph-open" data-id="${esc(p.id)}" aria-label="Open photo"><img src="${esc(p.thumb)}" alt="${esc(p.caption || "Campus photo")}" loading="lazy"></button>
        ${p.caption ? `<figcaption>${esc(p.caption)}</figcaption>` : ""}${hide("photos", p.id)}</figure>`).join("")}</div>`
      : `<p class="empty">No campus photos yet.</p>`;
    box.querySelectorAll(".ph-open").forEach((b) => (b.onclick = () => openPhoto(b.dataset.id, b.querySelector("img").alt)));
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load photos.</p>`; }
}
async function openPhoto(id, alt) {
  const d = document.createElement("dialog");
  d.className = "ph-view";
  d.innerHTML = `<button class="ph-x" aria-label="Close">✕</button><p class="meta">Loading…</p>`;
  document.body.append(d); d.showModal();
  d.onclick = (e) => { if (e.target === d || e.target.classList.contains("ph-x")) { d.close(); d.remove(); } };
  try {
    const f = await getDoc(doc(db, "photoFull", id));
    d.querySelector("p").outerHTML = f.exists() ? `<img src="${esc(f.data().img)}" alt="${esc(alt)}">` : `<p class="empty">Photo not found.</p>`;
  } catch (e) { d.querySelector("p").textContent = "Couldn't load the photo."; }
}
function photoGate() {
  gate($("phgate"), "add campus photos", () => $("phform").classList.remove("hide"));
}
function buildPhotoForm() {
  $("phform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = $("phfile").files[0];
    if (!file) return toast("Choose a photo.");
    if (!$("phok").checked) return toast("Please confirm the photo is yours and shows no one's face up close.");
    const btn = $("phform").querySelector("button[type=submit]");
    btn.disabled = true; btn.textContent = "Uploading…";
    try {
      const [thumb, img] = await Promise.all([shrink(file, 480, 90000), shrink(file, 1600, 700000)]);
      const caption = $("phcap").value.trim().slice(0, 120);
      const ref = await addDoc(collection(db, "photos"), { uid: user.uid, college: ID, caption, thumb, status: "pending", created: serverTimestamp() });
      await setDoc(doc(db, "photoFull", ref.id), { uid: user.uid, college: ID, img });
      $("phform").reset(); $("phform").classList.add("hide");
      $("phgate").innerHTML = `<p class="note">Thanks! Your photo will appear once it's approved.</p>`;
    } catch (err) {
      toast(err.message === "not an image" ? "That file isn't a photo." : err.code === "permission-denied" ? "Only verified students of this college can add photos." : "Couldn't upload. Try a smaller photo.");
    } finally { btn.disabled = false; btn.textContent = "Upload photo"; }
  });
}

/* ── Clubs ────────────────────────────────────────────────────── */
async function loadClubs() {
  const box = $("cllist");
  try {
    const s = await getDocs(query(collection(db, "clubs"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => a.name.localeCompare(b.name));
    $("ncl").textContent = rows.length || "";
    box.innerHTML = rows.length ? rows.map((c) => `<div class="club">
        <div><b>${esc(c.name)}</b> <span class="tag">${esc(c.kind)}</span>${hide("clubs", c.id)}</div>
        ${c.desc ? `<p>${esc(c.desc)}</p>` : ""}
        ${c.link ? `<a href="${esc(c.link)}" target="_blank" rel="noopener nofollow ugc">${esc(c.link.replace(/^https:\/\/(www\.)?/, "").slice(0, 60))} ↗</a>` : ""}
      </div>`).join("") : `<p class="empty">No clubs listed yet.</p>`;
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load clubs.</p>`; }
}
function clubGate() { gate($("clgate"), "add a club", () => $("clform").classList.remove("hide")); }
function buildClubForm() {
  $("clform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = $("clname").value.trim(), link = $("cllink").value.trim();
    if (name.length < 2) return toast("Enter the club's name.");
    if (link && !/^https:\/\/\S+\.\S+/.test(link)) return toast("The link must start with https://");
    const btn = $("clform").querySelector("button[type=submit]"); btn.disabled = true;
    try {
      await addDoc(collection(db, "clubs"), {
        uid: user.uid, college: ID, name: name.slice(0, 80), kind: $("clkind").value, link: link.slice(0, 300),
        desc: $("cldesc").value.trim().slice(0, 400), status: "pending", created: serverTimestamp(),
      });
      $("clform").reset(); $("clform").classList.add("hide");
      $("clgate").innerHTML = `<p class="note">Thanks! The club will appear once it's approved.</p>`;
    } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can add clubs." : "Couldn't save. Try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Placements ───────────────────────────────────────────────── */
async function loadPlacements() {
  const box = $("pllist");
  try {
    const s = await getDocs(query(collection(db, "placements"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() }));
    $("npl").textContent = rows.length || "";
    if (!rows.length) { $("plsum").innerHTML = ""; box.innerHTML = `<p class="empty">No placements reported yet.</p>`; return; }
    const companies = new Set(rows.map((r) => r.company.toLowerCase())).size;
    const ctcs = rows.map((r) => r.ctc).filter((x) => x > 0).sort((a, b) => a - b);
    const hired = rows.reduce((t, r) => t + (r.offers || 0), 0);
    $("plsum").innerHTML = `<div class="money">
      <div><b>${companies}</b><small>companies</small></div>
      ${ctcs.length ? `<div><b>₹${ctcs[ctcs.length - 1]} L</b><small>highest reported</small></div><div><b>₹${ctcs[Math.floor(ctcs.length / 2)]} L</b><small>median package</small></div>` : ""}
      ${hired ? `<div><b>${hired}</b><small>offers reported</small></div>` : ""}</div>`;
    const years = [...new Set(rows.map((r) => r.year))].sort((a, b) => b - a);
    box.innerHTML = years.map((y) => `<h3 class="pl-year">${y}</h3><div class="pl-list">${rows.filter((r) => r.year === y)
      .sort((a, b) => (b.ctc || 0) - (a.ctc || 0) || a.company.localeCompare(b.company))
      .map((r) => `<div class="pl"><b>${esc(r.company)}</b>${r.role ? `<span>${esc(r.role)}</span>` : ""}
        <small>${r.ctc ? "₹" + r.ctc + " LPA" : ""}${r.ctc && r.offers ? " · " : ""}${r.offers ? r.offers + " hired" : ""}</small>${hide("placements", r.id)}</div>`).join("")}</div>`).join("");
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load placements.</p>`; }
}
function placementGate() { gate($("plgate"), "add a placement", () => $("plform").classList.remove("hide")); }
function buildPlacementForm() {
  $("plform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const company = $("plcompany").value.trim(), year = Number($("plyear").value);
    const ctc = $("plctc").value ? Math.round(Number($("plctc").value) * 10) / 10 : 0;
    const offers = $("ploffers").value ? Math.round(Number($("ploffers").value)) : 0;
    if (company.length < 2) return toast("Enter the company name.");
    if (!(year >= 2015 && year <= 2035)) return toast("Enter the placement year, e.g. 2026.");
    if (ctc && !(ctc >= 1 && ctc <= 100)) return toast("Package should be in lakh per year, between 1 and 100.");
    if (offers && !(offers >= 1 && offers <= 500)) return toast("Students hired should be between 1 and 500.");
    const btn = $("plform").querySelector("button[type=submit]"); btn.disabled = true;
    const d = { uid: user.uid, college: ID, company: company.slice(0, 80), year, role: $("plrole").value.trim().slice(0, 80), status: "pending", created: serverTimestamp() };
    if (ctc) d.ctc = ctc;
    if (offers) d.offers = offers;
    try {
      await addDoc(collection(db, "placements"), d);
      $("plform").reset(); $("plform").classList.add("hide");
      $("plgate").innerHTML = `<p class="note">Thanks! It will appear once it's checked.</p>`;
    } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can add placements." : "Couldn't save. Try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Seniors you can ask ──────────────────────────────────────── */
async function loadSeniors() {
  const box = $("snlist");
  try {
    const s = await getDocs(query(collection(db, "mentors"), where("college", "==", ID), where("status", "==", "approved")));
    const rows = s.docs.map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (a.year || 0) - (b.year || 0));
    $("nsn").textContent = rows.length || "";
    box.innerHTML = rows.length ? rows.map((m) => `<div class="senior">
        <div class="sn-av">${esc((m.name || "?").trim()[0] || "?")}</div>
        <div><b>${esc(m.name)}</b> <span class="badge">✓ Verified</span>${hide("mentors", m.id)}
          <div class="meta">${esc(m.branch)}${m.year ? " · " + (m.year <= new Date().getFullYear() ? "Graduated " : "Batch of ") + m.year : ""}</div>
          <p>Can help with: ${esc(m.topics)}</p>
          <div class="row">${m.link ? `<a class="btn btn-ghost btn-sm" href="${esc(m.link)}" target="_blank" rel="noopener nofollow ugc">Profile ↗</a>` : ""}
            <a class="btn btn-ghost btn-sm" href="#qa" onclick="document.querySelector('.ctabs button[data-tab=qa]').click()">Ask in Q&amp;A</a></div></div>
      </div>`).join("") : `<p class="empty">No seniors listed yet.</p>`;
    wireHide(box);
  } catch (e) { box.innerHTML = `<p class="empty">Couldn't load seniors.</p>`; }
}
async function seniorGate() {
  const box = $("sngate");
  if (!user || !verifiedHere()) { gate(box, "offer help as a senior", () => {}); return; }
  const mine = await getDoc(doc(db, "mentors", user.uid)).catch(() => null);
  if (mine && mine.exists()) {
    const m = mine.data();
    box.innerHTML = `<p class="note">You're listed as a senior${m.status === "approved" ? "" : " (waiting for approval)"}. <button class="linkbtn" id="snoff">Remove me</button></p>`;
    $("snoff").onclick = async () => { await deleteDoc(doc(db, "mentors", user.uid)); toast("Removed."); seniorGate(); loadSeniors(); };
    return;
  }
  gate(box, "offer help as a senior", () => { $("snname").textContent = user.displayName || "your Google name"; $("snform").classList.remove("hide"); });
}
function buildSeniorForm() {
  $("snyear").max = new Date().getFullYear() + 4;
  $("snform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const topics = $("sntopics").value.trim(), link = $("snlink").value.trim(), year = Number($("snyear").value || 0);
    if (topics.length < 5) return toast("Say what you can help with.");
    if (link && !/^https:\/\/\S+\.\S+/.test(link)) return toast("The link must start with https://");
    const btn = $("snform").querySelector("button[type=submit]"); btn.disabled = true;
    try {
      await setDoc(doc(db, "mentors", user.uid), {
        uid: user.uid, college: ID, name: (user.displayName || "").slice(0, 80), branch: $("snbranch").value.trim().slice(0, 60) || "B.Tech",
        year, topics: topics.slice(0, 200), link: link.slice(0, 300), status: "pending", created: serverTimestamp(),
      });
      $("snform").reset(); $("snform").classList.add("hide");
      toast("Thanks! You'll be listed once it's approved."); seniorGate();
    } catch (err) { toast(err.code === "permission-denied" ? "Only verified students of this college can be listed." : "Couldn't save. Try again."); }
    finally { btn.disabled = false; }
  });
}

/* ── Follow this college ──────────────────────────────────────── */
async function followButton() {
  const b = $("follow");
  if (!b) return;
  let on = false;
  if (user) {
    const f = await getDoc(doc(db, "follows", user.uid)).catch(() => null);
    on = !!(f && f.exists() && (f.data().colleges || []).includes(ID));
  }
  b.textContent = on ? "✓ Following" : "＋ Follow";
  b.classList.toggle("on", on);
  b.onclick = async () => {
    if (!user) { try { await signIn(); } catch (e) {} return; }
    try {
      await setDoc(doc(db, "follows", user.uid), { colleges: on ? arrayRemove(ID) : arrayUnion(ID), updated: serverTimestamp() }, { merge: true });
      toast(on ? "Unfollowed." : "Following. New events here show at the top of the home page for you.");
      followButton();
    } catch (e) { toast("Couldn't update. Try again."); }
  };
}

/* ── Admin hide ───────────────────────────────────────────────── */
function wireHide(root) {
  root.querySelectorAll("[data-mhide]").forEach((b) => (b.onclick = async () => {
    await updateDoc(doc(db, b.dataset.mhide, b.dataset.id), { status: "rejected" });
    toast("Hidden."); loadPhotos(); loadClubs(); loadSeniors(); loadPlacements();
  }));
}

buildPhotoForm(); buildClubForm(); buildSeniorForm(); buildPlacementForm();
onUser(async (u) => {
  user = u; admin = isAdmin(u); member = await myMember(u);
  photoGate(); clubGate(); seniorGate(); placementGate(); followButton();
  loadPhotos(); loadClubs(); loadSeniors(); loadPlacements();
});
