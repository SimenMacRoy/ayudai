"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

type ReportItem = { id: string; title: string; status: string; created_at: string };

const STATUS_STYLE: Record<string, string> = {
  pending: "bg-line text-mute",
  running: "bg-brand-light text-brand-dark",
  completed: "bg-brand text-white",
  failed: "bg-red-100 text-red-800",
};

export default function ReportsPage() {
  const { me, loading } = useAuth();
  const { t, lang } = useI18n();
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!me) return;
    const tick = () => api<ReportItem[]>("/reports").then(setReports).catch(e => setErr(e.message));
    tick();
    const i = setInterval(tick, 5000);
    return () => clearInterval(i);
  }, [me]);

  if (loading) return <p className="text-mute">{t("common.loading")}</p>;
  if (!me) return (
    <p className="text-mute">
      {t("common.signInPrompt")}{" "}
      <Link href="/login" className="text-brand hover:text-brand-dark font-medium">{t("common.signIn")}</Link>
    </p>
  );

  const locale = lang === "fr" ? "fr-FR" : "en-US";
  const statusLabel = (s: string) =>
    s === "pending" ? t("reports.status.pending")
    : s === "running" ? t("reports.status.running")
    : s === "completed" ? t("reports.status.completed")
    : s === "failed" ? t("reports.status.failed")
    : s;

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-serif text-4xl text-ink tracking-tightest">{t("reports.title")}</h1>
        <p className="mt-2 text-mute">{t("reports.subtitle")}</p>
      </header>
      {err && <p className="text-red-600 text-sm">{err}</p>}
      <div className="card overflow-hidden">
        <ul className="divide-y divide-line">
          {reports.map(r => (
            <li key={r.id} className="px-6 py-4 flex items-center justify-between hover:bg-brand-tint/40 transition">
              <Link href={`/reports/${r.id}`} className="text-ink hover:text-brand font-medium">{r.title}</Link>
              <div className="flex items-center gap-4">
                <span className={`text-[11px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full ${STATUS_STYLE[r.status] || "bg-line text-mute"}`}>
                  {statusLabel(r.status)}
                </span>
                <span className="text-xs text-mute whitespace-nowrap">{new Date(r.created_at).toLocaleString(locale)}</span>
              </div>
            </li>
          ))}
          {reports.length === 0 && <li className="px-6 py-10 text-center text-mute">{t("reports.empty")}</li>}
        </ul>
      </div>
    </div>
  );
}
