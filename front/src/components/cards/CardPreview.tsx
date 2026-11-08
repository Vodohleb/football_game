import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { ArrowUpRight, Shield, Sparkles, X } from 'lucide-react';
import { useEffect } from 'react';
import { createPortal } from 'react-dom';

import { CardIdentityRow } from '@/components/cards/CardIdentityRow';
import { PlayerCard } from '@/components/cards/PlayerCard';
import { normalizeCard } from '@/components/cards/playerCardData';
import { CountryFlag } from '@/components/players/CountryFlag';
import { Button } from '@/components/ui/Button';
import { RarityBadge } from '@/components/ui/RarityBadge';
import type { Card, CardSnapshot } from '@/types/api';
import { formatDate } from '@/utils/format';
import { rarityStyle } from '@/utils/rarity';

const STATS = [
  { key: 'pace', label: 'PAC', title: 'Скорость' },
  { key: 'shooting', label: 'SHO', title: 'Удар' },
  { key: 'passing', label: 'PAS', title: 'Пас' },
  { key: 'dribbling', label: 'DRI', title: 'Дриблинг' },
  { key: 'defending', label: 'DEF', title: 'Защита' },
  { key: 'physical', label: 'PHY', title: 'Физика' },
] as const;

interface CardPreviewProps {
  card: Card | CardSnapshot | null;
  open: boolean;
  onClose: () => void;
  onOpenDetail?: () => void;
  acquiredFrom?: string | null;
  acquiredAt?: string | null;
}

export function CardPreview({
  card,
  open,
  onClose,
  onOpenDetail,
  acquiredFrom,
  acquiredAt,
}: CardPreviewProps) {
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (!open) {
      return;
    }
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [open, onClose]);

  if (!card) {
    return null;
  }

  const data = normalizeCard(card);
  const style = rarityStyle(data.rarity);

  return createPortal(
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-[90] flex items-stretch justify-center overflow-y-auto p-0 sm:items-center sm:p-6">
          <motion.button
            type="button"
            aria-label="Закрыть просмотр карточки"
            className="fixed inset-0 bg-black/80 backdrop-blur-md"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-label={`Карточка ${data.fullName}`}
            initial={reduceMotion ? false : { opacity: 0, y: 40, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.98 }}
            transition={{ type: 'spring', stiffness: 220, damping: 26 }}
            className="relative z-10 my-auto w-full max-w-5xl overflow-hidden rounded-none border border-white/10 sm:rounded-[2rem]"
            style={{
              background: `radial-gradient(90% 100% at 20% 0%, ${style.accentSoft}, transparent 55%), linear-gradient(155deg, #101822 0%, #0a1017 58%, #05080c 100%)`,
            }}
          >
            <div
              className="pointer-events-none absolute inset-0 opacity-40"
              style={{ background: style.surface }}
            />
            <div className="pointer-events-none absolute inset-0 radial-rays opacity-10 animate-slow-spin" />
            <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/40 to-transparent" />

            <button
              type="button"
              onClick={onClose}
              className="absolute right-3 top-3 z-20 flex h-10 w-10 items-center justify-center rounded-full border border-white/15 bg-black/45 text-white/70 backdrop-blur transition-colors hover:text-white"
              aria-label="Закрыть"
            >
              <X className="h-5 w-5" />
            </button>

            <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[minmax(0,360px)_1fr] lg:gap-8 lg:p-9">
              <div className="relative mx-auto flex w-full max-w-[320px] flex-col items-center">
                <div
                  className="pointer-events-none absolute left-1/2 top-1/2 h-[22rem] w-[22rem] -translate-x-1/2 -translate-y-1/2 rounded-full blur-3xl animate-breathe"
                  style={{ background: `${style.accent}38` }}
                />
                <div className="pointer-events-none absolute inset-0 pack-rays opacity-20" />
                <motion.div
                  initial={reduceMotion ? false : { rotateY: 75, opacity: 0, y: 30 }}
                  animate={{ rotateY: 0, opacity: 1, y: 0 }}
                  transition={{ type: 'spring', stiffness: 160, damping: 18 }}
                  className="relative w-full"
                >
                  <PlayerCard card={card} size="lg" />
                </motion.div>
                <div className="relative mt-4 flex items-center gap-2 rounded-full border border-white/10 bg-black/35 px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.18em] text-white/60 backdrop-blur">
                  <Sparkles className="h-3 w-3" style={{ color: style.accent }} />
                  {style.tier}
                </div>
              </div>

              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <RarityBadge rarity={data.rarity} />
                  {data.cardName && (
                    <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wide text-white/55">
                      {data.cardName}
                    </span>
                  )}
                  {data.specialName && (
                    <span
                      className="rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide"
                      style={{
                        borderColor: `${style.accent}55`,
                        color: style.accent,
                        background: `${style.accent}14`,
                      }}
                    >
                      {data.specialName}
                    </span>
                  )}
                </div>

                <h2 className="mt-4 font-display text-3xl font-extrabold leading-[1.02] text-white sm:text-4xl">
                  {data.fullName}
                </h2>
                <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-white/55">
                  <span
                    className="rounded-md border px-2 py-0.5 text-xs font-bold"
                    style={{
                      borderColor: `${style.accent}55`,
                      background: `${style.accent}14`,
                      color: style.accent,
                    }}
                  >
                    {data.position}
                  </span>
                  <CardIdentityRow
                    data={data}
                    size="sm"
                    showNames
                    className="text-xs"
                  />
                </div>

                <div className="mt-5 grid grid-cols-3 gap-2">
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2.5">
                    <p className="text-[9px] font-bold uppercase tracking-[0.16em] text-white/40">
                      Overall
                    </p>
                    <p
                      className="mt-1 font-score text-2xl font-bold leading-none"
                      style={{ color: style.accent }}
                    >
                      {data.rating}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2.5">
                    <p className="text-[9px] font-bold uppercase tracking-[0.16em] text-white/40">
                      Позиция
                    </p>
                    <p className="mt-1 font-score text-2xl font-bold leading-none text-white">
                      {data.position}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2.5">
                    <p className="text-[9px] font-bold uppercase tracking-[0.16em] text-white/40">
                      Страна
                    </p>
                    <div className="mt-1 flex items-center gap-1.5">
                      <CountryFlag
                        nationality={data.nationality}
                        code={data.nationalityCode}
                        flagUrl={data.flagUrl}
                        size="sm"
                      />
                      <p className="truncate text-sm font-bold leading-tight text-white">
                        {data.nationality}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-5 grid gap-x-6 gap-y-3 sm:grid-cols-2">
                  {STATS.map((stat) => {
                    const value = data.stats[stat.key];
                    return (
                      <div key={stat.key}>
                        <div className="flex items-center justify-between text-xs">
                          <span className="flex items-center gap-2">
                            <span className="font-bold uppercase tracking-wide text-white/85">
                              {stat.label}
                            </span>
                            <span className="text-white/35">{stat.title}</span>
                          </span>
                          <span className="font-score text-sm font-bold text-white">
                            {value}
                          </span>
                        </div>
                        <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                          <div
                            className="h-full rounded-full"
                            style={{
                              width: `${value}%`,
                              background: `linear-gradient(90deg, ${style.accent}80, ${style.accent})`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="mt-5 flex flex-wrap gap-2 text-[11px] text-white/45">
                  {data.cardVersion !== undefined && (
                    <span className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5">
                      Версия карточки: v{data.cardVersion}
                    </span>
                  )}
                  {data.releaseDate && (
                    <span className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5">
                      Выпущена: {formatDate(data.releaseDate)}
                    </span>
                  )}
                  {acquiredFrom && (
                    <span className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5">
                      Источник: {acquiredFrom}
                    </span>
                  )}
                  {acquiredAt && (
                    <span className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5">
                      Получена: {acquiredAt}
                    </span>
                  )}
                </div>

                <div className="mt-6 flex flex-col gap-2 sm:flex-row">
                  {onOpenDetail && (
                    <Button
                      size="lg"
                      onClick={onOpenDetail}
                      rightIcon={<ArrowUpRight className="h-4 w-4" />}
                    >
                      Открыть страницу карточки
                    </Button>
                  )}
                  <Button size="lg" variant="secondary" onClick={onClose} leftIcon={<Shield className="h-4 w-4" />}>
                    К коллекции
                  </Button>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>,
    document.body,
  );
}
