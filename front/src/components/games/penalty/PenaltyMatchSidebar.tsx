import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { PenaltyDifficultyStars } from '@/components/games/penalty/PenaltyDifficultyStars';
import type { PenaltyDifficultyMeta } from '@/constants/penaltyDifficulty';
import type { PenaltyShot } from '@/types/api';

interface PenaltyMatchSidebarProps {
  shots: number;
  maxShots: number;
  goals: number;
  saves: number;
  streak: number;
  bestStreak: number;
  keeperGuesses: number;
  keeperGuessesCorrect: number;
  log: PenaltyShot[];
  difficulty: PenaltyDifficultyMeta;
}

export function PenaltyMatchSidebar({
  shots,
  maxShots,
  goals,
  saves,
  streak,
  bestStreak,
  keeperGuesses,
  keeperGuessesCorrect,
  log,
  difficulty,
}: PenaltyMatchSidebarProps) {
  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-border bg-bg-card p-4">
        <div className="flex items-center justify-between">
          <p className="text-sm font-semibold text-text-primary">Серия</p>
          <span className="text-xs text-text-secondary">
            {shots} / {maxShots}
          </span>
        </div>
        <ProgressBar value={shots} max={maxShots} className="mt-3" />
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
        <div className="mt-2 grid grid-cols-2 gap-2 text-center">
          <div className="rounded-xl border border-gold/20 bg-gold/5 py-2">
            <p className="font-score text-lg font-bold text-gold">{streak}</p>
            <p className="text-[9px] uppercase tracking-wide text-text-muted">
              Текущая серия
            </p>
          </div>
          <div className="rounded-xl border border-purple/20 bg-purple/5 py-2">
            <p className="font-score text-lg font-bold text-purple">
              {keeperGuessesCorrect}/{keeperGuesses}
            </p>
            <p className="text-[9px] uppercase tracking-wide text-text-muted">
              Прогнозы вратаря
            </p>
          </div>
        </div>
        <p className="mt-1.5 text-[10px] text-text-muted">
          Лучшая серия: {bestStreak}
        </p>
      </div>

      <div
        className="rounded-2xl border p-4"
        style={{
          borderColor: `${difficulty.color}44`,
          background: difficulty.soft,
        }}
      >
        <div className="flex items-center justify-between gap-2">
          <p className="text-sm font-semibold text-text-primary">Сложность</p>
          <PenaltyDifficultyStars
            stars={difficulty.stars}
            color={difficulty.color}
          />
        </div>
        <p className="mt-1 text-xs font-bold" style={{ color: difficulty.color }}>
          {difficulty.label}
        </p>
        <p className="mt-1 text-[11px] leading-relaxed text-text-secondary">
          {difficulty.keeper}
        </p>
      </div>

      <div className="rounded-2xl border border-border bg-bg-card p-4">
        <p className="mb-2 text-sm font-semibold text-text-primary">
          История ударов
        </p>
        <div className="space-y-1.5">
          {log.map((shot) => (
            <div
              key={shot.shot}
              className="flex items-center justify-between gap-2 rounded-lg border border-border bg-bg-secondary px-2.5 py-1.5 text-xs"
            >
              <span className="text-text-muted">#{shot.shot}</span>
              <span className="text-text-secondary">
                сектор {shot.sector + 1}
              </span>
              {shot.keeper_guess_correct && (
                <span className="rounded bg-gold/15 px-1 text-[9px] font-bold text-gold">
                  +40
                </span>
              )}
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
  );
}
