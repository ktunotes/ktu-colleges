// Admin: approve/reject reviews and ID verifications; keeps meta/stats up to date.
import { db, onUser, signIn, isAdmin, esc, toast, stars, fmtINR, CATS } from "./app.js";
import {
  doc, getDoc, setDoc, updateDoc, deleteDoc, collection, query, where, getDocs, serverTimestamp,
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const nameOf = (id) => (colleges.find((c) => c.id === id) || {}).name || id;

/** Recounts one college's approved reviews into meta/stats.colleges[id]. */
async function recompute(collegeId) {
  const snap = await getDocs(query(collection(db, "reviews"), where("college", "==", collegeId), where("status", "==", "approved")));
  const rows = snap.docs.map((d) => d.data());
  let entry = null;
  if (rows.length) {
    const cat = {};
    CATS.forEach(([k]) => {
      const v = rows.map((r) => (r.ratings || {})[k]).filter((x) => x > 0);
      if (v.length) cat[k] = Math.round((v.reduce((a, b) => a + b, 0) / v.length) * 10) / 10;
    });
    const avg = Math.round((rows.reduce((a, r) => a + (r.overall || 0), 0) / rows.length) * 10) / 10;
    const fees = rows.map((r) => r.fee).filter((x) => x > 0).sort((a, b) => a - b);
    entry = { n: rows.length, avg, cat };
    if (fees.length) entry.fee = { n: fees.length, median: fees[Math.floor(fees.length / 2)] };
    const pk = rows.map((r) => r.pkg).filter((x) => x > 0).sort((a, b) => a - b);
    if (pk.length) entry.pkg = { n: pk.length, median: pk[Math.floor(pk.length / 2)] };
  }
  const ref = doc(db, "meta", "stats");
  const cur = await getDoc(ref);
  const all = cur.exists() ? cur.data().colleges || {} : {};
  if (entry) all[collegeId] = entry; else delete all[collegeId];
  await setDoc(ref, { colleges: all, updated: serverTimestamp() });
}

async function loadReviews() {
  const box = $("areviews");
  box.innerHTML = `<p class="meta">Loading…</p>`;
  const snap = await getDocs(query(collection(db, "reviews"), where("status", "==", "pending")));
  $("nrev").textContent = snap.size;
  if (!snap.size) { box.innerHTML = `<p class="empty">No reviews waiting. 🎉</p>`; return; }
  box.innerHTML = snap.docs.map((d) => {
    const r = d.data();
    return `<div class="adm-item" data-id="${esc(d.id)}">
      <div><b>${esc(nameOf(r.college))}</b> · ${stars(r.overall)} ${r.overall} · ${r.anon === false ? "Posting as <b>" + esc(r.name) + "</b>" : "Anonymous"}</div>
      <div class="minis">${CATS.map(([k, l]) => `<span>${l}: <b>${r.ratings?.[k] || "–"}</b></span>`).join("")}</div>
      <div class="minis">${[r.course, r.batch && r.batch + " batch", r.fee && "Fee " + fmtINR(r.fee), r.placement && "Placements: " + r.placement].filter(Boolean).map((x) => `<span>${esc(x)}</span>`).join("")}</div>
      <p style="margin:0;white-space:pre-wrap">${esc(r.text)}</p>
      <div class="row"><button class="btn btn-sm" data-act="ok">Approve</button><button class="btn btn-sm btn-bad" data-act="no">Reject</button></div>
    </div>`;
  }).join("");
  box.querySelectorAll(".adm-item").forEach((it) => {
    const id = it.dataset.id;
    const r = snap.docs.find((d) => d.id === id).data();
    it.querySelectorAll("button").forEach((b) => (b.onclick = async () => {
      b.disabled = true;
      try {
        if (b.dataset.act === "ok") {
          await updateDoc(doc(db, "reviews", id), { status: "approved", reviewed: serverTimestamp() });
        } else {
          await updateDoc(doc(db, "reviews", id), { status: "rejected", reviewed: serverTimestamp() });
        }
        await recompute(r.college);
        it.remove();
        $("nrev").textContent = Number($("nrev").textContent) - 1;
        toast(b.dataset.act === "ok" ? "Published." : "Rejected.");
      } catch (e) { toast("Failed: " + (e.code || e.message)); b.disabled = false; }
    }));
  });
}

async function loadVerifications() {
  const box = $("aver");
  box.innerHTML = `<p class="meta">Loading…</p>`;
  const snap = await getDocs(collection(db, "verifications"));
  $("nver").textContent = snap.size;
  if (!snap.size) { box.innerHTML = `<p class="empty">No ID photos waiting.</p>`; return; }
  box.innerHTML = snap.docs.map((d) => {
    const v = d.data();
    return `<div class="adm-item" data-id="${esc(d.id)}">
      <div>Claims: <b>${esc(nameOf(v.college))}</b></div>
      <img src="${esc(v.img)}" alt="Submitted college ID">
      <div class="row"><button class="btn btn-sm" data-act="ok">Verify</button>
        <select data-reason><option>Unclear photo</option><option>Different college</option><option>Not a college ID</option><option>Expired ID</option></select>
        <button class="btn btn-sm btn-bad" data-act="no">Reject</button></div>
    </div>`;
  }).join("");
  box.querySelectorAll(".adm-item").forEach((it) => {
    const uid = it.dataset.id;
    const v = snap.docs.find((d) => d.id === uid).data();
    it.querySelectorAll("button").forEach((b) => (b.onclick = async () => {
      b.disabled = true;
      try {
        if (b.dataset.act === "ok") {
          await setDoc(doc(db, "members", uid), { verified: true, college: v.college, at: serverTimestamp() });
          // Badge any reviews this student already wrote for that college.
          const rs = await getDocs(query(collection(db, "reviews"), where("uid", "==", uid)));
          for (const d of rs.docs) if (d.data().college === v.college && !d.data().verified) await updateDoc(d.ref, { verified: true });
        } else {
          await setDoc(doc(db, "members", uid), { verified: false, rejected: true, reason: it.querySelector("[data-reason]").value, at: serverTimestamp() });
        }
        await deleteDoc(doc(db, "verifications", uid)); // the photo is never kept
        it.remove();
        $("nver").textContent = Number($("nver").textContent) - 1;
        toast(b.dataset.act === "ok" ? "Verified. Photo deleted." : "Rejected. Photo deleted.");
      } catch (e) { toast("Failed: " + (e.code || e.message)); b.disabled = false; }
    }));
  });
}

async function loadPublished() {
  const sel = $("pcol");
  sel.innerHTML = `<option value="">Choose a college…</option>` + colleges.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
  sel.onchange = async () => {
    const box = $("apub");
    if (!sel.value) { box.innerHTML = ""; return; }
    const snap = await getDocs(query(collection(db, "reviews"), where("college", "==", sel.value), where("status", "==", "approved")));
    box.innerHTML = snap.size ? snap.docs.map((d) => `<div class="adm-item" data-id="${esc(d.id)}">
        <div>${stars(d.data().overall)} ${d.data().verified ? "<span class='badge'>Verified</span>" : ""}</div>
        <p style="margin:0;white-space:pre-wrap">${esc(d.data().text)}</p>
        <div class="row"><button class="btn btn-sm btn-bad">Unpublish</button></div></div>`).join("") : `<p class="empty">No published reviews.</p>`;
    box.querySelectorAll(".adm-item").forEach((it) => (it.querySelector("button").onclick = async () => {
      await updateDoc(doc(db, "reviews", it.dataset.id), { status: "rejected" });
      await recompute(sel.value);
      it.remove();
      toast("Unpublished.");
    }));
  };
}

/** Pending events / feedback / questions: approve or reject. */
const QUEUES = {
  events: (r) => `<div><b>${esc(r.title)}</b> · ${esc(r.kind)} · ${esc(r.mode)}</div>
    <div class="meta">${esc(nameOf(r.college))} · ${esc(r.start)}${r.end && r.end !== r.start ? " to " + esc(r.end) : ""}${r.venue ? " · " + esc(r.venue) : ""}</div>
    <p style="margin:0;white-space:pre-wrap">${esc(r.desc)}</p>${r.link ? `<div class="meta">Link: <a href="${esc(r.link)}" target="_blank" rel="noopener">${esc(r.link)}</a></div>` : ""}`,
  feedback: (r) => `<div><b>${esc(nameOf(r.college))}</b> · <span class="tag">${esc(r.topic)}</span> · ${r.anon === false ? "Posting as <b>" + esc(r.name) + "</b>" : "Anonymous"}</div>
    <p style="margin:0;white-space:pre-wrap">${esc(r.text)}</p>`,
  reels: (r) => `<div><b>${esc(nameOf(r.college))}</b> · ${r.platform === "youtube" ? "YouTube" : "Instagram"} reel · ${r.anon === false ? "Posting as <b>" + esc(r.name) + "</b>" : "Anonymous"}</div>
    ${r.caption ? `<div>${esc(r.caption)}</div>` : ""}
    <div><a class="btn btn-sm btn-ghost" target="_blank" rel="noopener" href="${r.platform === "youtube" ? "https://www.youtube.com/shorts/" + esc(r.vid) : "https://www.instagram.com/reel/" + esc(r.vid) + "/"}">▶ Watch before approving</a></div>`,
  photos: (r) => `<div><b>${esc(nameOf(r.college))}</b>${r.caption ? " · " + esc(r.caption) : ""}</div>
    <img src="${esc(r.thumb)}" alt="" style="max-width:240px;border-radius:10px;display:block">`,
  clubs: (r) => `<div><b>${esc(r.name)}</b> · ${esc(r.kind)} · ${esc(nameOf(r.college))}</div>
    ${r.desc ? `<p style="margin:0">${esc(r.desc)}</p>` : ""}${r.link ? `<div><a href="${esc(r.link)}" target="_blank" rel="noopener">${esc(r.link)}</a></div>` : ""}`,
  placements: (r) => `<div><b>${esc(r.company)}</b> · ${r.year} · ${esc(nameOf(r.college))}</div>
    <div class="meta">${r.role ? esc(r.role) : "Role not given"}${r.ctc ? " · ₹" + r.ctc + " LPA" : ""}${r.offers ? " · " + r.offers + " hired" : ""}</div>`,
  mentors: (r) => `<div><b>${esc(r.name)}</b> · ${esc(r.branch)} · ${r.year || ""} · ${esc(nameOf(r.college))}</div>
    <p style="margin:0">Can help with: ${esc(r.topics)}</p>${r.link ? `<div><a href="${esc(r.link)}" target="_blank" rel="noopener">${esc(r.link)}</a></div>` : ""}`,
  questions: (r) => `<div><b>${esc(nameOf(r.college))}</b> · ${r.anon === false ? "Asked by <b>" + esc(r.name) + "</b>" : "Anonymous"}</div>
    <p style="margin:0;white-space:pre-wrap">${esc(r.text)}</p>`,
};
async function loadQueue(kind) {
  const box = $("q-" + kind), cnt = $("n-" + kind);
  box.innerHTML = `<p class="meta">Loading…</p>`;
  const snap = await getDocs(query(collection(db, kind), where("status", "==", "pending")));
  cnt.textContent = snap.size;
  if (!snap.size) { box.innerHTML = `<p class="empty">Nothing waiting.</p>`; return; }
  box.innerHTML = snap.docs.map((d) => `<div class="adm-item" data-id="${esc(d.id)}">${QUEUES[kind](d.data())}
    <div class="row"><button class="btn btn-sm" data-act="approved">Approve</button><button class="btn btn-sm btn-bad" data-act="rejected">Reject</button></div></div>`).join("");
  box.querySelectorAll(".adm-item").forEach((it) => it.querySelectorAll("button").forEach((b) => (b.onclick = async () => {
    b.disabled = true;
    try {
      await updateDoc(doc(db, kind, it.dataset.id), { status: b.dataset.act, reviewed: serverTimestamp() });
      it.remove(); cnt.textContent = Number(cnt.textContent) - 1;
      toast(b.dataset.act === "approved" ? "Published." : "Rejected.");
    } catch (e) { toast("Failed: " + (e.code || e.message)); b.disabled = false; }
  })));
}

/* ── KTUNotes app: shared notes + note requests ───────────────── */
async function loadContributions() {
  const box = $("q-contrib"), cnt = $("n-contrib");
  box.innerHTML = `<p class="meta">Loading…</p>`;
  const snap = await getDocs(query(collection(db, "contributions"), where("status", "==", "pending")));
  cnt.textContent = snap.size;
  if (!snap.size) { box.innerHTML = `<p class="empty">Nothing waiting.</p>`; return; }
  const reqs = {};
  for (const d of snap.docs) {
    const rid = d.data().requestId;
    if (rid && !(rid in reqs)) { const r = await getDoc(doc(db, "noteRequests", rid)).catch(() => null); reqs[rid] = r && r.exists() ? r.data() : null; }
  }
  box.innerHTML = snap.docs.map((d) => {
    const c = d.data(), r = reqs[c.requestId] || {};
    return `<div class="adm-item" data-id="${esc(d.id)}" data-req="${esc(c.requestId)}">
      <div><b>${esc(r.subject || "(deleted request)")}</b> · ${esc(r.module || "")} · ${esc([r.scheme, r.sem, r.branch].filter(Boolean).join(" "))}</div>
      <div class="meta">${c.kind === "upload" ? "📄 PDF sent through the app's Upload — publish it in WordPress (Uploads), then approve here" : "🔗 Shared link"} · by ${c.anon === false ? esc(c.name) : "Anonymous"}</div>
      ${c.link ? `<div><a href="${esc(c.link)}" target="_blank" rel="noopener">${esc(c.link)}</a></div>` : ""}
      ${c.note ? `<p style="margin:0">${esc(c.note)}</p>` : ""}
      <div class="row"><button class="btn btn-sm" data-act="approved">Approve${c.kind === "link" ? " & show link" : ""}</button><button class="btn btn-sm btn-bad" data-act="rejected">Reject</button></div></div>`;
  }).join("");
  box.querySelectorAll(".adm-item").forEach((it) => it.querySelectorAll("button").forEach((b) => (b.onclick = async () => {
    b.disabled = true;
    try {
      await updateDoc(doc(db, "contributions", it.dataset.id), { status: b.dataset.act, reviewed: serverTimestamp() });
      if (b.dataset.act === "approved" && it.dataset.req) await updateDoc(doc(db, "noteRequests", it.dataset.req), { status: "fulfilled" }).catch(() => {});
      it.remove(); cnt.textContent = Number(cnt.textContent) - 1;
      toast(b.dataset.act === "approved" ? "Approved. The request is marked as shared." : "Rejected.");
    } catch (e) { toast("Failed: " + (e.code || e.message)); b.disabled = false; }
  })));
}

async function loadRequests() {
  const box = $("q-requests");
  box.innerHTML = `<p class="meta">Loading…</p>`;
  const snap = await getDocs(collection(db, "noteRequests"));
  const rows = snap.docs.map((d) => ({ id: d.id, ...d.data() })).filter((r) => r.status !== "fulfilled")
    .sort((a, b) => (b.voters || []).length - (a.voters || []).length).slice(0, 60);
  $("n-requests").textContent = rows.length;
  if (!rows.length) { box.innerHTML = `<p class="empty">No open requests.</p>`; return; }
  box.innerHTML = rows.map((r) => `<div class="adm-item" data-id="${esc(r.id)}">
      <div><b>${esc(r.subject)}</b>${r.code ? " (" + esc(r.code) + ")" : ""} · <span class="tag">${esc(r.module)}</span> · ${esc(r.scheme)} ${esc(r.sem)} ${esc(r.branch)}</div>
      <div class="meta">👍 ${(r.voters || []).length} student${(r.voters || []).length === 1 ? "" : "s"} need this · by ${r.anon === false ? esc(r.name) : "Anonymous"}</div>
      ${r.details ? `<p style="margin:0">${esc(r.details)}</p>` : ""}
      <div class="row"><button class="btn btn-sm" data-act="done">Notes added — mark shared</button><button class="btn btn-sm btn-bad" data-act="del">Delete (spam)</button></div></div>`).join("");
  box.querySelectorAll(".adm-item").forEach((it) => it.querySelectorAll("button").forEach((b) => (b.onclick = async () => {
    b.disabled = true;
    try {
      if (b.dataset.act === "done") await updateDoc(doc(db, "noteRequests", it.dataset.id), { status: "fulfilled" });
      else { if (!confirm("Delete this request?")) { b.disabled = false; return; } await deleteDoc(doc(db, "noteRequests", it.dataset.id)); }
      it.remove();
      toast(b.dataset.act === "done" ? "Marked as shared." : "Deleted.");
    } catch (e) { toast("Failed: " + (e.code || e.message)); b.disabled = false; }
  })));
}

onUser((u) => {
  if (!u) {
    $("agate").innerHTML = `<p>Admins only.</p><button class="btn" id="asign">Sign in with Google</button>`;
    $("asign").onclick = () => signIn().catch(() => {});
    $("apanel").classList.add("hide");
    return;
  }
  if (!isAdmin(u)) { $("agate").innerHTML = `<p>This page is for KTUNotes admins only.</p>`; $("apanel").classList.add("hide"); return; }
  $("agate").innerHTML = "";
  $("apanel").classList.remove("hide");
  loadReviews().catch((e) => ($("areviews").innerHTML = `<p class="empty">Error: ${esc(e.code || e.message)}</p>`));
  loadVerifications().catch((e) => ($("aver").innerHTML = `<p class="empty">Error: ${esc(e.code || e.message)}</p>`));
  loadPublished();
  loadContributions().catch((e) => ($("q-contrib").innerHTML = `<p class="empty">Error: ${esc(e.code || e.message)}</p>`));
  loadRequests().catch((e) => ($("q-requests").innerHTML = `<p class="empty">Error: ${esc(e.code || e.message)}</p>`));
  for (const k of Object.keys(QUEUES)) loadQueue(k).catch((e) => ($("q-" + k).innerHTML = `<p class="empty">Error: ${esc(e.code || e.message)}</p>`));
});
