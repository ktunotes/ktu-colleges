// Student verification: upload a college ID photo, checked by an admin, then deleted.
import { db, auth, onUser, signIn, esc, toast } from "./app.js";
import { doc, getDoc, setDoc, deleteDoc, serverTimestamp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
$("vcollege").innerHTML = `<option value="">Choose your college…</option>` +
  colleges.slice().sort((a, b) => a.name.localeCompare(b.name)).map((c) => `<option value="${c.id}">${esc(c.name)} — ${esc(c.place)}</option>`).join("");
const nameOf = (id) => (colleges.find((c) => c.id === id) || {}).name || id;
const pre = new URLSearchParams(location.search).get("college");
if (pre && colleges.some((c) => c.id === pre)) $("vcollege").value = pre;

/** Shrinks the photo so it fits comfortably in one Firestore document. */
function shrink(file) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      let w = img.naturalWidth, h = img.naturalHeight;
      const max = 1400;
      if (Math.max(w, h) > max) { const s = max / Math.max(w, h); w = Math.round(w * s); h = Math.round(h * s); }
      const cv = document.createElement("canvas");
      cv.width = w; cv.height = h;
      cv.getContext("2d").drawImage(img, 0, 0, w, h);
      let q = 0.8, out = cv.toDataURL("image/jpeg", q);
      while (out.length > 700000 && q > 0.35) { q -= 0.1; out = cv.toDataURL("image/jpeg", q); }
      URL.revokeObjectURL(img.src);
      out.length > 850000 ? reject(new Error("too big")) : resolve(out);
    };
    img.onerror = () => reject(new Error("not an image"));
    img.src = URL.createObjectURL(file);
  });
}

let photo = null;
$("vfile").addEventListener("change", async () => {
  const f = $("vfile").files[0];
  photo = null;
  $("vprev").classList.add("hide");
  if (!f) return;
  try {
    photo = await shrink(f);
    $("vprev").src = photo;
    $("vprev").classList.remove("hide");
  } catch (e) {
    toast("Please choose a clear photo (JPG or PNG) of your ID card.");
  }
});

async function show(u) {
  const st = $("vstatus");
  if (!u) {
    $("vform").classList.add("hide");
    st.innerHTML = `<p>Sign in with Google first. Only verified students can review their college, post its events, give feedback and answer questions — anonymously or with their name.</p><button class="btn" id="vsign">Sign in with Google</button>`;
    $("vsign").onclick = () => signIn().catch(() => {});
    return;
  }
  const [m, v] = await Promise.all([
    getDoc(doc(db, "members", u.uid)).catch(() => null),
    getDoc(doc(db, "verifications", u.uid)).catch(() => null),
  ]);
  if (m && m.exists() && m.data().verified) {
    $("vform").classList.add("hide");
    st.innerHTML = `<p class="note">✓ You're verified as a student of <b>${esc(nameOf(m.data().college))}</b>. You can now review it, post its events, give feedback and answer questions — anonymously or with your name.</p>
      <a class="btn" href="/${m.data().college}#rate">Write your review</a>`;
    return;
  }
  if (v && v.exists()) {
    $("vform").classList.add("hide");
    st.innerHTML = `<p class="note">Your ID for <b>${esc(nameOf(v.data().college))}</b> is waiting to be checked. This usually takes a day or two. The photo is deleted as soon as it's checked.</p>
      <button class="btn btn-ghost btn-sm" id="vcancel">Withdraw and delete my photo</button>`;
    $("vcancel").onclick = async () => {
      await deleteDoc(doc(db, "verifications", u.uid));
      toast("Your photo was deleted.");
      show(u);
    };
    return;
  }
  const rej = m && m.exists() && m.data().rejected;
  st.innerHTML = rej ? `<p class="note warn">Your last ID photo couldn't be verified (${esc(m.data().reason || "unclear photo or different college")}). You can try again.</p>` : "";
  $("vform").classList.remove("hide");
}

$("vform").addEventListener("submit", async (e) => {
  e.preventDefault();
  const u = auth.currentUser;
  if (!u) return;
  if (!$("vcollege").value) { toast("Choose your college."); return; }
  if (!photo) { toast("Add a photo of your college ID card."); return; }
  if (!$("vok").checked) { toast("Please tick the box to confirm."); return; }
  const btn = $("vform").querySelector("button[type=submit]");
  btn.disabled = true;
  try {
    await setDoc(doc(db, "verifications", u.uid), { uid: u.uid, college: $("vcollege").value, img: photo, created: serverTimestamp() });
    toast("Sent! We'll check it soon.");
    photo = null;
    show(u);
  } catch (err) {
    toast("Couldn't send the photo. Please try again.");
  } finally {
    btn.disabled = false;
  }
});

onUser(show);
