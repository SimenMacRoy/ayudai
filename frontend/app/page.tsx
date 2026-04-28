"use client";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";

function Feature({ n, title, desc }: { n: string; title: string; desc: string }) {
  return (
    <div className="card p-6">
      <p className="font-serif text-brand text-2xl">{n}</p>
      <h3 className="mt-3 font-serif text-lg text-ink">{title}</h3>
      <p className="mt-2 text-sm text-mute leading-relaxed">{desc}</p>
    </div>
  );
}

export default function Home() {
  const { me } = useAuth();
  const { t } = useI18n();

  return (
    <div className="space-y-20">
      {/* HERO */}
      <section className="relative pt-8 pb-4">
        <div className="absolute -top-10 left-0 h-px w-24 bg-brand" aria-hidden />
        <p className="text-xs uppercase tracking-[0.2em] text-brand font-medium">{t("home.eyebrow")}</p>
        <h1 className="mt-6 font-serif text-5xl md:text-6xl leading-[1.05] tracking-tightest text-ink max-w-4xl">
          {t("home.title")}
        </h1>
        <p className="mt-6 max-w-2xl text-lg text-mute leading-relaxed">
          {t("home.subtitle")}
        </p>
        <div className="mt-9 flex flex-wrap gap-3">
          {me ? (
            <Link href="/dashboard" className="btn-primary">{t("nav.dashboard")} →</Link>
          ) : (
            <>
              <Link href="/signup" className="btn-primary">{t("home.cta.start")} →</Link>
              <Link href="/login" className="btn-outline">{t("home.cta.login")}</Link>
            </>
          )}
        </div>
      </section>

      {/* FEATURE GRID */}
      <section className="grid md:grid-cols-3 gap-5">
        <Feature n="01" title={t("home.feat1.t")} desc={t("home.feat1.d")} />
        <Feature n="02" title={t("home.feat2.t")} desc={t("home.feat2.d")} />
        <Feature n="03" title={t("home.feat3.t")} desc={t("home.feat3.d")} />
      </section>
    </div>
  );
}
