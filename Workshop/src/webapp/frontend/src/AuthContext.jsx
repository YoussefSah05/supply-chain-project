import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { ROLE_DETAILS } from "./utils/roles.js";

const AuthContext = createContext({
  user: null,
  users: [],
  loading: true,
  signIn: () => {},
  signOut: () => {},
  addUser: () => {},
  updateUser: () => {},
  removeUser: () => {},
  getIdentity: () => null,
});

const STORAGE_KEYS = {
  currentUser: "sc_current_user",
  users: "sc_users",
};

const DEFAULT_PASSWORD = "supplychain2026";
const DEFAULT_PASSWORD_VERSION = "2026-02";

const DEFAULT_USERS = [
  { id: "user-admin", name: "Alex Admin", email: "admin@supplychain.io", role: "admin" },
  { id: "user-manager", name: "Maya Manager", email: "manager@supplychain.io", role: "manager" },
  { id: "user-employee", name: "Eli Employee", email: "employee@supplychain.io", role: "employee" },
  { id: "user-intern", name: "Ivy Intern", email: "intern@supplychain.io", role: "intern" },
  { id: "user-visitor", name: "Victor Visitor", email: "visitor@supplychain.io", role: "visitor" },
];

function bufferToBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  bytes.forEach((b) => {
    binary += String.fromCharCode(b);
  });
  return btoa(binary);
}

function base64ToBuffer(base64) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

async function hashPassword(password, saltBase64) {
  if (!crypto?.subtle) {
    return { hash: password, salt: "plain" };
  }

  const encoder = new TextEncoder();
  const salt = saltBase64 ? base64ToBuffer(saltBase64) : crypto.getRandomValues(new Uint8Array(16));
  const keyMaterial = await crypto.subtle.importKey("raw", encoder.encode(password), "PBKDF2", false, [
    "deriveBits",
  ]);
  const derivedBits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", salt, iterations: 100000, hash: "SHA-256" },
    keyMaterial,
    256
  );

  return {
    hash: bufferToBase64(derivedBits),
    salt: bufferToBase64(salt),
  };
}

async function ensurePasswordHashes(users) {
  const updated = [];
  for (const profile of users) {
    const isDefault = DEFAULT_USERS.some((u) => u.id === profile.id);
    const needsDefaultUpdate =
      isDefault && profile.passwordVersion !== DEFAULT_PASSWORD_VERSION;
    if (profile.passwordHash && !needsDefaultUpdate) {
      updated.push(profile);
      continue;
    }
    const { hash, salt } = await hashPassword(DEFAULT_PASSWORD);
    updated.push({
      ...profile,
      passwordHash: hash,
      passwordSalt: salt,
      passwordVersion: isDefault ? DEFAULT_PASSWORD_VERSION : profile.passwordVersion,
    });
  }
  return updated;
}

function loadCurrentUser(users) {
  const raw = sessionStorage.getItem(STORAGE_KEYS.currentUser);
  if (!raw) return null;

  try {
    const parsed = JSON.parse(raw);
    if (!parsed?.id) return null;
    return users.find((u) => u.id === parsed.id) ?? null;
  } catch (error) {
    console.warn("Failed to parse current user", error);
    return null;
  }
}

function createId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `user-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
}

export function AuthProvider({ children }) {
  const [users, setUsers] = useState([]);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // initial load
  useEffect(() => {
    let active = true;
    (async () => {
      const raw = localStorage.getItem(STORAGE_KEYS.users);
      let parsedUsers = DEFAULT_USERS;

      if (raw) {
        try {
          const parsed = JSON.parse(raw);
          if (Array.isArray(parsed) && parsed.length) parsedUsers = parsed;
        } catch (error) {
          console.warn("Failed to parse users from storage", error);
        }
      }

      parsedUsers = await ensurePasswordHashes(parsedUsers);

      if (!active) return;
      localStorage.setItem(STORAGE_KEYS.users, JSON.stringify(parsedUsers));
      setUsers(parsedUsers);
      // Ensure older persisted logins are cleared between sessions.
      localStorage.removeItem(STORAGE_KEYS.currentUser);
      setUser(loadCurrentUser(parsedUsers));
      setLoading(false);
    })();

    return () => {
      active = false;
    };
  }, []);

  // persist users + current user
  useEffect(() => {
    if (!users.length) return;
    localStorage.setItem(STORAGE_KEYS.users, JSON.stringify(users));

    if (user) {
      sessionStorage.setItem(STORAGE_KEYS.currentUser, JSON.stringify(user));
    } else {
      sessionStorage.removeItem(STORAGE_KEYS.currentUser);
    }
  }, [users, user]);

  // if the current user was deleted, log out
  useEffect(() => {
    if (!user) return;
    const exists = users.some((u) => u.id === user.id);
    if (!exists) {
      setUser(null);
      sessionStorage.removeItem(STORAGE_KEYS.currentUser);
    }
  }, [users, user]);

  const signIn = async (email, password) => {
    const found = users.find((u) => u.email.toLowerCase() === email.toLowerCase()) ?? null;
    if (!found) return { ok: false, error: "No account found for that email." };

    const { hash } = await hashPassword(password, found.passwordSalt);
    if (hash !== found.passwordHash) return { ok: false, error: "Incorrect password." };

    setUser(found);
    // localStorage will be updated by the effect
    return { ok: true };
  };

  const signOut = () => {
    setUser(null);
    // localStorage will be updated by the effect
  };

  const addUser = async (payload) => {
    const { hash, salt } = await hashPassword(payload.password);
    const next = {
      id: createId(),
      name: payload.name.trim(),
      email: payload.email.trim(),
      role: payload.role,
      passwordHash: hash,
      passwordSalt: salt,
    };
    setUsers((prev) => [next, ...prev]);
    return next;
  };

  const updateUser = async (id, updates) => {
    const { password, ...rest } = updates;
    let passwordHash = updates.passwordHash;
    let passwordSalt = updates.passwordSalt;

    if (password) {
      const next = await hashPassword(password);
      passwordHash = next.hash;
      passwordSalt = next.salt;
    }

    setUsers((prev) =>
      prev.map((u) => {
        if (u.id !== id) return u;
        return {
          ...u,
          ...rest,
          passwordHash: passwordHash ?? u.passwordHash,
          passwordSalt: passwordSalt ?? u.passwordSalt,
        };
      })
    );

    if (user?.id === id) {
      setUser((prevUser) => (prevUser ? { ...prevUser, ...rest } : prevUser));
    }
  };

  const removeUser = (id) => {
    setUsers((prev) => prev.filter((u) => u.id !== id));
  };

  const getIdentity = () => {
    if (!user) return null;
    return { id: user.id, email: user.email, role: user.role, name: user.name };
  };

  const value = useMemo(
    () => ({
      user,
      users,
      loading,
      signIn,
      signOut,
      addUser,
      updateUser,
      removeUser,
      getIdentity,
      roleDetails: ROLE_DETAILS,
    }),
    [user, users, loading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
