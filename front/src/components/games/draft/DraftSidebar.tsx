import {
  CheckCircle2,
  Circle,
  Flag,
  Gauge,
  Layers3,
  Shield,
  Sparkles,
  Trophy,
  XCircle,
} from 'lucide-react';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { Badge } from '@/components/ui/Badge';
import { ProgressBar } from '@/components/ui/ProgressBar';
import type { DraftState } from '@/types/api';
import { cn } from '@/utils/cn';
import { chemistryTone } from '@/utils/draft';
import { formatNumber } from '@/utils/format';

const LINE_LABELS: { key: keyof DraftState['line_ratings']; label: string }[] = [
  { key: 'attack', label: 'Атака' },
  { key: 'midfield', label: 'Полузащита' },
  { key: 'defense', label: 'Защита' },
  { key: 'goalkeeper', label: 'Вратарь' },
];

interface DraftSidebarProps {
  state: DraftState;
  className?: string;
}

export function DraftSidebar({ state, className }: DraftSidebarProps) {
  const tone = chemistryTone(state.chemistry);

  return (
    <div className={cn('space-y-3', className)}>
      <div className="rounded-2xl border border-border bg-bg-card p-4">
        <div className="flex items-center justify-between">
          <p className="text-sm font-semibold text-text-primary">Прогресс драфта</p>
          <span className="text-xs text-text-secondary">
            {state.picks.length}/{state.total_rounds}
          </span>
        </div>
        <ProgressBar
          value={state.picks.length}
          max={Math.max(1, state.total_rounds)}
          className="mt-3"
        />
        <div className="mt-3 flex flex-wrap gap-1.5">
          <Badge variant="info">{state.formation}</Badge>
          <Badge variant="default">{state.difficulty_label}</Badge>
          {state.challenge_title && (
            <Badge variant="purple">{state.challenge_title}</Badge>
          )}
        </div>
        {state.challenge_description && (
          <p className="mt-2 text-[11px] leading-relaxed text-text-muted">
            {state.challenge_description}
          </p>
        )}
      </div>

      <div className="rounded-2xl border border-border bg-bg-card p-4">
        <div className="flex items-center justify-between">
          <p className="flex items-center gap-1.5 text-sm font-semibold text-text-primary">
            <Gauge className="h-4 w-4 text-accent-primary" />
            Chemistry
          </p>
          <span className={cn('font-score text-2xl font-bold', tone.color)}>
            {state.chemistry}
          </span>
        </div>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-bg-hover">
          <div
            className={cn('h-full rounded-full bg-gradient-to-r', tone.bar)}
            style={{ width: `${Math.min(100, state.chemistry)}%` }}
          />
        </div>
        <p className="mt-1.5 text-[10px] font-semibold uppercase tracking-wide text-text-muted">
          {tone.label} сыгранность
        </p>

        <div className="mt-4 grid grid-cols-2 gap-2">
          <div className="rounded-xl border border-border bg-bg-secondary px-3 py-2">
            <p className="flex items-center gap-1 text-[9px] uppercase tracking-wide text-text-muted">
              <Trophy className="h-3 w-3" />
              Overall
            </p>
            <p className="mt-0.5 font-score text-xl font-bold text-text-primary">
              {state.overall_rating}
            </p>
          </div>
          <div className="rounded-xl border border-border bg-bg-secondary px-3 py-2">
            <p className="flex items-center gap-1 text-[9px] uppercase tracking-wide text-text-muted">
              <Sparkles className="h-3 w-3" />
              Средний OVR
            </p>
            <p className="mt-0.5 font-score text-xl font-bold text-text-primary">
              {state.average_ovr.toFixed(1)}
            </p>
          </div>
        </div>

        <div className="mt-3 space-y-2">
          {LINE_LABELS.map((line) => (
            <div key={line.key}>
              <div className="flex justify-between text-[10px] text-text-secondary">
                <span>{line.label}</span>
                <span className="font-score font-bold text-text-primary">
                  {state.line_ratings[line.key]}
                </span>
              </div>
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-bg-hover">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-blue to-accent-primary"
                  style={{ width: `${state.line_ratings[line.key]}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-2xl border border-border bg-bg-card p-4">
        <p className="flex items-center gap-1.5 text-sm font-semibold text-text-primary">
          <Shield className="h-4 w-4 text-gold" />
          Капитан
        </p>
        {state.captain ? (
          <div className="mt-3 flex items-center gap-3">
            <div className="w-16 shrink-0">
              <PlayerCard
                card={state.captain}
                size="xs"
                showStats={false}
                interactive={false}
              />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-bold text-text-primary">
                {state.captain.player_name}
              </p>
              <p className="mt-0.5 text-[11px] font-semibold text-gold">
                {state.captain.captain_bonus_label}
              </p>
              <p className="mt-1 line-clamp-2 text-[10px] leading-snug text-text-muted">
                {state.captain.captain_bonus_description}
              </p>
            </div>
          </div>
        ) : (
          <p className="mt-2 text-xs text-text-muted">Капитан не выбран</p>
        )}
      </div>

      {state.conditions.length > 0 && (
        <div className="rounded-2xl border border-border bg-bg-card p-4">
          <p className="flex items-center gap-1.5 text-sm font-semibold text-text-primary">
            <Flag className="h-4 w-4 text-purple" />
            Условия испытания
          </p>
          <div className="mt-3 space-y-2">
            {state.conditions.map((condition) => (
              <div
                key={condition.code}
                className="flex items-start gap-2 text-[11px]"
              >
                {condition.passed ? (
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent-primary" />
                ) : state.picks.length >= state.total_rounds ? (
                  <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-red" />
                ) : (
                  <Circle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-text-muted" />
                )}
                <div className="min-w-0">
                  <p className="font-semibold text-text-primary">{condition.title}</p>
                  <p className="text-text-muted">
                    {condition.value} / {condition.target}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-2xl border border-border bg-bg-card p-4">
        <p className="flex items-center gap-1.5 text-sm font-semibold text-text-primary">
          <Layers3 className="h-4 w-4 text-blue" />
          Счёт
        </p>
        <p className="mt-1 font-score text-2xl font-bold text-accent-primary">
          {formatNumber(state.score)}
        </p>
        <p className="text-[10px] text-text-muted">
          Позиционные совпадения: {state.position_matches}/{Math.max(1, state.picks.length)}
        </p>
      </div>
    </div>
  );
}
