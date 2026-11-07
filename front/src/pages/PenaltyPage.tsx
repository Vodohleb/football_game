import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import {
  Crosshair,
  Goal,
  Home,
  RotateCcw,
  Settings2,
  Shield,
  Target,
  X,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { PenaltyDifficultyStars } from '@/components/games/penalty/PenaltyDifficultyStars';
import { PenaltySetup } from '@/components/games/penalty/PenaltySetup';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { GAME_META } from '@/constants/games';
import {
  penaltyDifficultyMeta,
  readStoredPenaltyDifficulty,
  storePenaltyDifficulty,
  type PenaltyDifficulty,
} from '@/constants/penaltyDifficulty';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playSfx, startAmbience, stopAmbience } from '@/services/soundService';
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
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
  const meta = GAME_META.penalty;
  const [difficulty, setDifficulty] = useState<PenaltyDifficulty>(
    readStoredPenaltyDifficulty,
  );
  const {
    session,
    state,
    result,
    starting,
    startError,
    clearStartError,
    acting,
    start,
    act,
    reset,
  } = useMiniGame('penalty');

  const game = (state as unknown as PenaltyState | null) ?? null;
  const activeDifficulty = penaltyDifficultyMeta(
    game?.difficulty ?? session?.mode ?? difficulty,
  );
  const activeKey = activeDifficulty.key;

  const previewLog = game?.log ?? [];
  const previewShot = previewLog[previewLog.length - 1];
  const playedShotRef = useRef<number | null>(previewShot?.shot ?? null);

  useEffect(() => {
    if (!previewShot || playedShotRef.current === previewShot.shot) {
      return;
    }
    playedShotRef.current = previewShot.shot;
    if (previewShot.goal) {
      playSfx('net');
      const timer = window.setTimeout(() => playSfx('goal'), 110);
      return () => window.clearTimeout(timer);
    }
    playSfx('save');
  }, [previewShot]);

  const isPlaying = Boolean(session) && !result;

  useEffect(() => {
    if (!isPlaying) {
      stopAmbience();
      return;
    }
    startAmbience();
    return () => stopAmbience();
  }, [isPlaying]);

  const handleDifficultyChange = (value: PenaltyDifficulty) => {
    setDifficulty(value);
    storePenaltyDifficulty(value);
    clearStartError();
  };

  const handleStart = () => {
    storePenaltyDifficulty(difficulty);
    start(difficulty);
  };

  const handleReplay = () => {
    storePenaltyDifficulty(activeKey);
    start(activeKey);
  };

  const handleExit = () => {
    reset();
    navigate('/app/games');
  };

  if (!session) {
    return (
      <PenaltySetup
        difficulty={difficulty}
        onDifficultyChange={handleDifficultyChange}
        onStart={handleStart}
        starting={starting}
        error={startError}
      />
    );
  }

  if (result) {
    const finalMeta = penaltyDifficultyMeta(
      (result.result_data.difficulty as string | undefined) ??
        game?.difficulty ??
        session.mode,
    );
    const finalGoals = Number(
      result.result_data.goals ?? game?.goals ?? 0,
    );
    const finalShots = Number(
      result.result_data.shots ?? game?.shots ?? 0,
    );
    const finalSaves = Number(
      result.result_data.saves ?? finalShots - finalGoals,
    );
    const finalAccuracy = Number(
      result.result_data.accuracy ??
        (finalShots ? (finalGoals / finalShots) * 100 : 0),
    );
    const outcome =
      finalGoals > finalSaves
        ? 'win'
        : finalGoals === finalSaves
          ? 'neutral'
          : 'lose';

    return (
      <GameShell
        title={meta.title}
        subtitle="Серия завершена"
        backTo="/app/games"
      >
        <GameResultPanel
          result={result}
          outcome={outcome}
          outcomeLabel={
            outcome === 'win'
              ? 'Победа по серии'
              : outcome === 'neutral'
                ? 'Равная серия'
                : 'Серия проиграна'
          }
          actions={
            <div className="flex flex-col gap-2 sm:flex-row">
              <Button
                fullWidth
                onClick={handleReplay}
                loading={starting}
                leftIcon={<RotateCcw className="h-4 w-4" />}
              >
                Повторить матч
              </Button>
              <Button
                fullWidth
                variant="secondary"
                onClick={reset}
                leftIcon={<Settings2 className="h-4 w-4" />}
              >
                Изменить сложность
              </Button>
              <Button
                fullWidth
                variant="ghost"
                onClick={handleExit}
                leftIcon={<Home className="h-4 w-4" />}
                className="border border-border-strong"
              >
                В каталог
              </Button>
            </div>
          }
        >
          <div className="space-y-3">
            <div
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border px-3 py-2"
              style={{
                borderColor: `${finalMeta.color}55`,
                background: finalMeta.soft,
              }}
            >
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-text-muted">
                  Сложность
                </span>
                <span
                  className="text-sm font-extrabold"
                  style={{ color: finalMeta.color }}
                >
                  {finalMeta.label}
                </span>
              </div>
              <PenaltyDifficultyStars
                stars={finalMeta.stars}
                color={finalMeta.color}
                size="md"
              />
            </div>

            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-xl border border-accent-primary/25 bg-accent-primary/10 py-2.5">
                <p className="font-display text-2xl font-extrabold text-accent-primary">
                  {finalGoals}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Голов
                </p>
              </div>
              <div className="rounded-xl border border-red/25 bg-red/10 py-2.5">
                <p className="font-display text-2xl font-extrabold text-red">
                  {finalSaves}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Сейвов
                </p>
              </div>
              <div className="rounded-xl border border-blue/25 bg-blue/10 py-2.5">
                <p className="font-display text-2xl font-extrabold text-blue">
                  {formatPercent(finalAccuracy)}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Точность
                </p>
              </div>
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  const shots = game?.shots ?? 0;
  const goals = game?.goals ?? 0;
  const saves = game?.saves ?? shots - goals;
  const lastShot = game?.log?.[game.log.length - 1];
  const keeperSpeed = game?.keeper_speed ?? activeDifficulty.keeperSpeed;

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
          <span
            className="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-extrabold uppercase tracking-wide"
            style={{
              borderColor: `${activeDifficulty.color}66`,
              background: activeDifficulty.soft,
              color: activeDifficulty.color,
            }}
          >
            {activeDifficulty.label}
            <PenaltyDifficultyStars
              stars={activeDifficulty.stars}
              color={activeDifficulty.color}
              className="ml-0.5"
            />
          </span>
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
                  <AnimatedNumber value={saves} duration={500} />
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Сейвы
                </p>
              </div>
            </div>
          </div>

          <div
            className="rounded-2xl border p-4"
            style={{
              borderColor: `${activeDifficulty.color}44`,
              background: activeDifficulty.soft,
            }}
          >
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-semibold text-text-primary">
                Сложность
              </p>
              <PenaltyDifficultyStars
                stars={activeDifficulty.stars}
                color={activeDifficulty.color}
              />
            </div>
            <p className="mt-1 text-xs font-bold" style={{ color: activeDifficulty.color }}>
              {activeDifficulty.label}
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-text-secondary">
              {activeDifficulty.keeper}
            </p>
          </div>

          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <p className="mb-2 text-sm font-semibold text-text-primary">
              История ударов
            </p>
            <div className="space-y-1.5">
              {(game?.log ?? []).map((shot) => (
                <div
                  key={shot.shot}
                  className="flex items-center justify-between gap-2 rounded-lg border border-border bg-bg-secondary px-2.5 py-1.5 text-xs"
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
                    onClick={() => {
                      playSfx('kick');
                      void act('shoot', { sector: index });
                    }}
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
                    }%, rgba(53,227,160,0.45), transparent 38%)`,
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
