"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

export type Profile = {
  key: "auto" | "finance" | "ops" | "management";
  label_en: string;
  label_fr: string;
  description_en: string;
  description_fr: string;
  thresholds: { stable_pct: number; warn_pct: number; critical_pct: number };
};

type Props = {
  open: boolean;
  defaultTitle: string;
  onClose: () => void;
  onSubmit: (data: { title: string; profile: Profile["key"] }) => void;
};

export function GenerateReportDialog({ open, defaultTitle, onClose, onSubmit }: Props) {
  const { t, lang } = useI18n();
  const [title, setTitle] = useState(defaultTitle);
  const [profile, setProfile] = useState<Profile["key"]>("auto");
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => { setTitle(defaultTitle); setProfile("auto"); }, [defaultTitle, open]);

  useEffect(() => {
    if (!open) return;
    api<Profile[]>("/reports/profiles").then(setProfiles).catch(() => setProfiles([]));
  }, [open]);

  if (!open) return null;

  const labelOf = (p: Profile) => (lang === "fr" ? p.label_fr : p.label_en);
  const descOf = (p: Profile) => (lang === "fr" ? p.description_fr : p.description_en);

  return (
    <div className="fixed inset-0 z-40 bg-ink/40 backdrop-blur-sm flex items-center justify-center p-4" onClick={onClose}>
      <div
        className="card w-full max-w-2xl p-7 space-y-6"
        role="dialog"
        aria-modal="true"
        onClick={(e) => e.stopPropagation()}
      >
        <header>
          <h2 className="font-serif text-2xl text-ink">{t("gen.title")}</h2>
          <p className="mt-1 text-sm text-mute">{t("gen.subtitle")}</p>
        </header>

        <div>
          <label className="label">{t("gen.reportTitle")}</label>
          <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>

        <div>
          <p className="label mb-3">{t("gen.profile")}</p>
          <div className="grid sm:grid-cols-2 gap-3">
            {profiles.map((p) => {
              const active = profile === p.key;
              return (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => setProfile(p.key)}
                  className={`text-left p-4 rounded-lg border transition ${
                    active
                      ? "border-brand bg-brand-tint shadow-soft"
                      : "border-line hover:border-brand/50 bg-paper"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-block w-3 h-3 rounded-full ${
                        active ? "bg-brand" : "bg-line"
                      }`}
                      aria-hidden
                    />
                    <span className="font-medium text-ink">{labelOf(p)}</span>
                  </div>
                  <p className="mt-2 text-xs text-mute leading-relaxed">{descOf(p)}</p>
                  <p className="mt-2 text-[10px] text-mute font-mono">
                    stable ±{p.thresholds.stable_pct}% · warn ≥{p.thresholds.warn_pct}% · crit ≥{p.thresholds.critical_pct}%
                  </p>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <button onClick={onClose} className="btn-ghost" type="button">
            {t("common.cancel")}
          </button>
          <button
            onClick={() => { setBusy(true); onSubmit({ title, profile }); }}
            disabled={busy || !title.trim()}
            className="btn-primary"
            type="button"
          >
            {busy ? "…" : `${t("gen.submit")} →`}
          </button>
        </div>
      </div>
    </div>
  );
}
