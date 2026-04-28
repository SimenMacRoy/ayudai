"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import { Logo } from "./Logo";
import { LanguageSwitcher } from "./LanguageSwitcher";

function NavLink({ href, children }: { href: string; children: React.ReactNode }) {
  const pathname = usePathname();
  const active = pathname === href || pathname?.startsWith(href + "/");
  return (
    <Link
      href={href}
      className={`relative text-sm transition-colors ${active ? "text-ink" : "text-mute hover:text-ink"}`}
    >
      {children}
      {active && <span className="absolute -bottom-[19px] left-0 right-0 h-[2px] bg-brand" />}
    </Link>
  );
}

export function NavBar() {
  const { me, logout } = useAuth();
  const { t } = useI18n();
  return (
    <header className="border-b border-line bg-white/80 backdrop-blur sticky top-0 z-30">
      <div className="mx-auto max-w-6xl px-6 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center" aria-label="AyudAI home">
          <Logo />
        </Link>

        <nav className="hidden md:flex items-center gap-7">
          {me && (
            <>
              <NavLink href="/dashboard">{t("nav.dashboard")}</NavLink>
              <NavLink href="/uploads">{t("nav.datasets")}</NavLink>
              <NavLink href="/reports">{t("nav.reports")}</NavLink>
              <NavLink href="/schedules">{t("nav.schedules")}</NavLink>
              <NavLink href="/alerts">{t("nav.alerts")}</NavLink>
            </>
          )}
        </nav>

        <div className="flex items-center gap-3">
          <LanguageSwitcher />
          {me ? (
            <>
              <span className="hidden sm:inline text-sm text-mute">{me.organization.name}</span>
              <button onClick={logout} className="btn-outline !py-1.5 !px-3 text-xs">
                {t("nav.logout")}
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="text-sm text-mute hover:text-ink">{t("nav.login")}</Link>
              <Link href="/signup" className="btn-primary !py-1.5 !px-3.5 text-xs">{t("nav.signup")}</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
