"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

type Dataset = { id: string; original_filename: string };
type Schedule = {
  id: string; name: string; cron: string; recipients: string[]; active: boolean;
  dataset_id: string; last_run_at: string | null; next_run_at: string | null;
};

export default function SchedulesPage() {
  const { me, loading } = useAuth();
  const { t, lang } = useI18n();
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [form, setForm] = useState({ dataset_id: "", name: "", cron: "0 8 * * MON", recipients: "" });
  const [err, setErr] = useState<string | null>(null);

  async function refresh() {
    const [s, d] = await Promise.all([api<Schedule[]>("/schedules"), api<Dataset[]>("/datasets")]);
    setSchedules(s); setDatasets(d);
    if (!form.dataset_id && d[0]) setForm(f => ({ ...f, dataset_id: d[0].id }));
  }
  useEffect(() => { if (me) refresh().catch(e => setErr(e.message)); }, [me]);

  async function onCreate(e: any) {
    e.preventDefault();
    setErr(null);
    try {
      await api<Schedule>("/schedules", {
        method: "POST",
        body: JSON.stringify({
          dataset_id: form.dataset_id,
          name: form.name,
          cron: form.cron,
          recipients: form.recipients.split(",").map(s => s.trim()).filter(Boolean),
        }),
      });
      setForm(f => ({ ...f, name: "", recipients: "" }));
      await refresh();
    } catch (e: any) { setErr(e.message); }
  }

  async function onDelete(id: string) {
    if (!confirm(t("schedules.confirmDelete"))) return;
    await api(`/schedules/${id}`, { method: "DELETE" });
    await refresh();
  }

  async function onToggle(s: Schedule) {
    await api(`/schedules/${s.id}`, { method: "PATCH", body: JSON.stringify({ active: !s.active }) });
    await refresh();
  }

  if (loading) return <p className="text-mute">{t("common.loading")}</p>;
  if (!me) return (
    <p className="text-mute">
      {t("common.signInPrompt")}{" "}
      <Link href="/login" className="text-brand hover:text-brand-dark font-medium">{t("common.signIn")}</Link>
    </p>
  );

  const locale = lang === "fr" ? "fr-FR" : "en-US";

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-serif text-4xl text-ink tracking-tightest">{t("schedules.title")}</h1>
        <p className="mt-2 text-mute max-w-2xl">{t("schedules.subtitle")}</p>
      </header>

      <form onSubmit={onCreate} className="card p-6 grid md:grid-cols-2 gap-5">
        <div className="md:col-span-2">
          <label className="label">{t("schedules.dataset")}</label>
          <select className="input" value={form.dataset_id}
            onChange={e => setForm(f => ({ ...f, dataset_id: e.target.value }))} required>
            <option value="">{t("schedules.datasetPick")}</option>
            {datasets.map(d => <option key={d.id} value={d.id}>{d.original_filename}</option>)}
          </select>
        </div>
        <div>
          <label className="label">{t("schedules.name")}</label>
          <input className="input"
            value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required />
        </div>
        <div>
          <label className="label">{t("schedules.cron")}</label>
          <input className="input font-mono text-sm"
            value={form.cron} onChange={e => setForm(f => ({ ...f, cron: e.target.value }))} required />
          <p className="mt-1 text-xs text-mute">{t("schedules.cronHint")}</p>
        </div>
        <div className="md:col-span-2">
          <label className="label">{t("schedules.recipients")}</label>
          <input className="input" placeholder="alice@co.com, bob@co.com"
            value={form.recipients} onChange={e => setForm(f => ({ ...f, recipients: e.target.value }))} required />
          <p className="mt-1 text-xs text-mute">{t("schedules.recipientsHint")}</p>
        </div>
        <div className="md:col-span-2">
          <button className="btn-primary w-full justify-center">{t("schedules.create")}</button>
        </div>
      </form>

      {err && <p className="text-red-600 text-sm">{err}</p>}

      <div className="card overflow-hidden">
        <ul className="divide-y divide-line">
          {schedules.map(s => (
            <li key={s.id} className="px-6 py-4 flex items-center justify-between text-sm gap-4 flex-wrap">
              <div className="min-w-0">
                <p className="font-medium text-ink">{s.name}</p>
                <p className="text-mute mt-0.5">
                  <code className="font-mono text-xs bg-brand-tint px-1.5 py-0.5 rounded text-brand-dark">{s.cron}</code>
                  <span className="mx-2">·</span>
                  <span className="break-all">{s.recipients.join(", ")}</span>
                </p>
                {s.next_run_at && <p className="text-xs text-mute mt-1">{t("schedules.next")}: {new Date(s.next_run_at).toLocaleString(locale)}</p>}
              </div>
              <div className="flex items-center gap-3">
                <button onClick={() => onToggle(s)}
                  className={`text-[11px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full transition ${s.active ? "bg-brand text-white hover:bg-brand-dark" : "bg-line text-mute hover:bg-slate-200"}`}>
                  {s.active ? t("schedules.active") : t("schedules.paused")}
                </button>
                <button onClick={() => onDelete(s.id)} className="text-red-600 hover:text-red-800 text-sm font-medium">{t("schedules.delete")}</button>
              </div>
            </li>
          ))}
          {schedules.length === 0 && <li className="px-6 py-10 text-center text-mute">{t("schedules.empty")}</li>}
        </ul>
      </div>
    </div>
  );
}
