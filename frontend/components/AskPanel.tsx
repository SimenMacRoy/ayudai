"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

type Question = {
  id: string;
  question: string;
  answer: string;
  evidence_json: Record<string, any>;
  source: "deterministic" | "ai" | string;
  created_at: string;
};

export function AskPanel({ reportId, ready }: { reportId: string; ready: boolean }) {
  const { t, lang } = useI18n();
  const [items, setItems] = useState<Question[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!ready) return;
    api<Question[]>(`/reports/${reportId}/questions`).then(setItems).catch(e => setErr(e.message));
  }, [reportId, ready]);

  async function ask(text: string) {
    const question = (text || "").trim();
    if (!question || busy) return;
    setBusy(true); setErr(null);
    try {
      const created = await api<Question>(`/reports/${reportId}/ask`, {
        method: "POST",
        body: JSON.stringify({ question }),
      });
      setItems(prev => [...prev, created]);
      setQ("");
      inputRef.current?.focus();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  }

  if (!ready) return null;

  const locale = lang === "fr" ? "fr-FR" : "en-US";

  // Render answer markdown-lite: **bold** + `code`
  const fmt = (s: string) => {
    const parts = s.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
    return parts.map((p, i) => {
      if (p.startsWith("**") && p.endsWith("**"))
        return <strong key={i} className="text-ink">{p.slice(2, -2)}</strong>;
      if (p.startsWith("`") && p.endsWith("`"))
        return <code key={i} className="font-mono text-xs bg-brand-tint text-brand-dark px-1 py-0.5 rounded">{p.slice(1, -1)}</code>;
      return <span key={i}>{p}</span>;
    });
  };

  const suggestions = [t("ask.suggest1"), t("ask.suggest2"), t("ask.suggest3")];

  return (
    <section className="card p-7 space-y-5">
      <header className="space-y-1">
        <h2 className="font-serif text-2xl text-ink tracking-tightest">💬 {t("ask.title")}</h2>
        <p className="text-sm text-mute">{t("ask.subtitle")}</p>
      </header>

      <ul className="space-y-4">
        {items.length === 0 && (
          <li className="text-sm text-mute italic">{t("ask.empty")}</li>
        )}
        {items.map(it => (
          <li key={it.id} className="space-y-2">
            <div className="flex justify-end">
              <div className="bg-ink text-paper rounded-2xl rounded-br-sm px-4 py-2 text-sm max-w-[80%]">
                {it.question}
              </div>
            </div>
            <div className="flex justify-start">
              <div className="bg-brand-tint border border-brand/15 text-ink rounded-2xl rounded-bl-sm px-4 py-2.5 text-sm max-w-[85%] space-y-1">
                <p className="leading-relaxed">{fmt(it.answer)}</p>
                <p className="text-[10px] uppercase tracking-wider text-brand-dark/70">
                  {it.source === "ai" ? t("ask.source.ai") : t("ask.source.deterministic")}
                  <span className="mx-1">·</span>
                  {new Date(it.created_at).toLocaleTimeString(locale)}
                </p>
              </div>
            </div>
          </li>
        ))}
      </ul>

      {err && <p className="text-red-600 text-xs">{err}</p>}

      <form
        onSubmit={(e) => { e.preventDefault(); ask(q); }}
        className="flex items-stretch gap-2"
      >
        <input
          ref={inputRef}
          className="input flex-1"
          placeholder={t("ask.placeholder")}
          value={q}
          onChange={(e) => setQ(e.target.value)}
          disabled={busy}
        />
        <button type="submit" className="btn-primary !px-5" disabled={busy || !q.trim()}>
          {busy ? t("ask.sending") : t("ask.send")}
        </button>
      </form>

      <div className="flex flex-wrap gap-2">
        {suggestions.map((s, i) => (
          <button
            key={i}
            type="button"
            onClick={() => ask(s)}
            disabled={busy}
            className="text-xs text-brand-dark hover:text-ink border border-line hover:border-brand/40 px-3 py-1.5 rounded-full transition disabled:opacity-50"
          >
            {s}
          </button>
        ))}
      </div>
    </section>
  );
}
