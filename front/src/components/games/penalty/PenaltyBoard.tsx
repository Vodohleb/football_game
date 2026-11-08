import { AnimatePresence, motion } from 'framer-motion';
import { Crosshair, Goal, Shield, X } from 'lucide-react';

import type { PenaltyShot } from '@/types/api';

function KeeperSilhouette() {
  return (
    <svg viewBox="0 0 60 100" className="h-full w-full drop-shadow-[0_6px_12px_rgba(0,0,0,0.7)]">
      <circle cx="30" cy="22" r="12" fill="#9fc1ef" opacity="0.9" />
      <path d="M12 100 Q12 50 30 46 Q48 50 48 100 Z" fill="#2b4f7a" opacity="0.95" />
      <path d="M14 58 L2 34 L8 30 L22 52 Z" fill="#9fc1ef" opacity="0.85" />
      <path d="M46 58 L58 34 L52 30 L38 52 Z" fill="#9fc1ef" opacity="0.85" />
      <rect x="8" y="28" width="10" height="9" rx="3" fill="#e6eefc" />
      <rect x="42" y="28" width="10" height="9" rx="3" fill="#e6eefc" />
      <path d="M18 100 L24 72 L30 88 L36 72 L42 100 Z" fill="#17324f" opacity="0.9" />
    </svg>
  );
}

interface PenaltyBoardProps {
  lastShot?: PenaltyShot;
  shots: number;
  maxShots: number;
  acting: boolean;
  finished: boolean;
  keeperSpeed: number;
  reduceMotion: boolean;
  keeperGuess: number;
  onKeeperGuessChange: (zone: number) => void;
  onShoot: (sector: number) => void;
}

const KEEPER_ZONES = ['Лево', 'Центр', 'Право'];

export function PenaltyBoard({
  lastShot,
  shots,
  maxShots,
  acting,
  finished,
  keeperSpeed,
  reduceMotion,
  keeperGuess,
  onKeeperGuessChange,
  onShoot,
}: PenaltyBoardProps) {
  return (
    <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-b from-[#0e2a1c] via-[#081712] to-bg-primary p-4 sm:p-6 lg:p-8">
      <div className="pointer-events-none absolute inset-0 stadium-lights opacity-55" />
      <div className="pointer-events-none absolute inset-x-0 top-0 h-32 bg-gradient-to-b from-white/5 to-transparent" />
      <div className="pointer-events-none absolute left-1/2 top-[46%] h-[60%] w-[86%] -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent-primary/10 blur-3xl" />
      <div className="relative mx-auto mb-3 flex max-w-md flex-col items-center gap-1.5 rounded-2xl border border-white/10 bg-black/35 px-3 py-2 backdrop-blur sm:flex-row sm:justify-between">
        <span className="text-[10px] font-bold uppercase tracking-[0.18em] text-white/55">
          Куда прыгнет вратарь?
        </span>
        <div className="flex gap-1.5">
          {KEEPER_ZONES.map((label, zone) => (
            <button
              key={label}
              type="button"
              disabled={acting || finished}
              onClick={() => onKeeperGuessChange(zone)}
              className={`rounded-lg border px-3 py-1 text-[10px] font-bold uppercase tracking-wide transition-colors ${
                keeperGuess === zone
                  ? 'border-blue/60 bg-blue/20 text-blue'
                  : 'border-white/10 bg-white/5 text-white/55 hover:text-white'
              } disabled:cursor-not-allowed`}
            >
              {label}
            </button>
          ))}
        </div>
        <span className="text-[9px] font-semibold text-gold/80">
          +40 за верный прогноз
        </span>
      </div>

      <div className="relative mx-auto max-w-3xl lg:max-w-4xl">
        <div className="relative overflow-hidden rounded-t-2xl border-x-4 border-t-4 border-white/60 bg-[#0b1712] p-2 sm:p-3">
          <div
            className="absolute inset-0 opacity-25"
            style={{
              backgroundImage:
                'linear-gradient(rgba(255,255,255,.18) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.18) 1px, transparent 1px)',
              backgroundSize: '26px 26px',
            }}
          />
          <div className="relative grid aspect-[3/2] grid-cols-3 grid-rows-3 gap-1.5 sm:gap-2">
            {Array.from({ length: 9 }).map((_, index) => {
              const selected = lastShot?.sector === index;
              const keeper = lastShot?.keeper_sector === index;
              const goal = selected && lastShot?.goal;
              return (
                <button
                  key={index}
                  type="button"
                  disabled={acting || finished}
                  onClick={() => onShoot(index)}
                  className={`group relative flex items-center justify-center rounded-lg border transition-all active:scale-95 ${
                    selected
                      ? goal
                        ? 'border-accent-primary bg-accent-primary/25'
                        : 'border-red bg-red/25'
                      : 'border-white/10 bg-white/[0.03] hover:border-accent-primary/50 hover:bg-accent-primary/10'
                  } disabled:cursor-not-allowed`}
                  aria-label={`Сектор ${index + 1}`}
                >
                  <Crosshair className="h-6 w-6 text-white/10 transition-colors group-hover:text-accent-primary/60" />
                  {selected && (
                    <motion.span
                      key={`shot-${lastShot?.shot ?? 0}`}
                      initial={{ scale: 0.3, y: 26, opacity: 0 }}
                      animate={{ scale: 1, y: 0, opacity: 1 }}
                      transition={{
                        type: 'spring',
                        stiffness: 320,
                        damping: 18,
                      }}
                      className="absolute inset-0 flex items-center justify-center"
                    >
                      {goal ? (
                        <Goal className="h-8 w-8 text-accent-primary drop-shadow" />
                      ) : (
                        <Shield className="h-8 w-8 text-red drop-shadow" />
                      )}
                    </motion.span>
                  )}
                  {keeper && (
                    <span className="absolute bottom-1.5 right-1.5 rounded bg-blue/20 px-1.5 py-0.5 text-[9px] font-bold text-blue">
                      GK
                    </span>
                  )}
                  {selected && lastShot && (
                    <motion.span
                      key={`ripple-${lastShot.shot}`}
                      initial={{ opacity: goal ? 0.9 : 0.5, scale: 0.5 }}
                      animate={{ opacity: 0, scale: 1.6 }}
                      transition={{ duration: 0.65, ease: 'easeOut' }}
                      className={`pointer-events-none absolute inset-0 rounded-lg border-2 ${
                        goal ? 'border-accent-primary' : 'border-red'
                      }`}
                    />
                  )}
                </button>
              );
            })}
            {lastShot && (
              <motion.span
                key={`ball-${lastShot.shot}`}
                initial={{ left: '50%', top: '112%', scale: 0.5, opacity: 0 }}
                animate={{
                  left: `${((lastShot.sector % 3) + 0.5) * (100 / 3)}%`,
                  top: `${(Math.floor(lastShot.sector / 3) + 0.5) * (100 / 3)}%`,
                  scale: 1,
                  opacity: 1,
                  rotate: reduceMotion ? 0 : 540,
                }}
                transition={{
                  duration: reduceMotion ? 0.01 : 0.42,
                  ease: [0.16, 1, 0.3, 1],
                }}
                className="pointer-events-none absolute z-10 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/70 bg-white shadow-[0_0_18px_rgba(255,255,255,0.8)]"
              />
            )}
            {lastShot && (
              <motion.div
                key={`keeper-${lastShot.shot}`}
                initial={{
                  left: '50%',
                  top: '62%',
                  rotate: 0,
                  scale: 0.72,
                  opacity: 0.5,
                }}
                animate={{
                  left: `${((lastShot.keeper_sector % 3) + 0.5) * (100 / 3)}%`,
                  top: `${(Math.floor(lastShot.keeper_sector / 3) + 0.5) * (100 / 3)}%`,
                  rotate: ((lastShot.keeper_sector % 3) - 1) * 34,
                  scale: 1,
                  opacity: 1,
                }}
                transition={{
                  duration: reduceMotion ? 0.01 : keeperSpeed,
                  ease: [0.16, 1, 0.3, 1],
                }}
                className="pointer-events-none absolute z-[6] h-[26%] w-[13%] -translate-x-1/2 -translate-y-1/2"
              >
                <KeeperSilhouette />
              </motion.div>
            )}
            {lastShot?.goal && (
              <motion.span
                key={`net-${lastShot.shot}`}
                initial={{ opacity: 0 }}
                animate={{ opacity: [0, 0.85, 0] }}
                transition={{ duration: 0.8, times: [0, 0.25, 1] }}
                className="pointer-events-none absolute inset-0 z-0"
                style={{
                  background: `radial-gradient(circle at ${
                    ((lastShot.sector % 3) + 0.5) * (100 / 3)
                  }% ${
                    (Math.floor(lastShot.sector / 3) + 0.5) * (100 / 3)
                  }%, rgba(200,255,61,0.45), transparent 38%)`,
                }}
              />
            )}
            <AnimatePresence>
              {lastShot && (
                <motion.div
                  key={`outcome-${lastShot.shot}`}
                  initial={{ opacity: 0, scale: 0.6 }}
                  animate={{ opacity: [0, 1, 1, 0], scale: [0.6, 1.08, 1, 1] }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 1.5, times: [0, 0.14, 0.62, 1] }}
                  className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center"
                >
                  <span
                    className={`font-display text-3xl font-extrabold uppercase tracking-[0.1em] drop-shadow-[0_8px_24px_rgba(0,0,0,0.8)] sm:text-4xl ${
                      lastShot.goal ? 'text-accent-primary' : 'text-red'
                    }`}
                  >
                    {lastShot.goal ? 'Гол!' : 'Сейв'}
                  </span>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
        <div className="h-1 rounded-b bg-white/70" />
        <div className="mx-auto mt-3 h-16 w-10 rounded-b-full bg-gradient-to-b from-transparent to-accent-primary/10" />
      </div>

      <div className="relative mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-bg-card/80 px-4 py-3 backdrop-blur">
        <div className="flex items-center gap-2 text-sm text-text-secondary">
          <Crosshair className="h-4 w-4 text-accent-primary" />
          {shots >= maxShots
            ? 'Серия завершена'
            : `Удар ${shots + 1} из ${maxShots}`}
        </div>
        <AnimatePresence mode="wait">
          {lastShot && (
            <motion.div
              key={lastShot.shot}
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
              className={`flex items-center gap-1.5 text-sm font-bold ${
                lastShot.goal ? 'text-accent-primary' : 'text-red'
              }`}
            >
              {lastShot.goal ? (
                <>
                  <Goal className="h-4 w-4" /> ГОЛ!
                </>
              ) : (
                <>
                  <X className="h-4 w-4" /> СЕЙВ
                </>
              )}
              {lastShot.keeper_guess_correct && (
                <span className="rounded-full border border-gold/40 bg-gold/15 px-1.5 py-0.5 text-[9px] font-extrabold text-gold">
                  +40
                </span>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
