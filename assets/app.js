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
