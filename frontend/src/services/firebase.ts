import { initializeApp, type FirebaseApp } from "firebase/app";
import {
  createUserWithEmailAndPassword,
  getAuth,
  onAuthStateChanged,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signOut,
  updateProfile,
  type Auth,
  type User,
} from "firebase/auth";

export type AppUser = {
  uid: string;
  email: string | null;
  displayName: string | null;
};

const DEV_STORAGE_KEY = "polearn.dev.session";
const isDevMode = (import.meta.env.VITE_AUTH_MODE as string | undefined) !== "firebase";

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY as string | undefined,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN as string | undefined,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID as string | undefined,
  appId: import.meta.env.VITE_FIREBASE_APP_ID as string | undefined,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET as string | undefined,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID as string | undefined,
};

let app: FirebaseApp | null = null;
let auth: Auth | null = null;

function hasFirebaseConfig(): boolean {
  return Boolean(firebaseConfig.apiKey && firebaseConfig.authDomain && firebaseConfig.projectId && firebaseConfig.appId);
}

function getFirebaseAuth(): Auth {
  if (!hasFirebaseConfig()) {
    throw new Error(
      "Firebase não configurado. Defina VITE_FIREBASE_* em frontend/.env ou use VITE_AUTH_MODE=dev.",
    );
  }
  if (!auth) {
    app = initializeApp(firebaseConfig);
    auth = getAuth(app);
  }
  return auth;
}

function base64UrlEncode(value: string): string {
  return btoa(unescape(encodeURIComponent(value))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function readDevSession(): AppUser | null {
  try {
    const raw = localStorage.getItem(DEV_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as AppUser;
    return parsed?.uid ? parsed : null;
  } catch {
    return null;
  }
}

function writeDevSession(user: AppUser | null): void {
  if (user) localStorage.setItem(DEV_STORAGE_KEY, JSON.stringify(user));
  else localStorage.removeItem(DEV_STORAGE_KEY);
  notifyAuthListeners();
}

const listeners = new Set<(user: AppUser | null) => void>();

function notifyAuthListeners(): void {
  const user = isDevMode ? readDevSession() : mapFirebaseUser(auth?.currentUser ?? null);
  listeners.forEach((listener) => listener(user));
}

function mapFirebaseUser(user: User | null): AppUser | null {
  if (!user) return null;
  return { uid: user.uid, email: user.email, displayName: user.displayName };
}

export function subscribeAuth(callback: (user: AppUser | null) => void): () => void {
  listeners.add(callback);
  if (isDevMode) {
    callback(readDevSession());
    return () => listeners.delete(callback);
  }
  let firebaseAuth: Auth;
  try {
    firebaseAuth = getFirebaseAuth();
  } catch {
    callback(null);
    return () => listeners.delete(callback);
  }
  return onAuthStateChanged(firebaseAuth, (user) => callback(mapFirebaseUser(user)));
}

export async function getCurrentUser(): Promise<AppUser | null> {
  if (isDevMode) return readDevSession();
  try {
    return mapFirebaseUser(getFirebaseAuth().currentUser);
  } catch {
    return null;
  }
}

export async function getIdToken(): Promise<string | null> {
  if (isDevMode) {
    const user = readDevSession();
    if (!user) return null;
    const payload = base64UrlEncode(
      JSON.stringify({ uid: user.uid, email: user.email, name: user.displayName }),
    );
    return `dev.${payload}`;
  }
  const current = getFirebaseAuth().currentUser;
  return current ? current.getIdToken() : null;
}

export function clearSession(): void {
  if (isDevMode) {
    writeDevSession(null);
    return;
  }
  try {
    void signOut(getFirebaseAuth());
  } catch {
    // ignorado
  }
}

function uidFromEmail(email: string): string {
  return `dev-${email.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}`;
}

function nameFromEmail(email: string): string {
  const local = email.split("@")[0] || "Estudante";
  return local
    .split(/[._-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export async function login(email: string, password: string): Promise<void> {
  if (isDevMode) {
    if (!email.includes("@") || password.length < 4) {
      throw new Error("Informe um e-mail válido e uma senha com pelo menos 4 caracteres.");
    }
    writeDevSession({ uid: uidFromEmail(email), email: email.trim().toLowerCase(), displayName: nameFromEmail(email) });
    return;
  }
  const credential = await signInWithEmailAndPassword(getFirebaseAuth(), email, password);
  notifyAuthListeners();
  if (!credential.user.displayName && credential.user.email) {
    // nome será preenchido pelo backend a partir do token
  }
}

export async function register(name: string, email: string, password: string): Promise<void> {
  if (isDevMode) {
    if (name.trim().length < 2) throw new Error("Informe seu nome.");
    if (!email.includes("@") || password.length < 6) {
      throw new Error("Informe um e-mail válido e uma senha com pelo menos 6 caracteres.");
    }
    writeDevSession({ uid: uidFromEmail(email), email: email.trim().toLowerCase(), displayName: name.trim() });
    return;
  }
  const credential = await createUserWithEmailAndPassword(getFirebaseAuth(), email, password);
  await updateProfile(credential.user, { displayName: name.trim() });
  notifyAuthListeners();
}

export async function resetPassword(email: string): Promise<void> {
  if (isDevMode) {
    if (!email.includes("@")) throw new Error("Informe um e-mail válido.");
    return;
  }
  await sendPasswordResetEmail(getFirebaseAuth(), email);
}

export async function logout(): Promise<void> {
  if (isDevMode) {
    writeDevSession(null);
    return;
  }
  await signOut(getFirebaseAuth());
  notifyAuthListeners();
}

export const authMode = isDevMode ? "dev" : "firebase";
