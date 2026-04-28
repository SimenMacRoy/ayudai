"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

type Dataset = {
  id: string;
  original_filename: string;
  schema_json?: { columns?: { name: string; dtype?: string }[] } | null;
};

type Operator = "gt" | "gte" | "lt" | "lte" | "delta_gt" | "delta_lt" | "delta_abs_gt";
type Metric = "sum" | "mean" | "median" | "min" | "max" | "row_count" | "delta_pct";

type AlertRule = {
  id: string;
  dataset_id: string;
  name: string;
  column: string;
  metric: Metric;
  operator: Operator;
  threshold: number;
  recipients: string[];
  active: boolean;
  last_triggered_at: string | null;
  created_at: string;
};

const METRICS: Metric[] = ["sum", "mean", "median", "min", "max", "row_count", "delta_pct"];
const OPERATORS: Operator[] = ["gt", "gte", "lt", "lte", "delta_gt", "delta_lt", "delta_abs_gt"];

export default function AlertsPage() {
  const { me, loading } = useAuth();
  const { t, lang } = useI18n();
  const [rules, setRules] = useState<AlertRule[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [form, setForm] = useState({
    dataset_id: "",
    name: "",
    column: "",
    metric: "sum" as Metric,
    operator: "gt" as Operator,
    threshold: "",
    recipients: "",
  });
  const [err, setErr] = useState<string | null>(null);

  async function refresh() {
    const [r, d] = await Promise.all([api<AlertRule[]>("/alerts"), api<Dataset[]>("/datasets")]);
    setRules(r);
    setDatasets(d);
    if (!form.dataset_id && d[0]) setForm(f => ({ ...f, dataset_id: d[0].id }));
  }
  useEffect(() => { if (me) refresh().catch(e => setErr(e.message)); }, [me]);

  const datasetById = useMemo(() => {
    const m = new Map<string, Dataset>();
    datasets.forEach(d => m.set(d.id, d));
    return m;
  }, [datasets]);

  const columnsForSelected = useMemo(() => {
    const ds = datasetById.get(form.dataset_id);
    return ds?.schema_json?.columns ?? [];
  }, [form.dataset_id, datasetById]);

  async function onCreate(e: any) {
    e.preventDefault();
    setErr(null);
    try {
      await api<AlertRule>("/alerts", {
        method: "POST",
        body: JSON.stringify({
          dataset_id: form.dataset_id,
          name: form.name,
          column: form.column,
          metric: form.metric,
          operator: form.operator,
          threshold: Number(form.threshold),
          recipients: form.recipients.split(",").map(s => s.trim()).filter(Boolean),
          active: true,
        }),
      });
      setForm(f => ({ ...f, name: "", column: "", threshold: "", recipients: "" }));
      await refresh();
    } catch (e: any) { setErr(e.message); }
  }

  async function onDelete(id: string) {
    if (!confirm(t("alerts.confirmDelete"))) return;
    await api(`/alerts/${id}`, { method: "DELETE" });
    await refresh();
  }
  async function onToggle(r: AlertRule) {
    await api(`/alerts/${r.id}`, { method: "PATCH", body: JSON.stringify({ active: !r.active }) });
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
  const isDelta = form.metric === "delta_pct" || form.operator.startsWith("delta");

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-serif text-4xl text-ink tracking-tightest">{t("alerts.title")}</h1>
        <p className="mt-2 text-mute max-w-2xl">{t("alerts.subtitle")}</p>
      </header>

      <form onSubmit={onCreate} className="card p-6 grid md:grid-cols-2 gap-5">
        <div className="md:col-span-2">
          <label className="label">{t("alerts.dataset")}</label>
          <select className="input" value={form.dataset_id}
            onChange={e => setForm(f => ({ ...f, dataset_id: e.target.value, column: "" }))} required>
            <option value="">{t("alerts.datasetPick")}</option>
            {datasets.map(d => <option key={d.id} value={d.id}>{d.original_filename}</option>)}
          </select>
        </div>

        <div>
          <label className="label">{t("alerts.name")}</label>
          <input className="input" value={form.name}
            onChange={e => setForm(f => ({ ...f, name: e.target.value }))} required />
        </div>

        <div>
          <label className="label">{t("alerts.column")}</label>
          {columnsForSelected.length > 0 ? (
            <select className="input" value={form.column}
              onChange={e => setForm(f => ({ ...f, column: e.target.value }))} required={form.metric !== "row_count"}>
              <option value="">—</option>
              {columnsForSelected.map(c => <option key={c.name} value={c.name}>{c.name}</option>)}
            </select>
          ) : (
            <input className="input" value={form.column}
              onChange={e => setForm(f => ({ ...f, column: e.target.value }))}
              required={form.metric !== "row_count"} />
          )}
        </div>

        <div>
          <label className="label">{t("alerts.metric")}</label>
          <select className="input" value={form.metric}
            onChange={e => setForm(f => ({ ...f, metric: e.target.value as Metric }))}>
            {METRICS.map(m => <option key={m} value={m}>{t(`alerts.metric.${m}` as any)}</option>)}
          </select>
        </div>

        <div>
          <label className="label">{t("alerts.operator")}</label>
          <select className="input" value={form.operator}
            onChange={e => setForm(f => ({ ...f, operator: e.target.value as Operator }))}>
            {OPERATORS.map(o => <option key={o} value={o}>{t(`alerts.op.${o}` as any)}</option>)}
          </select>
        </div>

        <div>
          <label className="label">{t("alerts.threshold")}{isDelta ? " (%)" : ""}</label>
          <input className="input" type="number" step="any"
            value={form.threshold}
            onChange={e => setForm(f => ({ ...f, threshold: e.target.value }))} required />
        </div>

        <div className="md:col-span-2">
          <label className="label">{t("alerts.recipients")}</label>
          <input className="input" placeholder="alice@co.com, bob@co.com"
            value={form.recipients} onChange={e => setForm(f => ({ ...f, recipients: e.target.value }))} required />
          <p className="mt-1 text-xs text-mute">{t("alerts.recipientsHint")}</p>
        </div>

        <div className="md:col-span-2">
          <button className="btn-primary w-full justify-center">{t("alerts.create")}</button>
        </div>
      </form>

      {err && <p className="text-red-600 text-sm">{err}</p>}

      <div className="card overflow-hidden">
        <ul className="divide-y divide-line">
          {rules.map(r => {
            const ds = datasetById.get(r.dataset_id);
            const isDeltaRule = r.metric === "delta_pct" || r.operator.startsWith("delta");
            return (
              <li key={r.id} className="px-6 py-4 flex items-center justify-between text-sm gap-4 flex-wrap">
                <div className="min-w-0">
                  <p className="font-medium text-ink">{r.name}</p>
                  <p className="text-mute mt-0.5">
                    <code className="font-mono text-xs bg-brand-tint px-1.5 py-0.5 rounded text-brand-dark">
                      {t(`alerts.metric.${r.metric}` as any)}({r.column || "*"}) {t(`alerts.op.${r.operator}` as any)} {r.threshold}{isDeltaRule ? "%" : ""}
                    </code>
                    {ds && <><span className="mx-2">·</span><span>{ds.original_filename}</span></>}
                  </p>
                  <p className="text-xs text-mute mt-1">
                    {r.recipients.join(", ")}
                    <span className="mx-2">·</span>
                    {t("alerts.lastTriggered")}: {r.last_triggered_at ? new Date(r.last_triggered_at).toLocaleString(locale) : t("alerts.never")}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <button onClick={() => onToggle(r)}
                    className={`text-[11px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full transition ${r.active ? "bg-brand text-white hover:bg-brand-dark" : "bg-line text-mute hover:bg-slate-200"}`}>
                    {r.active ? t("alerts.active") : t("alerts.paused")}
                  </button>
                  <button onClick={() => onDelete(r.id)} className="text-red-600 hover:text-red-800 text-sm font-medium">{t("alerts.delete")}</button>
                </div>
              </li>
            );
          })}
          {rules.length === 0 && <li className="px-6 py-10 text-center text-mute">{t("alerts.empty")}</li>}
        </ul>
      </div>
    </div>
  );
}
