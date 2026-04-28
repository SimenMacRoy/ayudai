"use client";
import { useI18n } from "@/lib/i18n";

export function Footer() {
  const { t } = useI18n();
  return (
    <footer className="border-t border-line bg-white">
      <div className="mx-auto max-w-6xl px-6 py-8 flex flex-col md:flex-row items-center justify-between gap-3 text-xs text-mute">
        <p className="font-serif text-sm text-ink">AyudAI <span className="text-brand">·</span> <span className="italic">{t("brand.tag")}</span></p>
        <p>© {new Date().getFullYear()} AyudAI</p>
      </div>
    </footer>
  );
}
