"use client";
import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

export default function LoginPage() {
  const { login } = useAuth();
  const { t } = useI18n();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErr(null); setLoading(true);
    try { await login(email, password); }
    catch (e: any) { setErr(e.message || t("common.error")); }
    finally { setLoading(false); }
  }

  return (
    <div className="max-w-md mx-auto">
      <div className="card p-8 space-y-6">
        <div>
          <h1 className="font-serif text-3xl text-ink">{t("auth.login.title")}</h1>
          <p className="mt-2 text-sm text-mute">{t("auth.login.sub")}</p>
        </div>
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label className="label">{t("auth.email")}</label>
            <input className="input" type="email" placeholder="you@company.com"
              value={email} onChange={e => setEmail(e.target.value)} required />
          </div>
          <div>
            <label className="label">{t("auth.password")}</label>
            <input className="input" type="password" placeholder="••••••••"
              value={password} onChange={e => setPassword(e.target.value)} required minLength={1} />
          </div>
          {err && <p className="text-sm text-red-600">{err}</p>}
          <button disabled={loading} className="btn-primary w-full justify-center">
            {loading ? "…" : t("auth.submit.login")}
          </button>
        </form>
        <div className="divider" />
        <p className="text-sm text-mute text-center">
          {t("auth.toSignup")}{" "}
          <Link href="/signup" className="text-brand hover:text-brand-dark font-medium">
            {t("auth.toSignupCta")}
          </Link>
        </p>
      </div>
    </div>
  );
}
