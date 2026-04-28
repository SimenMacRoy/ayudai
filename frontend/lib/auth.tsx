"use client";
import { createContext, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, tokenStore } from "./api";

type Me = {
  user: { id: string; email: string; full_name: string; role: string; organization_id: string };
  organization: { id: string; name: string; slug: string };
};

type AuthCtx = {
  me: Me | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (p: { email: string; password: string; full_name: string; organization_name: string }) => Promise<void>;
  logout: () => void;
};

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    (async () => {
      if (!tokenStore.access) { setLoading(false); return; }
      try { setMe(await api<Me>("/auth/me")); } catch { tokenStore.clear(); }
      finally { setLoading(false); }
    })();
  }, []);

  async function login(email: string, password: string) {
    const t = await api<{ access_token: string; refresh_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    tokenStore.set(t.access_token, t.refresh_token);
    setMe(await api<Me>("/auth/me"));
    router.push("/dashboard");
  }

  async function signup(p: { email: string; password: string; full_name: string; organization_name: string }) {
    const t = await api<{ access_token: string; refresh_token: string }>("/auth/signup", {
      method: "POST",
      body: JSON.stringify(p),
    });
    tokenStore.set(t.access_token, t.refresh_token);
    setMe(await api<Me>("/auth/me"));
    router.push("/dashboard");
  }

  function logout() {
    tokenStore.clear();
    setMe(null);
    router.push("/login");
  }

  return <Ctx.Provider value={{ me, loading, login, signup, logout }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside provider");
  return v;
}
