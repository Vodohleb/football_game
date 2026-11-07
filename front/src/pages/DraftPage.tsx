import { useQuery } from '@tanstack/react-query';
import { LayoutGroup, motion } from 'framer-motion';
import {
  CheckCircle2,
  Layers3,
  Share2,
  Shield,
  Sparkles,
  Trophy,
} from 'lucide-react';
import { useState } from 'react';

import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { CardPlaceholder, PlayerCard } from '@/components/cards/PlayerCard';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { GAME_META } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { squadService } from '@/services/squadService';
import { notify } from '@/stores/notificationStore';
import type { DraftState } from '@/types/api';
import { formatNumber } from '@/utils/format';

const DEFAULT_FORMATION = '4-3-3';

const DEFENDERS = new Set(['LB', 'CB', 'RB', 'LWB', 'RWB']);
const MIDFIELDERS = new Set(['CDM', 'CM', 'CAM', 'LM', 'RM']);
const ATTACKERS = new Set(['LW', 'RW', 'ST', 'CF']);

function positionGroup(position: string): string {
  if (position === 'GK') return 'gk';
  if (DEFENDERS.has(position)) return 'def';
  if (MIDFIELDERS.has(position)) return 'mid';
  if (ATTACKERS.has(position)) return 'atk';
  return 'mid';
}

const GROUP_TOP: Record<string, number> = {
  atk: 12,
  mid: 42,
  def: 70,
  gk: 88,
};

function optionsLabel(count: number): string {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) {
    return `${count} вариант`;
  }
  if ([2, 3, 4].includes(mod10) && ![12, 13, 14].includes(mod100)) {
    return `${count} варианта`;
  }
  return `${count} вариантов`;
}

function buildSlotLayout(positions: string[]) {
  const counts = new Map<string, number>();
  const seen = new Map<string, number>();
  positions.forEach((position) => {
    const group = positionGroup(position);
    counts.set(group, (counts.get(group) ?? 0) + 1);
  });
  return positions.map((position) => {
    const group = positionGroup(position);
    const total = counts.get(group) ?? 1;
    const index = seen.get(group) ?? 0;
    seen.set(group, index + 1);
    const step = total > 1 ? 70 / (total + 1) : 0;
    const left = total > 1 ? 15 + step * (index + 1) : 50;
    return {
      top: `${GROUP_TOP[group] ?? 50}%`,
      left: `${left}%`,
    };
  });
}

export default function DraftPage() {
  useDocumentTitle('Draft Challenge');
  const meta = GAME_META.draft;
  const [mode, setMode] = useState(meta.defaultMode);
  const [formation, setFormation] = useState(DEFAULT_FORMATION);
  const [pendingCardId, setPendingCardId] = useState<string | null>(null);
  const formationsQuery = useQuery({
    queryKey: ['formations'],
    queryFn: squadService.formations,
    staleTime: 10 * 60_000,
  });
  const formations = formationsQuery.data ?? [];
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
  } = useMiniGame('draft');

  if (!session) {
    return (
      <GameStartCard
        meta={meta}
        mode={mode}
        onModeChange={setMode}
        onStart={() => start(mode, formation)}
        loading={starting}
        rules={[
          'Выберите схему: сервер сформирует 11 позиций и предложит три карточки на каждую.',
          'Выбор изменить нельзя: состав формируется последовательно.',
          'Итоговый рейтинг учитывает OVR, соответствие позиции и баланс состава.',
        ]}
      >
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2">
            <Badge variant="success">Classic</Badge>
            <Badge variant="info">Daily</Badge>
            <Badge variant="purple">11 позиций</Badge>
          </div>
          <div>
            <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-text-muted">
              <Shield className="h-3.5 w-3.5" />
              Схема
            </p>
            <div className="flex flex-wrap gap-2">
              {(formations.length > 0
                ? formations
                : [
                    {
                      code: '4-3-3',
                      name: '4-3-3',
                      slots: [],
                    },
                  ]
              ).map((item) => (
                <button
                  key={item.code}
                  type="button"
                  onClick={() => setFormation(item.code)}
                  className={`rounded-xl border px-3 py-2 text-sm font-semibold transition-colors ${
                    formation === item.code
                      ? 'border-accent-primary/50 bg-accent-primary/10 text-accent-primary'
                      : 'border-border bg-bg-secondary text-text-secondary hover:border-accent-primary/30'
                  }`}
                >
                  {item.name || item.code}
                </button>
              ))}
            </div>
            <p className="mt-2 text-[11px] text-text-muted">
              Выбрана схема {formation}. Состав из 11 игроков.
            </p>
          </div>
        </div>
      </GameStartCard>
    );
  }

  const draft = (state as unknown as DraftState) ?? null;
  const picks = draft?.picks ?? [];
  const positionList = draft?.positions ?? [];
  const slotIds = draft?.slot_ids ?? [];
  const slotLayout = buildSlotLayout(positionList);
  const activeIndex = draft ? Math.min(draft.round, positionList.length - 1) : 0;
  const totalRating = picks.reduce((sum, pick) => sum + pick.overall_rating, 0);
  const average = picks.length > 0 ? totalRating / picks.length : 0;

  if (result) {
    const resultPicks =
      (result.result_data.picks as typeof picks | undefined) ?? picks;
    return (
      <GameShell
        title={meta.title}
        subtitle="Результат драфта"
        backTo="/app/games"
      >
        <GameResultPanel
          result={result}
          outcome={resultPicks.length >= positionList.length ? 'win' : 'neutral'}
          outcomeLabel={
            resultPicks.length >= positionList.length
              ? 'Состав собран'
              : 'Драфт завершён'
          }
          onReplay={() =>
            replay(
              draft?.mode ?? mode,
              draft?.formation ?? formation,
            )
          }
          replayLoading={starting}
        >
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold text-text-primary">
                Собранный состав
              </p>
              <div className="flex items-center gap-3 text-xs">
                <span className="text-text-secondary">
                  Средний OVR:{' '}
                  <span className="font-bold text-accent-primary">
                    {average.toFixed(1)}
                  </span>
                </span>
                <span className="text-text-muted">
                  {draft?.formation ?? formation} · {resultPicks.length} /{' '}
                  {positionList.length} позиций
                </span>
              </div>
            </div>
            <div className="pitch-premium relative min-h-[380px] overflow-hidden rounded-2xl border border-white/10 p-4 sm:min-h-[440px]">
              <div className="pointer-events-none absolute inset-3 rounded-2xl border border-white/15" />
              <div className="pointer-events-none absolute left-1/2 top-3 h-16 w-36 -translate-x-1/2 rounded-b-2xl border border-white/15 sm:h-20 sm:w-48" />
              <div className="pointer-events-none absolute bottom-3 left-1/2 h-16 w-36 -translate-x-1/2 rounded-t-2xl border border-white/15 sm:h-20 sm:w-48" />
              <div className="pointer-events-none absolute left-1/2 top-1/2 h-20 w-20 -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/15 sm:h-24 sm:w-24" />
              {resultPicks.map((pick, index) => {
                const coords =
                  buildSlotLayout(resultPicks.map((item) => item.slot_position))[
                    index
                  ] ?? { top: `${20 + index * 6}%`, left: '50%' };
                const isBest =
                  pick.overall_rating ===
                  Math.max(...resultPicks.map((item) => item.overall_rating));
                return (
                  <motion.div
                    key={pick.card_id}
                    initial={{ opacity: 0, scale: 0.6, y: 12 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    transition={{
                      delay: 0.1 + index * 0.055,
                      type: 'spring',
                      stiffness: 260,
                      damping: 22,
                    }}
                    className="absolute w-[26%] min-w-16 max-w-28 -translate-x-1/2 -translate-y-1/2 sm:w-24"
                    style={coords}
                  >
                    <div
                      className={
                        isBest
                          ? 'rounded-[1.1rem] ring-1 ring-gold/70 shadow-[0_0_28px_-8px_rgba(242,199,106,0.65)]'
                          : ''
                      }
                    >
                      <PlayerCard card={pick} size="xs" showStats={false} interactive={false} />
                    </div>
                    <p className="mt-1 text-center text-[9px] font-bold uppercase tracking-wider text-white/50">
                      {pick.slot_position}
                    </p>
                    {isBest && (
                      <span className="absolute -right-1 -top-1 flex items-center gap-0.5 rounded-full bg-gold px-1.5 py-0.5 text-[7px] font-extrabold uppercase tracking-wide text-[#2a1d00] shadow">
                        <Sparkles className="h-2 w-2" />
                        MVP
                      </span>
                    )}
                  </motion.div>
                );
              })}
            </div>
            <div className="flex justify-end">
              <Button
                size="sm"
                variant="ghost"
                leftIcon={<Share2 className="h-3.5 w-3.5" />}
                onClick={async () => {
                  const text = `Мой драфт в Football Arena: ${formatNumber(
                    result.score,
                  )} очков, средний OVR ${average.toFixed(1)}.`;
                  try {
                    if (navigator.share) {
                      await navigator.share({ title: 'Football Arena', text });
                    } else {
                      await navigator.clipboard.writeText(text);
                      notify.success('Результат скопирован');
                    }
                  } catch {
                    notify.info('Результат драфта', text);
                  }
                }}
              >
                Поделиться результатом
              </Button>
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  return (
    <GameShell
      title={meta.title}
      subtitle={`${draft?.formation ?? formation} · выбор ${Math.min(
        (draft?.round ?? 0) + 1,
        positionList.length,
      )} из ${positionList.length}`}
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex items-center gap-2">
          <Badge variant="success">{draft?.mode ?? mode}</Badge>
          <Badge variant="info">
            <Trophy className="h-3 w-3" />
            {formatNumber(draft?.score ?? 0)}
          </Badge>
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-text-primary">
                Прогресс драфта
              </p>
              <span className="text-xs text-text-secondary">
                {picks.length}/{positionList.length}
              </span>
            </div>
            <ProgressBar
              value={picks.length}
              max={positionList.length}
              className="mt-3"
            />
            <div className="mt-4 space-y-1.5">
              {positionList.map((position, index) => {
                const pick = picks[index];
                const current = index === activeIndex && !draft?.finished;
                return (
                  <div
                    key={`${position}-${index}`}
                    className={`flex items-center justify-between rounded-lg border px-2.5 py-1.5 text-xs ${
                      current
                        ? 'border-accent-primary/40 bg-accent-primary/10 text-accent-primary'
                        : 'border-border bg-bg-secondary text-text-secondary'
                    }`}
                  >
                    <span className="font-semibold">{position}</span>
                    <span className="truncate pl-2 text-right">
                      {pick ? pick.player_name : current ? 'Выбираем...' : '—'}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <p className="text-sm font-semibold text-text-primary">
              Средний OVR
            </p>
            <p className="mt-1 font-display text-3xl font-extrabold text-accent-primary">
              {average.toFixed(1)}
            </p>
            <p className="mt-1 text-xs text-text-secondary">
              Сумма рейтингов: {formatNumber(totalRating)}
            </p>
          </div>
        </div>
      }
    >
      <LayoutGroup id="draft-flow">
      <div className="space-y-4">
        <div className="pitch-premium relative min-h-[430px] overflow-hidden rounded-3xl border border-white/10 p-4 sm:min-h-[480px]">
          <div className="pointer-events-none absolute inset-3 rounded-2xl border border-white/15" />
          <div className="pointer-events-none absolute left-1/2 top-3 h-20 w-40 -translate-x-1/2 rounded-b-2xl border border-white/15 sm:h-24 sm:w-56" />
          <div className="pointer-events-none absolute bottom-3 left-1/2 h-20 w-40 -translate-x-1/2 rounded-t-2xl border border-white/15 sm:h-24 sm:w-56" />
          <div className="pointer-events-none absolute left-1/2 top-1/2 h-24 w-24 -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/15 sm:h-28 sm:w-28" />

          {positionList.map((position, index) => {
            const coords = slotLayout[index] ?? {
              top: `${20 + index * 7}%`,
              left: '50%',
            };
            const pick = picks[index];
            const current = index === activeIndex && !draft?.finished;
            return (
              <div
                key={slotIds[index] ?? `${position}-${index}`}
                className={`absolute w-[28%] min-w-20 max-w-36 -translate-x-1/2 -translate-y-1/2 sm:w-32 ${
                  current ? 'animate-pulse-ring rounded-2xl' : ''
                }`}
                style={coords}
              >
                {pick ? (
                  <motion.div
                    layoutId={`draft-card-${pick.card_id}`}
                    transition={{ type: 'spring', stiffness: 300, damping: 28 }}
                  >
                    <PlayerCard card={pick} size="xs" showStats={false} />
                  </motion.div>
                ) : (
                  <CardPlaceholder position={position} className="h-24 sm:h-28" />
                )}
                {pick && (
                  <p className="mt-1 text-center text-[9px] font-bold uppercase tracking-wider text-white/50">
                    {position}
                  </p>
                )}
              </div>
            );
          })}
        </div>

        <div className="rounded-2xl border border-border bg-bg-card p-4 sm:p-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Layers3 className="h-4 w-4 text-accent-primary" />
              <p className="text-sm font-bold text-text-primary">
                Выберите карточку на позицию{' '}
                <span className="text-accent-primary">
                  {positionList[activeIndex]}
                </span>
              </p>
            </div>
            <span className="text-xs text-text-muted">
              {optionsLabel(draft?.options.length ?? 0)}
            </span>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {(draft?.options ?? []).map((option, index) => (
              <motion.div
                key={option.card_id}
                layoutId={
                  pendingCardId === option.card_id
                    ? `draft-card-${option.card_id}`
                    : undefined
                }
                initial={{ opacity: 0, y: 10 }}
                animate={{
                  opacity:
                    pendingCardId && pendingCardId !== option.card_id
                      ? 0.45
                      : 1,
                  y: 0,
                }}
                transition={{ delay: index * 0.06 }}
                className="relative"
              >
                {pendingCardId === option.card_id && (
                  <motion.span
                    layoutId={`draft-glow-${option.card_id}`}
                    className="pointer-events-none absolute -inset-1 rounded-[1.4rem] bg-accent-primary/15 blur-md"
                  />
                )}
                <PlayerCard
                  card={option}
                  size="sm"
                  selected={pendingCardId === option.card_id}
                  disabled={
                    acting || Boolean(draft?.finished) || pendingCardId !== null
                  }
                  onClick={async () => {
                    setPendingCardId(option.card_id);
                    await new Promise((resolve) =>
                      window.setTimeout(resolve, 220),
                    );
                    await act('pick', { card_id: option.card_id });
                    setPendingCardId(null);
                  }}
                />
              </motion.div>
            ))}
            {(draft?.options?.length ?? 0) === 0 && (
              <p className="col-span-full flex items-center gap-2 rounded-xl border border-accent-primary/20 bg-accent-primary/5 px-3 py-3 text-sm text-accent-primary">
                <CheckCircle2 className="h-4 w-4" />
                Все позиции заполнены. Завершаем драфт...
              </p>
            )}
          </div>
        </div>
      </div>
      </LayoutGroup>
    </GameShell>
  );
}
