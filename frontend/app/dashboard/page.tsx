"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

type Dataset = { id: string; original_filename: string; row_count: number; column_count: number; created_at: string };
type ReportItem = { id: string; title: string; status: string; created_at: string };

export default function Dashboard() {
  const { me, loading } = useAuth();
  const { t } = useI18n();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!me) return;
    Promise.all([api<Dataset[]>("/datasets"), api<ReportItem[]>("/reports")])
      .then(([d, r]) => { setDatasets(d); setReports(r); })
      .catch(e => setErr(e.message));
  }, [me]);

  if (loading) return <p className="text-mute">{t("common.loading")}</p>;
  if (!me) return (
    <p className="text-mute">
      {t("common.signInPrompt")}{" "}
      <Link href="/login" className="text-brand hover:text-brand-dark font-medium">{t("common.signIn")}</Link>
    </p>
  );

  return (
    <div className="space-y-10">
      <header>
        <h1 className="font-serif text-4xl text-ink tracking-tightest">
          {t("dash.welcome")} <span className="text-brand">{me.user.full_name || me.user.email}</span>
        </h1>
        <p className="mt-2 text-mute">{me.organization.name}</p>
      </header>
      {err && <p className="text-red-600 text-sm">{err}</p>}

      <div className="grid md:grid-cols-2 gap-5">
        <section className="card p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="font-serif text-lg text-ink">{t("dash.recentDatasets")}</h2>
            <Link className="text-sm text-brand hover:text-brand-dark font-medium" href="/uploads">{t("dash.upload")} →</Link>
          </div>
          {datasets.length === 0 ? (
            <p className="text-mute text-sm">{t("dash.empty.datasets")}</p>
          ) : (
            <ul className="divide-y divide-line">
              {datasets.slice(0, 5).map(d => (
                <li key={d.id} className="py-3 text-sm flex justify-between items-center">
                  <span className="text-ink truncate">{d.original_filename}</span>
                  <span className="text-mute tabular-nums whitespace-nowrap pl-3">{d.row_count} {t("dash.rows")}</span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="font-serif text-lg text-ink">{t("dash.recentReports")}</h2>
            <Link className="text-sm text-brand hover:text-brand-dark font-medium" href="/reports">{t("dash.viewAll")} →</Link>
          </div>
          {reports.length === 0 ? (
            <p className="text-mute text-sm">{t("dash.empty.reports")}</p>
          ) : (
            <ul className="divide-y divide-line">
              {reports.slice(0, 5).map(r => (
                <li key={r.id} className="py-3 text-sm flex justify-between items-center">
                  <Link href={`/reports/${r.id}`} className="text-ink hover:text-brand truncate">{r.title}</Link>
                  <span className="text-mute uppercase text-xs tracking-wider whitespace-nowrap pl-3">{r.status}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
