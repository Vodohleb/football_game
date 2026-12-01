import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

import { Logo } from '@/components/layout/Logo';

interface AuthLayoutProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}

const HIGHLIGHTS = ['Мини-игры', 'Карточки', 'Клуб', 'PvP'];

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="relative flex min-h-screen flex-col lg:flex-row">
      <aside className="relative hidden overflow-hidden border-r border-border lg:flex lg:flex-1 lg:flex-col lg:justify-between lg:p-12 xl:p-16">
        <div className="absolute inset-0 bg-[url('/images/backgrounds/arena-night.jpg')] bg-cover bg-center" />
        <div className="absolute inset-0 bg-gradient-to-br from-bg-primary/97 via-bg-primary/88 to-bg-secondary/94" />
        <div className="absolute inset-0 grid-pattern opacity-25" />
        <div className="pointer-events-none absolute -left-32 top-1/3 h-[28rem] w-[28rem] rounded-full bg-accent-primary/20 blur-[120px]" />
        <div className="pointer-events-none absolute -bottom-32 right-0 h-[30rem] w-[30rem] rounded-full bg-blue/15 blur-[130px]" />
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent-primary/50 to-transparent" />

        <div className="relative">
          <Logo />
          <div className="mt-20 max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-accent-primary/30 bg-accent-primary/10 px-4 py-1.5 text-[11px] font-semibold uppercase tracking-[0.22em] text-accent-primary">
              <span className="h-1.5 w-1.5 rounded-full bg-accent-primary" />
              Сезон открыт
            </span>
            <h2 className="mt-6 font-display text-5xl font-extrabold leading-[1.04] tracking-tight text-text-primary [text-wrap:pretty]">
              Твоя футбольная
              <span className="text-gradient"> арена</span>
              <span className="mt-1 block">начинается здесь</span>
            </h2>
            <p className="mt-7 max-w-xl text-lg leading-relaxed text-text-secondary xl:text-xl">
              Шесть мини-игр, коллекция карточек, собственный клуб и
              PvP-сражения — всё в одном месте. Играй, зарабатывай монеты и
              поднимайся в рейтинге.
            </p>
          </div>
        </div>

        <div className="relative">
          <div className="flex flex-wrap items-center gap-x-7 gap-y-2">
            {HIGHLIGHTS.map((item) => (
              <span
                key={item}
                className="inline-flex items-center gap-2 text-sm font-medium text-text-muted"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-accent-primary/80" />
                {item}
              </span>
            ))}
          </div>
          <p className="mt-6 font-display text-2xl font-extrabold text-text-primary/90 xl:text-3xl">
            Играй. Собирай.{' '}
            <span className="text-accent-primary">Побеждай.</span>
          </p>
        </div>
      </aside>

      <main className="relative flex flex-1 flex-col overflow-hidden">
        <div className="pointer-events-none absolute inset-0 app-ambient opacity-60" />
        <div className="pointer-events-none absolute inset-0 grid-pattern opacity-[0.06]" />
        <div className="pointer-events-none absolute -right-24 top-0 h-80 w-80 rounded-full bg-accent-primary/10 blur-[110px]" />
        <div className="pointer-events-none absolute -left-24 bottom-0 h-80 w-80 rounded-full bg-blue/10 blur-[110px]" />

        <div className="relative flex h-16 items-center justify-between px-5 lg:hidden">
          <Logo />
          <Link
            to="/"
            className="text-xs text-text-secondary transition-colors hover:text-text-primary"
          >
            На главную
          </Link>
        </div>

        <div className="relative flex flex-1 items-center justify-center px-4 py-10 sm:px-8 lg:px-8 xl:px-12">
          <div className="w-full max-w-xl">
            <div className="relative overflow-hidden rounded-[28px] border border-white/10 bg-gradient-to-b from-bg-card/95 via-bg-secondary/96 to-[#0a1219]/98 p-6 shadow-[0_40px_120px_-60px_rgba(0,0,0,1)] ring-1 ring-inset ring-white/[0.04] backdrop-blur-xl sm:p-9 lg:p-10">
              <div className="pointer-events-none absolute inset-x-0 top-0 h-[2px] bg-gradient-to-r from-transparent via-accent-primary/80 to-transparent" />
              <div className="pointer-events-none absolute -right-24 -top-28 h-64 w-64 rounded-full bg-accent-primary/10 blur-3xl" />
              <div className="pointer-events-none absolute -bottom-28 -left-20 h-64 w-64 rounded-full bg-blue/10 blur-3xl" />

              <div className="relative">
                <Link
                  to="/"
                  className="mb-7 hidden text-xs text-text-muted transition-colors hover:text-text-primary lg:inline-flex"
                >
                  ← На главную
                </Link>
                <h1 className="font-display text-3xl font-extrabold tracking-tight text-text-primary sm:text-4xl">
                  {title}
                </h1>
                {subtitle && (
                  <p className="mt-3 text-base leading-relaxed text-text-secondary">
                    {subtitle}
                  </p>
                )}
                <div className="mt-8">{children}</div>
                {footer && (
                  <div className="mt-8 border-t border-white/[0.07] pt-6">
                    {footer}
                  </div>
                )}
              </div>
            </div>
            <p className="mt-5 text-center text-xs text-text-muted">
              Безопасный вход · Ваши данные под защитой
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
