"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

type ProductShellProps = {
  userName: string;
  clubName: string;
  roleLabel: string;
  pageEyebrow: string;
  pageTitle: string;
  pageDescription: string;
  stats: Array<{
    label: string;
    value: string;
  }>;
  activeItem?: string;
  onLogout: () => void;
  children: ReactNode;
};

const navItems = [
  { label: "Обзор", href: "/dashboard" },
  { label: "Организация", href: "/dashboard/organization" },
  { label: "Сотрудники", href: "/dashboard/staff" },
  { label: "Академия", href: "/dashboard/academy" },
  { label: "Документы", href: "/dashboard/documents" },
  { label: "Посещаемость", href: "/dashboard/attendance" },
  { label: "Доп. тренировки", href: "/dashboard/extra-training" },
];

export function ProductShell({
  userName,
  clubName,
  roleLabel,
  pageEyebrow,
  pageTitle,
  pageDescription,
  stats,
  activeItem,
  onLogout,
  children,
}: ProductShellProps) {
  const pathname = usePathname();

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#f4f8ff] px-6 py-6 text-[var(--text-dark)] md:px-8">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute left-[-10%] top-[-8%] h-72 w-72 rounded-full bg-[rgba(47,107,255,0.12)] blur-[110px]" />
        <div className="absolute right-[-8%] top-[10%] h-80 w-80 rounded-full bg-[rgba(115,154,255,0.14)] blur-[130px]" />
      </div>

      <div className="relative mx-auto max-w-7xl">
        <header className="flex items-center justify-between rounded-[28px] border border-[var(--light-line)] bg-white/82 px-5 py-4 shadow-[0_18px_40px_rgba(10,24,56,0.08)] backdrop-blur md:px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#edf3ff] text-sm font-semibold text-[var(--accent)]">
              S
            </div>
            <div>
              <div className="text-sm font-semibold tracking-[0.18em]">SPORTSYNC</div>
              <div className="text-xs text-[var(--muted-dark)]">{clubName}</div>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            <div className="hidden rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--accent)] md:block">
              {roleLabel}
            </div>

            <button
              onClick={onLogout}
              className="rounded-full border border-[var(--light-line)] bg-white px-4 py-2 text-sm font-medium transition hover:bg-[#f5f8ff]"
            >
              Выйти
            </button>
          </div>
        </header>

        <div className="mt-6 grid gap-6 lg:grid-cols-[260px_minmax(0,1fr)]">
          <aside className="rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="grid-surface-dark overflow-hidden rounded-[24px] bg-gradient-to-br from-[#0c1631] via-[#1744a6] to-[#6e9eff] p-5 text-white shadow-[0_24px_60px_rgba(23,68,166,0.24)]">
              <div className="text-xs uppercase tracking-[0.16em] text-white/72">
                Аккаунт
              </div>
              <div className="mt-3 text-lg font-semibold">{userName}</div>
              <div className="mt-1 text-sm text-white/78">{clubName}</div>
              <div className="mt-4 inline-flex rounded-full bg-white/12 px-3 py-2 text-xs font-medium text-white/88">
                {roleLabel}
              </div>
            </div>

            <div className="mt-5 space-y-2">
              {navItems.map((item) => {
                const isActiveByPath =
                  item.href === "/dashboard"
                    ? pathname === item.href
                    : pathname === item.href || pathname.startsWith(`${item.href}/`);

                const isActive = isActiveByPath || item.label === activeItem;

                const className = isActive
                  ? "block rounded-[18px] bg-[#edf3ff] px-4 py-3 text-sm font-semibold text-[var(--accent)]"
                  : "block rounded-[18px] px-4 py-3 text-sm text-[var(--muted-dark)] transition hover:bg-[#f7faff]";

                return (
                  <Link key={item.label} href={item.href} className={className}>
                    {item.label}
                  </Link>
                );
              })}
            </div>

            <div className="grid-surface-light mt-5 rounded-[24px] border border-[var(--light-line)] bg-[#f7faff] p-4">
              <div className="text-xs text-[var(--muted-dark)]">Текущая зона доступа</div>
              <div className="mt-2 text-sm font-semibold">{roleLabel}</div>
              <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                Внутри продукта пользователь видит только данные своего клуба и в пределах назначенной роли.
              </p>
            </div>
          </aside>

          <section className="space-y-6">
            <section className="grid-surface-dark overflow-hidden rounded-[34px] bg-gradient-to-br from-[#0c1631] via-[#1744a6] to-[#7ba7ff] p-7 text-white shadow-[0_28px_80px_rgba(23,68,166,0.24)] md:p-8">
              <div className="inline-flex rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-medium uppercase tracking-[0.18em] text-white/80">
                {pageEyebrow}
              </div>

              <h1 className="mt-5 text-3xl font-semibold leading-[1.02] md:text-5xl">
                {pageTitle}
              </h1>

              <p className="mt-4 max-w-2xl text-sm leading-7 text-white/80 md:text-base">
                {pageDescription}
              </p>

              <div className="mt-6 grid gap-3 md:grid-cols-3">
                {stats.map((item) => (
                  <div
                    key={item.label}
                    className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur"
                  >
                    <div className="text-xs text-white/70">{item.label}</div>
                    <div className="mt-2 text-lg font-semibold">{item.value}</div>
                  </div>
                ))}
              </div>
            </section>

            {children}
          </section>
        </div>
      </div>
    </main>
  );
}
