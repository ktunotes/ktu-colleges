// Firebase web app settings for the ktunotes-app project.
// From Firebase console → Project settings → Your apps → Web app (KTUNotes Colleges).
// These values are public by design; access is controlled by Firestore rules.
export const firebaseConfig = {
  apiKey: "AIzaSyB4srILtBpdl1MKU4uclCz7GfysUhf-uAM",
  authDomain: "ktunotes-app.firebaseapp.com",
  projectId: "ktunotes-app",
  storageBucket: "ktunotes-app.firebasestorage.app",
  messagingSenderId: "560733629147",
  appId: "1:560733629147:web:22bb9ca9622b17ad2cbafe",
};

// Google accounts that can open /admin/ (must match firestore.rules).
export const ADMINS = ["ktunotes.in@gmail.com", "athulps.in@gmail.com"];
