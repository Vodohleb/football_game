import { useQuery } from '@tanstack/react-query';
import { LayoutGroup, motion } from 'framer-motion';
import {
  CheckCircle2,
  Crown,
  Layers3,
  Share2,
  Shield,
  Sparkles,
  Target,
  Trophy,
  Users,
  Zap,
} from 'lucide-react';
import { useMemo, useState } from 'react';

import { DraftCaptainPicker } from '@/components/games/draft/DraftCaptainPicker';
import { DraftHistory } from '@/components/games/draft/DraftHistory';
import { DraftPitch } from '@/components/games/draft/DraftPitch';
import { DraftSidebar } from '@/components/games/draft/DraftSidebar';
import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { LoadingScreen } from '@/components/feedback/LoadingScreen';
import { PlayerCard } from '@/components/cards/PlayerCard';
import { GAME_META } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { gameService } from '@/services/gameService';
import { squadService } from '@/services/squadService';
import { notify } from '@/stores/notificationStore';
import type {
  DraftCaptainOption,
  DraftChemistryLink,
  DraftCondition,
  DraftLineRatings,
  DraftPick,
  DraftState,
} from '@/types/api';
import { cn } from '@/utils/cn';
import { chemistryTone, MODE_LABELS } from '@/utils/draft';
import { formatNumber } from '@/utils/format';

const DEFAULT_FORMATION = '4-3-3';

const DIFFICULTY_FALLBACK = [
  { code: 'easy', label: 'Лёгкая', description: 'Меньше риск, ниже награда.' },
  { code: 'medium', label: 'Средняя', description: 'Стандартный баланс.' },
  { code: 'hard', label: 'Сложная', description: 'Максимальная награда.' },
];

const CHALLENGE_FALLBACK = [
  {
    code: 'premier_league',
    title: 'Только АПЛ',
    description: 'Все 11 футболистов из Premier League.',
  },
  {
    code: 'five_leagues',
    title: 'Пять лиг',
    description: 'Игроки минимум из пяти разных лиг.',
  },
  {
    code: 'chemistry_70',
    title: 'Сыгранность 70+',
    description: 'Соберите состав с Chemistry не ниже 70.',
  },
];

interface DraftResultData {
  picks?: DraftPick[];
  chemistry?: number;
  chemistry_links?: DraftChemistryLink[];
  overall_rating?: number;
  average_ovr?: number;
  line_ratings?: DraftLineRatings;
  conditions?: DraftCondition[];
  conditions_passed?: boolean;
  captain?: DraftCaptainOption | null;
  formation?: string;
  difficulty_label?: string;
  challenge_title?: string | null;
  reward_multiplier?: { coins: number; xp: number; completed_today: number };
}

function optionsLabel(count: number): string {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return `${count} вариант`;
  if ([2, 3, 4].includes(mod10) && ![12, 13, 14].includes(mod100)) {
    return `${count} варианта`;
  }
  return `${count} вариантов`;
}

function normalizeState(
  raw: Partial<DraftState> | null,
  mode: string,
  formation: string,
  difficulty: string,
): DraftState {
  return {
    mode: raw?.mode ?? mode,
    formation: raw?.formation ?? formation,
    difficulty: raw?.difficulty ?? difficulty,
    difficulty_label:
      raw?.difficulty_label ??
      DIFFICULTY_FALLBACK.find((item) => item.code === difficulty)?.label ??
      'Средняя',
    challenge: raw?.challenge ?? null,
    challenge_title: raw?.challenge_title ?? null,
    challenge_description: raw?.challenge_description ?? null,
    round: raw?.round ?? 0,
    total_rounds: raw?.total_rounds ?? 11,
    positions: raw?.positions ?? [],
    slot_ids: raw?.slot_ids ?? [],
    picks: raw?.picks ?? [],
    options: raw?.options ?? [],
    captain_options: raw?.captain_options ?? [],
    captain: raw?.captain ?? null,
    captain_confirmed: raw?.captain_confirmed ?? true,
    chemistry: raw?.chemistry ?? 0,
    chemistry_links: raw?.chemistry_links ?? [],
    line_ratings: raw?.line_ratings ?? {
      attack: 0,
      midfield: 0,
      defense: 0,
      goalkeeper: 0,
    },
    average_ovr: raw?.average_ovr ?? 0,
    overall_rating: raw?.overall_rating ?? 0,
    score: raw?.score ?? 0,
    position_matches: raw?.position_matches ?? 0,
    conditions: raw?.conditions ?? [],
    conditions_passed: raw?.conditions_passed ?? false,
    finished: raw?.finished ?? false,
  };
}

export default function DraftPage() {
  useDocumentTitle('Draft Challenge');
  const meta = GAME_META.draft;
  const [mode, setMode] = useState(meta.defaultMode);
  const [formation, setFormation] = useState(DEFAULT_FORMATION);
  const [difficulty, setDifficulty] = useState('medium');
  const [challenge, setChallenge] = useState('premier_league');
  const [pendingCardId, setPendingCardId] = useState<string | null>(null);
  const [pendingCaptainId, setPendingCaptainId] = useState<string | null>(null);

  const formationsQuery = useQuery({
    queryKey: ['formations'],
    queryFn: squadService.formations,
    staleTime: 10 * 60_000,
  });
  const configQuery = useQuery({
    queryKey: ['games', 'draft', 'config'],
    queryFn: gameService.draftConfig,
    staleTime: 10 * 60_000,
  });
  const historyQuery = useQuery({
    queryKey: ['games', 'draft', 'history', 1],
    queryFn: () => gameService.draftHistory(1, 5),
  });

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

  const formations = formationsQuery.data ?? [];
  const difficulties =
    configQuery.data?.difficulties?.length
      ? configQuery.data.difficulties
      : DIFFICULTY_FALLBACK;
  const challenges =
    configQuery.data?.challenges?.length
      ? configQuery.data.challenges
      : CHALLENGE_FALLBACK;
  const selectedChallenge =
    challenges.find((item) => item.code === challenge) ?? challenges[0];

  const draft = useMemo(
    () =>
      normalizeState(
        state as Partial<DraftState> | null,
        mode,
        formation,
        difficulty,
      ),
    [state, mode, formation, difficulty],
  );

  const handleStart = () => {
    start(
      mode,
      formation,
      difficulty,
      mode === 'challenge' ? selectedChallenge?.code : undefined,
    );
  };

  if (!session) {
    return (
      <div className="space-y-5">
        <GameStartCard
          meta={meta}
          mode={mode}
          onModeChange={setMode}
          onStart={handleStart}
          loading={starting}
          rules={[
            'Сначала выберите режим, сложность и схему. Затем капитана и 11 футболистов.',
            'Сервер считает Chemistry по национальностям, клубам, лигам и позициям.',
            'Challenge проверяет условия на backend, а награда зависит от сложности и результата.',
            'Club Draft использует только карточки вашей коллекции.',
          ]}
        >
          <div className="space-y-4">
            <div>
              <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-text-muted">
                <Zap className="h-3.5 w-3.5" />
                Сложность
              </p>
              <div className="grid gap-2 sm:grid-cols-3">
                {difficulties.map((item) => (
                  <button
                    key={item.code}
                    type="button"
                    onClick={() => setDifficulty(item.code)}
                    className={cn(
                      'rounded-xl border px-3 py-2 text-left transition-colors',
                      difficulty === item.code
                        ? 'border-accent-primary/50 bg-accent-primary/10'
                        : 'border-border bg-bg-secondary hover:border-accent-primary/30',
                    )}
                  >
                    <span className="block text-sm font-bold text-text-primary">
                      {item.label}
                    </span>
                    <span className="mt-0.5 block text-[10px] leading-snug text-text-muted">
                      {item.description}
                    </span>
                    {'reward_multiplier' in item && (
                      <span className="mt-1 block text-[10px] font-bold text-accent-primary">
                        ×{Number(item.reward_multiplier)}
                      </span>
                    )}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-text-muted">
                <Shield className="h-3.5 w-3.5" />
                Схема · 7 вариантов
              </p>
              <div className="flex flex-wrap gap-2">
                {(formations.length > 0
                  ? formations
                  : [{ code: DEFAULT_FORMATION, name: DEFAULT_FORMATION }]
                ).map((item) => (
                  <button
                    key={item.code}
                    type="button"
                    onClick={() => setFormation(item.code)}
                    className={cn(
                      'rounded-xl border px-3 py-2 text-sm font-semibold transition-colors',
                      formation === item.code
                        ? 'border-accent-primary/50 bg-accent-primary/10 text-accent-primary'
                        : 'border-border bg-bg-secondary text-text-secondary hover:border-accent-primary/30',
                    )}
                  >
                    {item.name || item.code}
                  </button>
                ))}
              </div>
            </div>

            {mode === 'challenge' && (
              <div>
                <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-text-muted">
                  <Target className="h-3.5 w-3.5" />
                  Условие испытания
                </p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {challenges.map((item) => (
                    <button
                      key={item.code}
                      type="button"
                      onClick={() => setChallenge(item.code)}
                      className={cn(
                        'rounded-xl border px-3 py-2 text-left transition-colors',
                        selectedChallenge?.code === item.code
                          ? 'border-purple/50 bg-purple/10'
                          : 'border-border bg-bg-secondary hover:border-purple/30',
                      )}
                    >
                      <span className="block text-sm font-bold text-text-primary">
                        {item.title}
                      </span>
                      <span className="mt-0.5 block text-[10px] leading-snug text-text-muted">
                        {item.description}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {mode === 'daily' && (
              <p className="rounded-xl border border-gold/25 bg-gold/10 px-3 py-2 text-xs text-gold">
                Daily Draft — одна завершённая попытка в сутки. Результат идёт в
                отдельный рейтинг.
              </p>
            )}
            {mode === 'club' && (
              <p className="rounded-xl border border-purple/25 bg-purple/10 px-3 py-2 text-xs text-purple">
                Club Draft использует только ваши карточки. Для полного состава
                нужно минимум 11 уникальных футболистов.
              </p>
            )}
            {mode === 'pvp' && (
              <p className="rounded-xl border border-blue/25 bg-blue/10 px-3 py-2 text-xs text-blue">
                PvP Draft готовит состав для будущих PvP-матчей. Сейчас результат
                сохраняется в истории и статистике.
              </p>
            )}
          </div>
        </GameStartCard>

        <DraftHistory
          items={historyQuery.data?.data ?? []}
          loading={historyQuery.isLoading}
        />
      </div>
    );
  }

  if (!state) {
    return <LoadingScreen label="Загружаем драфт..." />;
  }

  if (result) {
    const resultData = result.result_data as DraftResultData;
    const resultPicks = resultData.picks ?? draft.picks;
    const chemistry = Number(resultData.chemistry ?? draft.chemistry);
    const overall = Number(resultData.overall_rating ?? draft.overall_rating);
    const average = Number(resultData.average_ovr ?? draft.average_ovr);
    const lineRatings =
      resultData.line_ratings ?? draft.line_ratings;
    const conditions = resultData.conditions ?? draft.conditions;
    const conditionsPassed =
      resultData.conditions_passed ?? draft.conditions_passed;
    const captain = resultData.captain ?? draft.captain;
    const links = resultData.chemistry_links ?? draft.chemistry_links;
    const tone = chemistryTone(chemistry);

    return (
      <GameShell
        title={meta.title}
        subtitle="Результат драфта"
        backTo="/app/games"
      >
        <GameResultPanel
          result={result}
          outcome={
            conditionsPassed || resultPicks.length >= draft.total_rounds
              ? 'win'
              : 'neutral'
          }
          outcomeLabel={
            conditionsPassed
              ? 'Условия выполнены'
              : resultPicks.length >= draft.total_rounds
                ? 'Состав собран'
                : 'Драфт завершён'
          }
          onReplay={() =>
            replay(
              draft.mode,
              draft.formation,
              draft.difficulty,
              draft.challenge ?? undefined,
            )
          }
          replayLoading={starting}
        >
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
              <div className="rounded-2xl border border-accent-primary/25 bg-accent-primary/10 p-3">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Overall
                </p>
                <p className="mt-1 font-score text-2xl font-bold text-accent-primary">
                  {overall}
                </p>
              </div>
              <div className={cn('rounded-2xl border p-3', 'border-border bg-bg-secondary')}>
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Chemistry
                </p>
                <p className={cn('mt-1 font-score text-2xl font-bold', tone.color)}>
                  {chemistry}
                </p>
              </div>
              <div className="rounded-2xl border border-border bg-bg-secondary p-3">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Средний OVR
                </p>
                <p className="mt-1 font-score text-2xl font-bold text-text-primary">
                  {average.toFixed(1)}
                </p>
              </div>
              <div className="rounded-2xl border border-border bg-bg-secondary p-3">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Атака
                </p>
                <p className="mt-1 font-score text-2xl font-bold text-text-primary">
                  {lineRatings.attack}
                </p>
              </div>
              <div className="rounded-2xl border border-border bg-bg-secondary p-3">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Полузащита
                </p>
                <p className="mt-1 font-score text-2xl font-bold text-text-primary">
                  {lineRatings.midfield}
                </p>
              </div>
              <div className="rounded-2xl border border-border bg-bg-secondary p-3">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Защита / GK
                </p>
                <p className="mt-1 font-score text-2xl font-bold text-text-primary">
                  {lineRatings.defense} / {lineRatings.goalkeeper}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="info">{resultData.formation ?? draft.formation}</Badge>
              <Badge variant="default">
                {resultData.difficulty_label ?? draft.difficulty_label}
              </Badge>
              {resultData.challenge_title && (
                <Badge variant={conditionsPassed ? 'success' : 'danger'}>
                  {resultData.challenge_title}
                </Badge>
              )}
              {resultData.reward_multiplier && (
                <Badge variant="gold">
                  Награда ×{resultData.reward_multiplier.coins.toFixed(2)}
                </Badge>
              )}
            </div>

            <DraftPitch
              positions={draft.positions}
              slotIds={draft.slot_ids}
              picks={resultPicks}
              links={links}
              finished
              compact
              className="min-h-[380px]"
            />

            <div className="grid gap-3 lg:grid-cols-[1fr_320px]">
              <div className="rounded-2xl border border-border bg-bg-card p-4">
                <p className="flex items-center gap-2 text-sm font-bold text-text-primary">
                  <CheckCircle2 className="h-4 w-4 text-accent-primary" />
                  {conditions.length > 0
                    ? 'Выполнение условий'
                    : 'Итоговая оценка'}
                </p>
                {conditions.length > 0 ? (
                  <div className="mt-3 space-y-2">
                    {conditions.map((condition) => (
                      <div
                        key={condition.code}
                        className="flex items-center justify-between gap-2 rounded-xl border border-border bg-bg-secondary px-3 py-2"
                      >
                        <div>
                          <p className="text-xs font-semibold text-text-primary">
                            {condition.title}
                          </p>
                          <p className="text-[10px] text-text-muted">
                            {condition.description}
                          </p>
                        </div>
                        <span
                          className={cn(
                            'font-score text-sm font-bold',
                            condition.passed
                              ? 'text-accent-primary'
                              : 'text-red',
                          )}
                        >
                          {condition.value} / {condition.target}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-text-secondary">
                    Итоговый рейтинг учитывает средний OVR, Chemistry, баланс
                    линий и точность позиций. Не только OVR.
                  </p>
                )}
              </div>

              <div className="rounded-2xl border border-gold/25 bg-gold/5 p-4">
                <p className="flex items-center gap-2 text-sm font-bold text-gold">
                  <Crown className="h-4 w-4" />
                  Капитан
                </p>
                {captain ? (
                  <div className="mt-2">
                    <p className="text-sm font-bold text-text-primary">
                      {captain.player_name}
                    </p>
                    <p className="text-[11px] font-semibold text-gold">
                      {captain.captain_bonus_label}
                    </p>
                    <p className="mt-1 text-[10px] leading-snug text-text-muted">
                      {captain.captain_bonus_description}
                    </p>
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-text-muted">Не выбран</p>
                )}
              </div>
            </div>

            <div className="flex flex-wrap justify-end gap-2">
              <Button
                size="sm"
                variant="ghost"
                leftIcon={<Share2 className="h-3.5 w-3.5" />}
                onClick={async () => {
                  const text = `Мой драфт в Football Arena: Overall ${overall}, Chemistry ${chemistry}, ${resultPicks.length}/11 игроков.`;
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

  if (
    draft.captain_options.length > 0 &&
    !draft.captain_confirmed
  ) {
    return (
      <GameShell
        title={meta.title}
        subtitle="Выбор капитана"
        backTo="/app/games"
        expiresAt={session.expiresAt}
        totalSeconds={session.timeLimitSeconds}
        onExpire={reset}
        headerRight={
          <Badge variant="gold">
            <Crown className="h-3 w-3" />
            Шаг 4
          </Badge>
        }
      >
        <DraftCaptainPicker
          captains={draft.captain_options}
          selectedId={pendingCaptainId ?? draft.captain?.card_id}
          acting={acting}
          onSelect={async (cardId) => {
            setPendingCaptainId(cardId);
            await act('choose_captain', { card_id: cardId });
            setPendingCaptainId(null);
          }}
        />
      </GameShell>
    );
  }

  const activeIndex = Math.min(
    draft.round,
    Math.max(0, draft.positions.length - 1),
  );
  const tone = chemistryTone(draft.chemistry);

  return (
    <GameShell
      title={meta.title}
      subtitle={`${draft.formation} · ${draft.difficulty_label} · выбор ${Math.min(
        draft.round + 1,
        draft.total_rounds,
      )} из ${draft.total_rounds}`}
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="success">{MODE_LABELS[draft.mode] ?? draft.mode}</Badge>
          <Badge variant="info">{draft.formation}</Badge>
          <Badge variant="default">{draft.difficulty_label}</Badge>
          <Badge variant="gold">
            <Trophy className="h-3 w-3" />
            {formatNumber(draft.score)}
          </Badge>
          <Badge className={cn('border-current/30', tone.color)}>
            CHM {draft.chemistry}
          </Badge>
        </div>
      }
      aside={<DraftSidebar state={draft} />}
    >
      <LayoutGroup id="draft-flow">
        <div className="space-y-4">
          <DraftPitch
            positions={draft.positions}
            slotIds={draft.slot_ids}
            picks={draft.picks}
            links={draft.chemistry_links}
            activeIndex={activeIndex}
            finished={draft.finished}
            pendingCardId={pendingCardId}
          />

          <div className="rounded-2xl border border-border bg-bg-card p-4 sm:p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Layers3 className="h-4 w-4 text-accent-primary" />
                <p className="text-sm font-bold text-text-primary">
                  Выберите карточку на позицию{' '}
                  <span className="text-accent-primary">
                    {draft.positions[activeIndex]}
                  </span>
                </p>
              </div>
              <div className="flex items-center gap-2 text-[10px] text-text-muted">
                {draft.challenge_title && (
                  <Badge variant="purple">{draft.challenge_title}</Badge>
                )}
                <span>{optionsLabel(draft.options.length)}</span>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              {draft.options.map((option, index) => (
                <motion.div
                  key={option.card_id}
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
                  <PlayerCard
                    card={option}
                    size="sm"
                    selected={pendingCardId === option.card_id}
                    disabled={
                      acting ||
                      draft.finished ||
                      pendingCardId !== null
                    }
                    onClick={async () => {
                      if (acting) return;
                      setPendingCardId(option.card_id);
                      await new Promise((resolve) =>
                        window.setTimeout(resolve, 180),
                      );
                      await act('pick', { card_id: option.card_id });
                      setPendingCardId(null);
                    }}
                  />
                  <div className="mt-2 flex items-center justify-center gap-2 text-[10px] text-text-muted">
                    <span className="font-bold uppercase tracking-wide">
                      {option.position}
                    </span>
                    {option.nationality && (
                      <span className="truncate">{option.nationality}</span>
                    )}
                  </div>
                </motion.div>
              ))}
              {draft.options.length === 0 && (
                <p className="col-span-full flex items-center gap-2 rounded-xl border border-accent-primary/20 bg-accent-primary/5 px-3 py-3 text-sm text-accent-primary">
                  <CheckCircle2 className="h-4 w-4" />
                  Все позиции заполнены. Завершаем драфт...
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-border bg-bg-card px-4 py-3 text-[11px] text-text-muted">
            <Users className="h-3.5 w-3.5 text-blue" />
            <span>
              Выбрано {draft.picks.length} из {draft.total_rounds}
            </span>
            <span className="text-white/20">·</span>
            <span>
              Средний OVR{' '}
              <span className="font-bold text-text-primary">
                {draft.average_ovr.toFixed(1)}
              </span>
            </span>
            <span className="text-white/20">·</span>
            <span>
              Chemistry{' '}
              <span className={cn('font-bold', tone.color)}>
                {draft.chemistry}
              </span>
            </span>
            <span className="text-white/20">·</span>
            <span className="inline-flex items-center gap-1">
              <Sparkles className="h-3 w-3 text-gold" />
              Overall{' '}
              <span className="font-bold text-text-primary">
                {draft.overall_rating}
              </span>
            </span>
          </div>
        </div>
      </LayoutGroup>
    </GameShell>
  );
}
