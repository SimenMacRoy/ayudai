"use client";
import { useState } from "react";
import { useI18n } from "@/lib/i18n";

export type Evidence = {
  columns: string[];
  metric: string;
  comparison: string;
  value: number | null;
  previous: number | null;
  delta_pct: number | null;
  unit: string;
};

export type Action = {
  severity: "critical" | "warning" | "good" | "info";
  title: string;
  why: string;
  suggested?: string;
  evidence?: Evidence;
};

const STYLE: Record<Action["severity"], { bar: string; bg: string; pill: string; icon: string }> = {
  critical: { bar: "border-l-red-700",   bg: "bg-red-50",       pill: "bg-red-700 text-white",   icon: "⚠" },
  warning:  { bar: "border-l-amber-600", bg: "bg-amber-50",     pill: "bg-amber-600 text-white", icon: "▲" },
  good:     { bar: "border-l-brand",     bg: "bg-brand-tint",   pill: "bg-brand text-white",     icon: "✓" },
  info:     { bar: "border-l-mute",      bg: "bg-paper",        pill: "bg-line text-ink",        icon: "•" },
};

function fmtNum(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  if (Math.abs(n) >= 1000) return n.toLocaleString(undefined, { maximumFractionDigits: 2 });
  return n.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

function fmtPct(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  const sign = n >= 0 ? "+" : "";
  return `${sign}${n.toFixed(1)}%`;
}

function ActionCard({ a }: { a: Action }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const s = STYLE[a.severity];
  const sevLabel =
    a.severity === "critical" ? t("actions.severity.critical")
    : a.severity === "warning" ? t("actions.severity.warning")
    : a.severity === "good" ? t("actions.severity.good")
    : t("actions.severity.info");

  return (
    <div className={`border border-line ${s.bg} ${s.bar} border-l-4 rounded-r-md`}>
      <div className="px-5 py-4">
        <div className="flex items-start gap-3">
          <span className={`shrink-0 inline-flex items-center justify-center w-6 h-6 rounded-full text-xs ${s.pill}`} aria-hidden>
            {s.icon}
          </span>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className={`text-[10px] uppercase tracking-wider font-medium px-2 py-0.5 rounded-full ${s.pill}`}>
                {sevLabel}
              </span>
              <p className="font-medium text-ink">{a.title}</p>
            </div>
            {a.suggested && (
              <p className="mt-1.5 text-sm text-ink/80 italic">→ {a.suggested}</p>
            )}
            <button
              type="button"
              onClick={() => setOpen(o => !o)}
              className="mt-2 text-xs text-brand hover:text-brand-dark font-medium inline-flex items-center gap-1"
              aria-expanded={open}
            >
              <span>{open ? "▾" : "▸"}</span> {t("actions.why")}
            </button>
            {open && (
              <div className="mt-3 rounded-md bg-paper border border-line p-3 text-xs text-mute space-y-2">
                <p className="text-ink leading-relaxed">{a.why}</p>
                {a.evidence && (
                  <dl className="grid grid-cols-2 md:grid-cols-3 gap-x-4 gap-y-1.5 pt-2 border-t border-line">
                    <div>
                      <dt className="uppercase tracking-wider text-[10px] text-mute">{t("actions.evidence.columns")}</dt>
                      <dd className="font-mono text-ink">{a.evidence.columns.join(", ")}</dd>
                    </div>
                    <div>
                      <dt className="uppercase tracking-wider text-[10px] text-mute">{t("actions.evidence.metric")}</dt>
                      <dd className="font-mono text-ink">{a.evidence.metric}</dd>
                    </div>
                    <div>
                      <dt className="uppercase tracking-wider text-[10px] text-mute">{t("actions.evidence.comparison")}</dt>
                      <dd className="text-ink">
                        {a.evidence.comparison === "no_previous"
                          ? t("actions.evidence.noPrev")
                          : t("actions.evidence.vsPrev")}
                      </dd>
                    </div>
                    <div>
                      <dt className="uppercase tracking-wider text-[10px] text-mute">{t("actions.evidence.value")}</dt>
                      <dd className="font-mono tabular-nums text-ink">{fmtNum(a.evidence.value)}</dd>
                    </div>
                    <div>
                      <dt className="uppercase tracking-wider text-[10px] text-mute">{t("actions.evidence.previous")}</dt>
                      <dd className="font-mono tabular-nums text-ink">{fmtNum(a.evidence.previous)}</dd>
                    </div>
                    <div>
                      <dt className="uppercase tracking-wider text-[10px] text-mute">{t("actions.evidence.delta")}</dt>
                      <dd className={`font-mono tabular-nums ${
                        a.evidence.delta_pct !== null && a.evidence.delta_pct !== undefined
                          ? (a.evidence.delta_pct >= 0 ? "text-brand-dark" : "text-red-700")
                          : "text-mute"
                      }`}>
                        {fmtPct(a.evidence.delta_pct)}
                      </dd>
                    </div>
                  </dl>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export function ActionsBoard({ actions }: { actions: Action[] | undefined }) {
  const { t } = useI18n();
  if (!actions || actions.length === 0) {
    return (
      <section className="card p-6">
        <header className="mb-2">
          <h2 className="font-serif text-2xl text-ink">{t("actions.title")}</h2>
          <p className="text-sm text-mute">{t("actions.subtitle")}</p>
        </header>
        <p className="text-sm text-mute italic mt-4">{t("actions.empty")}</p>
      </section>
    );
  }
  return (
    <section className="card p-6">
      <header className="mb-5">
        <h2 className="font-serif text-2xl text-ink">{t("actions.title")}</h2>
        <p className="text-sm text-mute">{t("actions.subtitle")}</p>
      </header>
      <div className="space-y-3">
        {actions.map((a, i) => <ActionCard key={i} a={a} />)}
      </div>
    </section>
  );
}
