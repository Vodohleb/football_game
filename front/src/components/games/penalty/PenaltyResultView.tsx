import { Home, RotateCcw, Settings2 } from 'lucide-react';

import {
  GameResultPanel,
  type GameOutcome,
} from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { PenaltyDifficultyStars } from '@/components/games/penalty/PenaltyDifficultyStars';
import { Button } from '@/components/ui/Button';
import type { PenaltyDifficultyMeta } from '@/constants/penaltyDifficulty';
import type { GameResult } from '@/types/api';
import { formatPercent } from '@/utils/format';

interface PenaltyResultViewProps {
  result: GameResult;
  difficulty: PenaltyDifficultyMeta;
  goals: number;
  saves: number;
  accuracy: number;
  bestStreak: number;
  keeperGuesses: number;
  keeperGuessesCorrect: number;
  starting: boolean;
  onReplay: () => void;
  onChangeDifficulty: () => void;
  onExit: () => void;
}

export function PenaltyResultView({
  result,
  difficulty,
  goals,
  saves,
  accuracy,
  bestStreak,
  keeperGuesses,
  keeperGuessesCorrect,
  starting,
  onReplay,
  onChangeDifficulty,
  onExit,
}: PenaltyResultViewProps) {
  const outcome: GameOutcome =
    goals > saves ? 'win' : goals === saves ? 'neutral' : 'lose';

  return (
    <GameShell
      title="Penalty Shootout"
      subtitle="Серия завершена"
      backTo="/app/games"
    >
      <GameResultPanel
        result={result}
        outcome={outcome}
        outcomeLabel={
          outcome === 'win'
            ? `Серия ${goals}:${saves} в вашу пользу`
            : outcome === 'neutral'
              ? `Серия ${goals}:${saves}`
              : `Серия ${goals}:${saves} в пользу вратаря`
        }
        actions={
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button
              fullWidth
              onClick={onReplay}
              loading={starting}
              leftIcon={<RotateCcw className="h-4 w-4" />}
            >
              Повторить матч
            </Button>
            <Button
              fullWidth
              variant="secondary"
              onClick={onChangeDifficulty}
              leftIcon={<Settings2 className="h-4 w-4" />}
            >
              Изменить сложность
            </Button>
            <Button
              fullWidth
              variant="ghost"
              onClick={onExit}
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
              borderColor: `${difficulty.color}55`,
              background: difficulty.soft,
            }}
          >
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-text-muted">
                Сложность
              </span>
              <span
                className="text-sm font-extrabold"
                style={{ color: difficulty.color }}
              >
                {difficulty.label}
              </span>
            </div>
            <PenaltyDifficultyStars
              stars={difficulty.stars}
              color={difficulty.color}
              size="md"
            />
          </div>

          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl border border-accent-primary/25 bg-accent-primary/10 py-2.5">
              <p className="font-display text-2xl font-extrabold text-accent-primary">
                {goals}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Голов
              </p>
            </div>
            <div className="rounded-xl border border-red/25 bg-red/10 py-2.5">
              <p className="font-display text-2xl font-extrabold text-red">
                {saves}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Сейвов
              </p>
            </div>
            <div className="rounded-xl border border-blue/25 bg-blue/10 py-2.5">
              <p className="font-display text-2xl font-extrabold text-blue">
                {formatPercent(accuracy)}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Точность
              </p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl border border-gold/25 bg-gold/10 py-2.5">
              <p className="font-display text-2xl font-extrabold text-gold">
                {bestStreak}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Лучшая серия
              </p>
            </div>
            <div className="rounded-xl border border-purple/25 bg-purple/10 py-2.5">
              <p className="font-display text-2xl font-extrabold text-purple">
                {keeperGuessesCorrect}/{keeperGuesses}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Прогнозы вратаря
              </p>
            </div>
            <div className="rounded-xl border border-border bg-bg-secondary py-2.5">
              <p className="font-display text-2xl font-extrabold text-text-primary">
                {keeperGuesses ? Math.round((keeperGuessesCorrect / keeperGuesses) * 100) : 0}%
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Точность прогнозов
              </p>
            </div>
          </div>
        </div>
      </GameResultPanel>
    </GameShell>
  );
}
