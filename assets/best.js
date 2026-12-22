// Best-of pages: add student ratings next to each ranked college.
import { db, esc } from "./app.js";
import { doc, getDoc } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
try {
  const s = await getDoc(doc(db, "meta", "stats"));
  const stats = s.exists() ? s.data().colleges || {} : {};
  document.querySelectorAll(".rk[data-id]").forEach((a) => {
    const st = stats[a.dataset.id];
    if (!st || !st.n) return;
    const small = a.querySelector(".rk-main small");
    if (small) small.insertAdjacentHTML("beforeend", ` · <span class="rk-rate">★ ${esc(st.avg.toFixed(1))} (${st.n})</span>`);
  });
} catch (e) {}
