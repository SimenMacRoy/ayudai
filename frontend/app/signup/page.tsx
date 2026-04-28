"use client";
import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

export default function SignupPage() {
  const { signup } = useAuth();
  const { t } = useI18n();
  const [form, setForm] = useState({ full_name: "", organization_name: "", email: "", password: "" });
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function on(field: keyof typeof form) {
    return (e: any) => setForm(s => ({ ...s, [field]: e.target.value }));
  }

  async function onSubmit(e: any) {
    e.preventDefault();
    setErr(null); setLoading(true);
    try { await signup(form); }
    catch (e: any) { setErr(e.message || t("common.error")); }
    finally { setLoading(false); }
  }

  return (
    <div className="max-w-md mx-auto">
      <div className="card p-8 space-y-6">
        <div>
          <h1 className="font-serif text-3xl text-ink">{t("auth.signup.title")}</h1>
          <p className="mt-2 text-sm text-mute">{t("auth.signup.sub")}</p>
        </div>
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label className="label">{t("auth.fullName")}</label>
            <input className="input" value={form.full_name} onChange={on("full_name")} required />
          </div>
          <div>
            <label className="label">{t("auth.orgName")}</label>
            <input className="input" value={form.organization_name} onChange={on("organization_name")} required />
          </div>
          <div>
            <label className="label">{t("auth.email")}</label>
            <input className="input" type="email" placeholder="you@company.com" value={form.email} onChange={on("email")} required />
          </div>
          <div>
            <label className="label">{t("auth.password")}</label>
            <input className="input" type="password" placeholder="••••••••" value={form.password} onChange={on("password")} required minLength={8} />
          </div>
          {err && <p className="text-sm text-red-600">{err}</p>}
          <button disabled={loading} className="btn-primary w-full justify-center">
            {loading ? "…" : t("auth.submit.signup")}
          </button>
        </form>
        <div className="divider" />
        <p className="text-sm text-mute text-center">
          {t("auth.toLogin")}{" "}
          <Link href="/login" className="text-brand hover:text-brand-dark font-medium">
            {t("auth.toLoginCta")}
          </Link>
        </p>
      </div>
    </div>
  );
}
