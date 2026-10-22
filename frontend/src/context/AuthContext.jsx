import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, tokenStore } from "../lib/api";

const AuthCtx = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [bgUrl, setBgUrl] = useState(null);

  useEffect(() => {
    api.get("/auth/me").then((r) => setUser(r.data)).catch(() => setUser(false));
  }, []);

  const loadBg = useCallback(async (has) => {
    if (!has) {
      setBgUrl(null);
      return;
    }
    try {
      const r = await api.get(`/profile/background?t=${Date.now()}`, { responseType: "blob" });
      setBgUrl(URL.createObjectURL(r.data));
    } catch (e) {
      setBgUrl(null);
    }
  }, []);

  useEffect(() => {
    loadBg(user && user.has_background);
  }, [user, loadBg]);

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = (user && user.theme) || "navy";
    root.classList.toggle("dark", !!user && user.mode === "dark");
  }, [user]);

  useEffect(() => {
    return () => {
      if (bgUrl) URL.revokeObjectURL(bgUrl);
    };
  }, [bgUrl]);

  const login = (data) => {
    tokenStore.set(data.token);
    setUser(data.user);
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch (e) {
      // ignore
    }
    tokenStore.set(null);
    setUser(false);
  };

  return <AuthCtx.Provider value={{ user, setUser, login, logout, bgUrl }}>{children}</AuthCtx.Provider>;
};

export const useAuth = () => useContext(AuthCtx);
