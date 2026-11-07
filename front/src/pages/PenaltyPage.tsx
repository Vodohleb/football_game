import { AnimatePresence, motion } from 'framer-motion';
import { Crosshair, Goal, Shield, Target, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Badge } from '@/components/ui/Badge';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { GAME_META } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playSfx } from '@/services/soundService';
import type { PenaltyState } from '@/types/api';
import { formatPercent } from '@/utils/format';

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

export default function PenaltyPage() {
  useDocumentTitle('Penalty Shootout');
  const meta = GAME_META.penalty;
  const [mode, setMode] = useState(meta.defaultMode);
  const {
    session,
    state,
    result,
    starting,
    acting,
    start,
    act,
    replay,
    reset,
  } = useMiniGame('penalty');

  const previewLog = ((state as unknown as PenaltyState | null)?.log ?? []);
  const previewShot = previewLog[previewLog.length - 1];
  const playedShotRef = useRef<number | null>(previewShot?.shot ?? null);

  useEffect(() => {
    if (!previewShot || playedShotRef.current === previewShot.shot) {
      return;
    }
    playedShotRef.current = previewShot.shot;
    playSfx(previewShot.goal ? 'goal' : 'save');
  }, [previewShot]);

  if (!session) {
    return (
      <GameStartCard
        meta={meta}
        mode={mode}
        onStart={() => start(mode)}
        onModeChange={setMode}
        loading={starting}
        rules={[
          'Ворота разделены на 9 секторов. Выберите сектор удара.',
          'Normal: вратарь закрывает один случайный сектор. Hard: чаще угадывает.',
          'Серия состоит из 5 ударов. За 5 голов начисляется бонус.',
        ]}
      >
        <div className="flex flex-wrap gap-2">
          <Badge variant="danger">Normal</Badge>
          <Badge variant="gold">Hard</Badge>
          <Badge variant="info">5 ударов</Badge>
        </div>
      </GameStartCard>
    );
  }

  const game = (state as unknown as PenaltyState) ?? null;
  const shots = game?.shots ?? 0;
  const goals = game?.goals ?? 0;
  const lastShot = game?.log?.[game.log.length - 1];
  const accuracy = shots > 0 ? (goals / shots) * 100 : 0;

  if (result) {
    return (
      <GameShell
        title={meta.title}
        subtitle="Серия завершена"
        backTo="/app/games"
      >
        <GameResultPanel
          result={result}
          outcome={
            goals > shots - goals
              ? 'win'
              : goals === shots - goals
                ? 'neutral'
                : 'lose'
          }
          outcomeLabel={
            goals > shots - goals
              ? 'Победа по серии'
              : goals === shots - goals
                ? 'Равная серия'
                : 'Серия проиграна'
          }
          onReplay={() => replay(game?.mode ?? mode)}
          replayLoading={starting}
        >
          <div className="grid grid-cols-3 gap-3 text-center">
            <div>
              <p className="font-display text-2xl font-extrabold text-accent-primary">
                {goals}
              </p>
              <p className="text-[11px] uppercase tracking-wide text-text-muted">
                Голов
              </p>
            </div>
            <div>
              <p className="font-display text-2xl font-extrabold text-red">
                {shots - goals}
              </p>
              <p className="text-[11px] uppercase tracking-wide text-text-muted">
                Сейвов
              </p>
            </div>
            <div>
              <p className="font-display text-2xl font-extrabold text-blue">
                {formatPercent(accuracy)}
              </p>
              <p className="text-[11px] uppercase tracking-wide text-text-muted">
                Точность
              </p>
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  return (
    <GameShell
      title={meta.title}
      subtitle="Выберите сектор для удара"
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex items-center gap-2">
          <Badge variant="success">{game?.mode ?? mode}</Badge>
          <Badge variant="info">
            <Target className="h-3 w-3" />
            <AnimatedNumber value={game?.score ?? 0} duration={600} />
          </Badge>
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-text-primary">
                Серия
              </p>
              <span className="text-xs text-text-secondary">
                {shots} / {game?.max_shots ?? 5}
              </span>
            </div>
            <ProgressBar
              value={shots}
              max={game?.max_shots ?? 5}
              className="mt-3"
            />
            <div className="mt-4 grid grid-cols-2 gap-2 text-center">
              <div className="rounded-xl border border-accent-primary/20 bg-accent-primary/5 py-2.5">
                <p className="font-display text-2xl font-extrabold text-accent-primary">
                  <AnimatedNumber value={goals} duration={500} />
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Голы
                </p>
              </div>
              <div className="rounded-xl border border-red/20 bg-red/5 py-2.5">
                <p className="font-display text-2xl font-extrabold text-red">
                  <AnimatedNumber value={shots - goals} duration={500} />
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Сейвы
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <p className="mb-2 text-sm font-semibold text-text-primary">
              История ударов
            </p>
            <div className="space-y-1.5">
              {(game?.log ?? []).map((shot) => (
                <div
                  key={shot.shot}
                  className="flex items-center justify-between rounded-lg border border-border bg-bg-secondary px-2.5 py-1.5 text-xs"
                >
                  <span className="text-text-muted">#{shot.shot}</span>
                  <span className="text-text-secondary">
                    сектор {shot.sector + 1}
                  </span>
                  <span
                    className={
                      shot.goal
                        ? 'font-semibold text-accent-primary'
                        : 'font-semibold text-red'
                    }
                  >
                    {shot.goal ? 'Гол' : 'Сейв'}
                  </span>
                </div>
              ))}
              {shots === 0 && (
                <p className="text-xs text-text-muted">
                  Ударов пока нет. Выберите сектор на воротах.
                </p>
              )}
            </div>
          </div>
        </div>
      }
    >
      <div className="relative overflow-hidden rounded-3xl border border-border bg-gradient-to-b from-[#0d2018] to-bg-primary p-4 sm:p-6">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-32 bg-gradient-to-b from-white/5 to-transparent" />
        <div className="relative mx-auto max-w-2xl">
          <div className="relative overflow-hidden rounded-t-2xl border-x-4 border-t-4 border-white/70 bg-[#0b1712] p-2 sm:p-3">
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
                    disabled={acting || Boolean(game?.finished)}
                    onClick={() => void act('shoot', { sector: index })}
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
                    rotate: 540,
                  }}
                  transition={{ duration: 0.42, ease: [0.16, 1, 0.3, 1] }}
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
                  transition={{ duration: 0.38, ease: [0.16, 1, 0.3, 1] }}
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
                    }%, rgba(72,213,151,0.45), transparent 38%)`,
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
            {shots >= (game?.max_shots ?? 5)
              ? 'Серия завершена'
              : `Удар ${shots + 1} из ${game?.max_shots ?? 5}`}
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
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </GameShell>
  );
}
