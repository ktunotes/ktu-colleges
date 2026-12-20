# KTU Colleges (colleges.ktunotes.in)

Student ratings and reviews of all KTU-affiliated engineering colleges. Static
site for GitHub Pages; sign-in and data use the **ktunotes-app** Firebase project.

## Publish on GitHub Pages
1. Create a GitHub repository (e.g. `ktu-colleges`) and upload everything in this folder.
2. Repository → Settings → Pages → Source: **Deploy from a branch**, branch `main`, folder `/ (root)`.
3. Custom domain: `colleges.ktunotes.in` (the `CNAME` file already says this). Tick **Enforce HTTPS** once offered.
4. Cloudflare DNS for ktunotes.in → add record: **CNAME** `colleges` → `<your-github-username>.github.io`,
   Proxy status **DNS only** (grey cloud) so GitHub can issue the HTTPS certificate.

## Where the data lives (Firebase project ktunotes-app)
- Sign-in: Firebase Authentication (Google).
- `reviews` — one per student per college, id `<college>__<uid>`, published by admins.
- `meta/stats` — rating summary for every college (written when admins approve).
- `members` — verified-student status. `verifications` — ID photos waiting (deleted after checking).
- Rules: `firestore.rules` (already published; also contains the app-backup rule for `users`).

## Admin
Open `/admin/` signed in as ktunotes.in@gmail.com or athulps.in@gmail.com to approve
reviews and ID photos. Change admins in BOTH `assets/firebase-config.js` and `firestore.rules`.

## Editing colleges
Edit `data/colleges.json`, then run `python3 tools/build.py` and commit the output.
