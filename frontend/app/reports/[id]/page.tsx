"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api, API_BASE, tokenStore } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { ActionsBoard, type Action } from "@/components/ActionsBoard";
import { AskPanel } from "@/components/AskPanel";

type TriggeredAlert = {
  rule_name: string;
  column: string;
  metric: string;
  operator: string;
  operator_human: string;
  threshold: number;
  value: number;
};

type Report = {
  id: string;
  title: string;
  profile?: string;
  status: "pending" | "running" | "completed" | "failed";
  metrics_json: any;
  ai_summary_json: { headline?: string; key_points?: string[]; risks?: string[]; recommendations?: string[]; actions?: Action[]; triggered_alerts?: TriggeredAlert[] };
  pdf_path: string | null;
  error_message: string | null;
  created_at: string;
};

const STATUS_STYLE: Record<string, string> = {
  pending: "bg-line text-mute",
  running: "bg-brand-light text-brand-dark",
  completed: "bg-brand text-white",
  failed: "bg-red-100 text-red-800",
};

export default function ReportDetail() {
  const params = useParams<{ id: string }>();
  const { t, lang } = useI18n();
  const [report, setReport] = useState<Report | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!params?.id) return;
    const tick = () => api<Report>(`/reports/${params.id}`).then(r => {
      setReport(r);
      if (r.status === "completed" || r.status === "failed") return false;
      return true;
    }).catch(e => { setErr(e.message); return false; });

    let stop = false;
    const loop = async () => {
      while (!stop) {
        const cont = await tick();
        if (!cont) break;
        await new Promise(r => setTimeout(r, 3000));
      }
    };
    loop();
    return () => { stop = true; };
  }, [params?.id]);

  if (err) return <p className="text-red-600 text-sm">{err}</p>;
  if (!report) return <p className="text-mute">{t("common.loading")}</p>;

  const locale = lang === "fr" ? "fr-FR" : "en-US";
  const statusLabel =
    report.status === "pending" ? t("reports.status.pending")
    : report.status === "running" ? t("reports.status.running")
    : report.status === "completed" ? t("reports.status.completed")
    : t("reports.status.failed");

  const downloadHref = report.pdf_path ? `${API_BASE}/reports/${report.id}/pdf` : null;

  return (
    <article className="space-y-8">
      <header className="space-y-4">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <h1 className="font-serif text-4xl text-ink tracking-tightest">{report.title}</h1>
            <div className="mt-3 flex items-center gap-3 text-sm">
              <span className="text-mute">{t("report.statusLabel")}</span>
              <span className={`text-[11px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full ${STATUS_STYLE[report.status]}`}>
                {statusLabel}
              </span>
              <span className="text-mute">·</span>
              <span className="text-mute">{new Date(report.created_at).toLocaleString(locale)}</span>
              {report.profile && report.profile !== "auto" && (
                <>
                  <span className="text-mute">·</span>
                  <span className="text-[11px] uppercase tracking-wider font-medium px-2.5 py-1 rounded-full bg-brand-tint text-brand-dark border border-brand/20">
                    {report.profile}
                  </span>
                </>
              )}
            </div>
          </div>
          {downloadHref ? (
            <a
              href={downloadHref}
              onClick={(e) => {
                e.preventDefault();
                const access = tokenStore.access;
                fetch(downloadHref, { headers: access ? { Authorization: `Bearer ${access}` } : {} })
                  .then(r => r.blob())
                  .then(b => {
                    const u = URL.createObjectURL(b);
                    const a = document.createElement("a");
                    a.href = u; a.download = `${report.title}.pdf`; a.click();
                    URL.revokeObjectURL(u);
                  });
              }}
              className="btn-primary">
              {t("report.download")} ↓
            </a>
          ) : report.status === "completed" ? (
            <span className="text-xs text-mute italic">{t("report.downloadUnavailable")}</span>
          ) : null}
        </div>
        <div className="h-px w-16 bg-brand" />
      </header>

      {report.status === "failed" && report.error_message && (
        <div className="bg-red-50 border border-red-200 text-red-800 p-4 rounded-md text-sm">
          {report.error_message}
        </div>
      )}

      {/* Phase 2b: alerts that fired on this report */}
      {report.status === "completed" && (report.ai_summary_json?.triggered_alerts?.length ?? 0) > 0 && (
        <section className="rounded-lg border-2 border-amber-300 bg-amber-50/60 p-6 space-y-3">
          <header className="flex items-baseline justify-between gap-4">
            <h2 className="font-serif text-2xl text-ink tracking-tightest">⚠ {t("alerts.fired")}</h2>
            <span className="text-xs text-mute">{t("alerts.firedSubtitle")}</span>
          </header>
          <ul className="space-y-2">
            {report.ai_summary_json!.triggered_alerts!.map((a, i) => (
              <li key={i} className="bg-white border border-amber-200 rounded-md px-4 py-3 text-sm flex items-center justify-between gap-3 flex-wrap">
                <span className="font-medium text-ink">{a.rule_name}</span>
                <code className="font-mono text-xs bg-amber-100 px-2 py-1 rounded text-amber-900">
                  {a.metric}({a.column || "*"}) {a.operator_human} {a.threshold} → <strong>{Number(a.value).toLocaleString(locale)}</strong>
                </code>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Phase 1 flagship: actionable insights with deterministic evidence */}
      {report.status === "completed" && (
        <ActionsBoard actions={report.ai_summary_json?.actions} />
      )}

      {report.ai_summary_json?.headline && (
        <section className="card p-7 space-y-6">
          <p className="font-serif text-2xl text-ink leading-snug">{report.ai_summary_json.headline}</p>

          {report.ai_summary_json.key_points && report.ai_summary_json.key_points.length > 0 && (
            <div>
              <h3 className="text-xs uppercase tracking-[0.18em] text-brand font-medium mb-2">{t("report.keypoints")}</h3>
              <ul className="space-y-1.5 text-sm text-ink">
                {report.ai_summary_json.key_points.map((p, i) => (
                  <li key={i} className="flex gap-2"><span className="text-brand">▸</span><span>{p}</span></li>
                ))}
              </ul>
            </div>
          )}

          {report.ai_summary_json.risks?.length ? (
            <div>
              <h3 className="text-xs uppercase tracking-[0.18em] text-brand font-medium mb-2">{t("report.risks")}</h3>
              <ul className="space-y-1.5 text-sm text-ink">
                {report.ai_summary_json.risks.map((p, i) => (
                  <li key={i} className="flex gap-2"><span className="text-brand">▸</span><span>{p}</span></li>
                ))}
              </ul>
            </div>
          ) : null}

          {report.ai_summary_json.recommendations?.length ? (
            <div>
              <h3 className="text-xs uppercase tracking-[0.18em] text-brand font-medium mb-2">{t("report.recommendations")}</h3>
              <ul className="space-y-1.5 text-sm text-ink">
                {report.ai_summary_json.recommendations.map((p, i) => (
                  <li key={i} className="flex gap-2"><span className="text-brand">▸</span><span>{p}</span></li>
                ))}
              </ul>
            </div>
          ) : null}

          <p className="text-xs text-mute italic pt-2 border-t border-line">{t("report.disclaimer")}</p>
        </section>
      )}

      {report.metrics_json?.numeric_summary && (
        <section className="card overflow-hidden">
          <h2 className="font-serif text-xl text-ink px-6 pt-6 pb-4">{t("report.numericMetrics")}</h2>
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead className="bg-brand-tint text-left">
                <tr className="text-ink">
                  <th className="px-5 py-3 font-medium">{t("report.col.column")}</th>
                  <th className="px-5 py-3 font-medium">{t("report.col.min")}</th>
                  <th className="px-5 py-3 font-medium">{t("report.col.max")}</th>
                  <th className="px-5 py-3 font-medium">{t("report.col.mean")}</th>
                  <th className="px-5 py-3 font-medium">{t("report.col.median")}</th>
                  <th className="px-5 py-3 font-medium">{t("report.col.sum")}</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries<any>(report.metrics_json.numeric_summary).map(([k, s]) => (
                  <tr key={k} className="border-t border-line">
                    <td className="px-5 py-3 font-medium text-ink">{k}</td>
                    <td className="px-5 py-3 tabular-nums text-mute">{s.min.toFixed(2)}</td>
                    <td className="px-5 py-3 tabular-nums text-mute">{s.max.toFixed(2)}</td>
                    <td className="px-5 py-3 tabular-nums text-ink">{s.mean.toFixed(2)}</td>
                    <td className="px-5 py-3 tabular-nums text-mute">{s.median.toFixed(2)}</td>
                    <td className="px-5 py-3 tabular-nums text-ink">{s.sum.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Phase 3: Demande à ton rapport */}
      <AskPanel reportId={report.id} ready={report.status === "completed"} />
    </article>
  );
}
