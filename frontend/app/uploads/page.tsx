"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { GenerateReportDialog, type Profile } from "@/components/GenerateReportDialog";

type Dataset = { id: string; original_filename: string; size_bytes: number; row_count: number; column_count: number; created_at: string };

export default function UploadsPage() {
  const { me, loading } = useAuth();
  const { t, lang } = useI18n();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [genFor, setGenFor] = useState<Dataset | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  async function refresh() {
    setDatasets(await api<Dataset[]>("/datasets"));
  }

  useEffect(() => { if (me) refresh().catch(e => setErr(e.message)); }, [me]);

  async function onUpload(e: any) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    setBusy(true); setErr(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      await api<Dataset>("/datasets", { method: "POST", body: fd });
      if (fileRef.current) fileRef.current.value = "";
      await refresh();
    } catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  }

  async function onGenerate(d: Dataset) {
    setGenFor(d);
  }

  async function submitGenerate(d: Dataset, payload: { title: string; profile: Profile["key"] }) {
    try {
      const r = await api<{ id: string }>("/reports", {
        method: "POST",
        body: JSON.stringify({ dataset_id: d.id, title: payload.title, profile: payload.profile }),
      });
      window.location.href = `/reports/${r.id}`;
    } catch (e: any) { setErr(e.message); setGenFor(null); }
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
        <h1 className="font-serif text-4xl text-ink tracking-tightest">{t("datasets.title")}</h1>
        <p className="mt-2 text-mute max-w-2xl">{t("datasets.subtitle")}</p>
      </header>

      <form onSubmit={onUpload} className="card p-5 flex flex-wrap gap-3 items-center">
        <input
          ref={fileRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          required
          className="text-sm file:mr-3 file:rounded-md file:border-0 file:bg-brand-tint file:px-4 file:py-2 file:text-brand-dark file:font-medium hover:file:bg-brand-light file:cursor-pointer"
        />
        <button disabled={busy} className="btn-primary">
          {busy ? t("datasets.uploading") : t("datasets.uploadCta")}
        </button>
        <span className="text-xs text-mute ml-auto">{t("datasets.hint")}</span>
      </form>

      {err && <p className="text-red-600 text-sm">{err}</p>}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-brand-tint text-left">
            <tr className="text-ink">
              <th className="px-5 py-3 font-medium">{t("datasets.col.file")}</th>
              <th className="px-5 py-3 font-medium">{t("datasets.col.rows")}</th>
              <th className="px-5 py-3 font-medium">{t("datasets.col.cols")}</th>
              <th className="px-5 py-3 font-medium">{t("datasets.col.uploaded")}</th>
              <th className="px-5 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {datasets.map(d => (
              <tr key={d.id} className="border-t border-line hover:bg-brand-tint/40 transition">
                <td className="px-5 py-3 text-ink">{d.original_filename}</td>
                <td className="px-5 py-3 text-mute tabular-nums">{d.row_count}</td>
                <td className="px-5 py-3 text-mute tabular-nums">{d.column_count}</td>
                <td className="px-5 py-3 text-mute">{new Date(d.created_at).toLocaleString(locale)}</td>
                <td className="px-5 py-3 text-right">
                  <button onClick={() => onGenerate(d)} className="text-brand hover:text-brand-dark font-medium">
                    {t("datasets.action.generate")} →
                  </button>
                </td>
              </tr>
            ))}
            {datasets.length === 0 && (
              <tr><td className="px-5 py-10 text-center text-mute" colSpan={5}>{t("datasets.empty")}</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <GenerateReportDialog
        open={!!genFor}
        defaultTitle={genFor ? `${t("datasets.defaultTitle")} — ${genFor.original_filename}` : ""}
        onClose={() => setGenFor(null)}
        onSubmit={(payload) => genFor && submitGenerate(genFor, payload)}
      />
    </div>
  );
}
