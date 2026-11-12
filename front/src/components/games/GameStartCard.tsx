import { motion } from 'framer-motion';
import type { ReactNode } from 'react';

import { GameCover } from '@/components/games/GameCover';
import { GameIcon } from '@/components/games/GameIcon';
import { ModeSelector } from '@/components/games/ModeSelector';
import { Button } from '@/components/ui/Button';
import type { GameMeta } from '@/constants/games';
import { playSfx } from '@/services/soundService';

interface GameStartCardProps {
  meta: GameMeta;
  mode: string;
  onModeChange: (mode: string) => void;
  onStart: () => void;
  loading?: boolean;
  children?: ReactNode;
  rules?: string[];
  showCover?: boolean;
}

export function GameStartCard({
  meta,
  mode,
  onModeChange,
  onStart,
  loading = false,
  children,
  rules,
  showCover = true,
}: GameStartCardProps) {
  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_360px]">
      <motion.div
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
        className="group/start relative min-h-[360px] overflow-hidden rounded-3xl border border-border bg-bg-card"
      >
        {showCover ? (
          <GameCover code={meta.code} fill showGlyph={false} />
        ) : (
          <>
            <div
              className="absolute inset-0"
              style={{
                background: `radial-gradient(110% 110% at 82% 8%, ${meta.accentColor}33, transparent 56%), linear-gradient(135deg, #081018, #0b1622 58%, #071016)`,
              }}
            />
            <div className="pointer-events-none absolute inset-0 grid-pattern opacity-25" />
            <div
              className="pointer-events-none absolute -right-10 -top-12 h-64 w-64 rounded-full blur-3xl"
              style={{ background: meta.accentColor, opacity: 0.18 }}
            />
          </>
        )}
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/98 via-bg-primary/82 to-bg-primary/25" />
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-1/2 bg-gradient-to-t from-bg-primary/90 to-transparent" />
        <div className="relative flex h-full flex-col p-6 sm:p-8">
          <motion.div
            initial={{ opacity: 0, scale: 0.8, rotate: -8 }}
            animate={{ opacity: 1, scale: 1, rotate: 0 }}
            transition={{ type: 'spring', stiffness: 260, damping: 20, delay: 0.05 }}
          >
            <GameIcon code={meta.code} size="lg" />
          </motion.div>
          <h1 className="mt-5 max-w-xl text-3xl font-extrabold text-text-primary sm:text-4xl">
            {meta.title}
          </h1>
          <p className="mt-2 max-w-lg text-sm leading-relaxed text-text-secondary">
            {meta.description}
          </p>
          {rules && rules.length > 0 && (
            <motion.ul
              initial="hidden"
              animate="show"
              variants={{
                hidden: {},
                show: { transition: { staggerChildren: 0.07, delayChildren: 0.15 } },
              }}
              className="mt-5 max-w-xl space-y-2"
            >
              {rules.map((rule) => (
                <motion.li
                  key={rule}
                  variants={{
                    hidden: { opacity: 0, x: -8 },
                    show: { opacity: 1, x: 0 },
                  }}
                  className="flex items-start gap-2 text-sm text-text-secondary"
                >
                  <span
                    className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full"
                    style={{ background: meta.accentColor }}
                  />
                  {rule}
                </motion.li>
              ))}
            </motion.ul>
          )}
          {children && <div className="relative mt-6">{children}</div>}
        </div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.08, ease: [0.16, 1, 0.3, 1] }}
        className="space-y-5 rounded-3xl border border-border bg-bg-card p-5"
      >
        <ModeSelector
          modes={meta.modes}
          value={mode}
          onChange={onModeChange}
        />
        <div className="rounded-xl border border-border bg-bg-secondary px-3 py-2.5 text-xs text-text-secondary">
          Все действия проверяются на сервере. Результаты и награды
          рассчитываются только backend-ом.
        </div>
        <Button
          size="lg"
          fullWidth
          sound={false}
          onClick={() => {
            playSfx('start');
            onStart();
          }}
          loading={loading}
        >
          Начать игру
        </Button>
      </motion.div>
    </div>
  );
}
