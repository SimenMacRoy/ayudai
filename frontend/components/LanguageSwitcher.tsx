"use client";
import { useI18n } from "@/lib/i18n";

export function LanguageSwitcher() {
  const { lang, setLang } = useI18n();
  return (
    <div className="inline-flex items-center rounded-full border border-line bg-white p-0.5 text-xs">
      <button
        onClick={() => setLang("en")}
        className={`px-2.5 py-1 rounded-full transition-colors ${lang === "en" ? "bg-ink text-white" : "text-mute hover:text-ink"}`}
        aria-pressed={lang === "en"}
      >
        EN
      </button>
      <button
        onClick={() => setLang("fr")}
        className={`px-2.5 py-1 rounded-full transition-colors ${lang === "fr" ? "bg-ink text-white" : "text-mute hover:text-ink"}`}
        aria-pressed={lang === "fr"}
      >
        FR
      </button>
    </div>
  );
}
