import axios from "axios";

let memToken = null;

export const tokenStore = {
  get() {
    try {
      return localStorage.getItem("pr_token") || memToken;
    } catch (e) {
      return memToken;
    }
  },
  set(t) {
    memToken = t;
    try {
      if (t) localStorage.setItem("pr_token", t);
      else localStorage.removeItem("pr_token");
    } catch (e) {
      // storage blocked (e.g. embedded preview) - keep in memory
    }
  },
};

export const api = axios.create({
  baseURL: `${process.env.REACT_APP_BACKEND_URL}/api`,
  withCredentials: true,
});

api.interceptors.request.use((config) => {
  const t = tokenStore.get();
  if (t) config.headers.Authorization = `Bearer ${t}`;
  return config;
});

export function errMsg(e) {
  const d = e?.response?.data?.detail;
  if (d == null) return e?.message || "Something went wrong. Please try again.";
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => (x && x.msg) || JSON.stringify(x)).join(" ");
  if (d && typeof d.msg === "string") return d.msg;
  return String(d);
}

export const fmt = (v, d = 2) =>
  v === null || v === undefined || Number.isNaN(v) ? "—" : Number(v).toLocaleString("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });

export const fmtInt = (v) => (v === null || v === undefined ? "—" : Number(v).toLocaleString("en-AU"));

export const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

export const INTEGRATORS = { baiada: "Baiada", inghams: "Inghams", other: "Other" };
