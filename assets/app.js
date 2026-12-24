// Shared: Firebase, Google sign-in, header account button, helpers.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import {
  getAuth, GoogleAuthProvider, signInWithPopup, signOut, onAuthStateChanged,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
import { getFirestore } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
import { firebaseConfig, ADMINS } from "./firebase-config.js";

export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);

export const CATS = [
  ["faculty", "Faculty & teaching"],
  ["placements", "Placements"],
  ["infrastructure", "Labs & infrastructure"],
  ["hostel", "Hostel & food"],
  ["campus", "Campus life"],
];

export const COURSES = [
  "B.Tech CSE", "B.Tech ECE", "B.Tech EEE", "B.Tech ME", "B.Tech CE", "B.Tech IT",
  "B.Tech AI & DS", "B.Tech CS (AI & ML)", "B.Tech CS (Data Science)", "B.Tech EI / AEI",
  "B.Tech (other branch)", "M.Tech", "MCA", "MBA", "B.Arch", "Other",
];

export const isAdmin = (u) => !!u && ADMINS.includes((u.email || "").toLowerCase());

export function signIn() {
  const p = new GoogleAuthProvider();
  p.setCustomParameters({ prompt: "select_account" });
  return signInWithPopup(auth, p).catch((e) => {
    if (e && e.code !== "auth/popup-closed-by-user" && e.code !== "auth/cancelled-popup-request") {
      toast("Couldn't sign in. Allow pop-ups for this site and try again.");
    }
    throw e;
  });
}
export const logOut = () => signOut(auth);

/** Calls fn(user) now and whenever the sign-in state changes. */
export const onUser = (fn) => onAuthStateChanged(auth, fn);

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export function stars(v, size = "") {
  const n = Math.round((Number(v) || 0) * 2) / 2;
  let h = "";
  for (let i = 1; i <= 5; i++) h += `<span class="st ${n >= i ? "on" : n >= i - 0.5 ? "half" : ""}">★</span>`;
  return `<span class="stars ${size}" aria-label="${(Number(v) || 0).toFixed(1)} out of 5">${h}</span>`;
}

let toastTimer;
export function toast(msg) {
  let t = document.getElementById("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 3800);
}

export const fmtINR = (n) => "₹" + Math.round(n).toLocaleString("en-IN");

/** Header: "Sign in" button, or the student's first name with a small menu. */
export function mountAccount(el) {
  if (!el) return;
  onUser((u) => {
    if (!u) {
      el.innerHTML = `<button class="btn btn-sm btn-light" id="acc-in">Sign in</button>`;
      el.querySelector("#acc-in").onclick = () => signIn().catch(() => {});
      return;
    }
    const first = esc((u.displayName || u.email || "You").split(" ")[0]);
    el.innerHTML = `
      <details class="acc">
        <summary class="btn btn-sm btn-light">${first} ▾</summary>
        <div class="acc-menu">
          <div class="acc-mail">${esc(u.email || "")}</div>
          <a href="/verify">Verify as a student</a>
          ${isAdmin(u) ? `<a href="/admin">Admin</a>` : ""}
          <button id="acc-out">Sign out</button>
        </div>
      </details>`;
    el.querySelector("#acc-out").onclick = () => logOut();
  });
}

mountAccount(document.getElementById("account"));

/* ── Community (events, feedback, Q&A) ─────────────────────────── */

export const EVENT_KINDS = ["Tech fest", "Hackathon", "Workshop", "Arts fest", "Sports meet", "Seminar / talk", "Cultural", "Other"];
export const FB_TOPICS = ["Teaching", "Exams & results", "Labs & facilities", "Hostel & food", "Administration", "Fees", "Placement cell", "Safety", "Other"];

import { doc as _doc, getDoc as _getDoc } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
/** members/{uid} for the signed-in user ({} if none). */
export async function myMember(u) {
  if (!u) return {};
  const m = await _getDoc(_doc(db, "members", u.uid)).catch(() => null);
  return m && m.exists() ? m.data() : {};
}

/** "Post as" radios (anonymous / with name). */
export function identHtml(prefix, u) {
  return `<fieldset class="ident"><legend>Post as</legend>
    <label><input type="radio" name="${prefix}-ident" value="anon" checked> <span><b>Anonymous</b></span></label>
    <label><input type="radio" name="${prefix}-ident" value="name"> <span><b>With my name</b><small>${esc((u && u.displayName) || "your Google name")}</small></span></label>
  </fieldset>`;
}
export function readIdent(root, prefix, u) {
  const anon = (root.querySelector(`input[name=${prefix}-ident]:checked`) || {}).value !== "name";
  return { anon, name: anon ? "" : ((u && u.displayName) || "").slice(0, 80) };
}
export function whoHtml(r, verified = true) {
  const n = r.anon === false && r.name ? `<b class="who-name">${esc(r.name)}</b>` : `<span class="who-anon">Anonymous</span>`;
  return n + (verified ? ` <span class="badge">✓ Verified student</span>` : "");
}

export function ago(ts) {
  const s = ts && ts.seconds ? Date.now() / 1000 - ts.seconds : 0;
  if (!s) return "just now";
  if (s < 3600) return Math.max(1, Math.round(s / 60)) + " min ago";
  if (s < 86400) return Math.round(s / 3600) + " h ago";
  if (s < 86400 * 30) return Math.round(s / 86400) + " d ago";
  return new Date(ts.seconds * 1000).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}
export function fmtDay(iso) {
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
}
export const todayISO = () => new Date(Date.now() + 5.5 * 3600e3).toISOString().slice(0, 10);

export function eventCard(ev, collegeName, collegeId) {
  const range = ev.end && ev.end !== ev.start ? `${fmtDay(ev.start)} – ${fmtDay(ev.end)}` : fmtDay(ev.start);
  const d = new Date(ev.start + "T00:00:00");
  return `<article class="ev">
    <div class="ev-date"><b>${d.getDate()}</b><span>${d.toLocaleDateString("en-IN", { month: "short" })}</span></div>
    <div class="ev-main">
      <div class="tags"><span class="tag">${esc(ev.kind)}</span><span class="tag code">${esc(ev.mode)}</span>${ev.status && ev.status !== "approved" ? `<span class="badge pend">${ev.status === "rejected" ? "Not published" : "Waiting for approval"}</span>` : ""}</div>
      <h3>${esc(ev.title)}</h3>
      <div class="meta">${range}${collegeName ? ` · <a href="/${esc(collegeId)}">${esc(collegeName)}</a>` : ""}${ev.venue ? " · " + esc(ev.venue) : ""}</div>
      <p>${esc(ev.desc)}</p>
      ${ev.link ? `<a class="btn btn-sm" href="${esc(ev.link)}" target="_blank" rel="noopener nofollow ugc">Details / register ↗</a>` : ""}
    </div></article>`;
}

/* ── Reel reviews (Instagram Reels / YouTube Shorts) ──────────── */

/** Instagram or YouTube link → {platform, vid}, or null. */
export function parseReel(url) {
  const u = String(url || "").trim();
  let m = u.match(/(?:youtube\.com\/(?:shorts\/|watch\?(?:.*&)?v=|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{11})/);
  if (m) return { platform: "youtube", vid: m[1] };
  m = u.match(/instagram\.com\/(?:[A-Za-z0-9_.]+\/)?(?:reels?|p|tv)\/([A-Za-z0-9_-]{5,40})/);
  if (m) return { platform: "instagram", vid: m[1] };
  return null;
}
export function reelSrc(r) {
  return r.platform === "youtube"
    ? `https://www.youtube-nocookie.com/embed/${encodeURIComponent(r.vid)}?autoplay=1&rel=0&playsinline=1`
    : `https://www.instagram.com/reel/${encodeURIComponent(r.vid)}/embed/`;
}
export function reelHtml(r, collegeName, collegeId, extra = "") {
  const thumb = r.platform === "youtube" ? `<img src="https://i.ytimg.com/vi/${esc(r.vid)}/hqdefault.jpg" alt="" loading="lazy">` : "";
  return `<figure class="reel ${esc(r.platform)}" data-p="${esc(r.platform)}" data-v="${esc(r.vid)}">
    <button class="reel-play" type="button" aria-label="Play reel review">${thumb}<span class="reel-icon">▶</span>
      <span class="reel-src">${r.platform === "youtube" ? "YouTube" : "Instagram"}</span></button>
    <figcaption>${r.caption ? `<b>${esc(r.caption)}</b>` : ""}
      <span>${collegeName ? `<a href="/${esc(collegeId)}#reviews">${esc(collegeName)}</a> · ` : ""}${whoHtml(r, false)} <span class="badge">✓ Verified</span></span>
      ${r.status && r.status !== "approved" ? `<span class="badge pend">${r.status === "rejected" ? "Not published" : "Waiting for approval"}</span>` : ""}${extra}</figcaption>
  </figure>`;
}
/** Click a reel to load its player (no third-party video loads until then). */
export function wireReels(root) {
  root.querySelectorAll(".reel-play").forEach((b) => (b.onclick = () => {
    const f = b.closest(".reel");
    const fr = document.createElement("iframe");
    fr.src = reelSrc({ platform: f.dataset.p, vid: f.dataset.v });
    fr.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    fr.setAttribute("allowfullscreen", "");
    fr.setAttribute("scrolling", "no");
    fr.title = "Reel review";
    b.replaceWith(fr);
  }));
}

/** Compact review card for lists across colleges. */
export function reviewCard(r, collegeName, collegeId) {
  const t = r.text || "";
  return `<a class="rcard" href="/${esc(collegeId)}#reviews">
    <div class="rcard-top">${stars(r.overall)} <b>${Number(r.overall || 0).toFixed(1)}</b></div>
    <p>“${esc(t.length > 220 ? t.slice(0, 217).trimEnd() + "…" : t)}”</p>
    <div class="rcard-who">${whoHtml(r)}${r.course ? " · " + esc(r.course) : ""}</div>
    <div class="rcard-col">${esc(collegeName || "")}</div></a>`;
}

// Phone "More" menu: close it when tapping elsewhere.
document.addEventListener("click", (e) => {
  const m = document.querySelector(".tb-more[open]");
  if (m && !m.contains(e.target)) m.open = false;
});
