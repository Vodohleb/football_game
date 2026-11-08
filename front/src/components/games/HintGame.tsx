import { AnimatePresence, motion } from 'framer-motion';
import {
  Eye,
  Heart,
  Lightbulb,
  Search,
  Sparkles,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { GameHistoryPanel } from '@/components/games/GameHistoryPanel';
import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { GAME_META } from '@/constants/games';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playerService } from '@/services/playerService';
import { playSfx } from '@/services/soundService';
import { notify } from '@/stores/notificationStore';
import type { HintGameState } from '@/types/api';
import { formatNumber } from '@/utils/format';
import { useQuery } from '@tanstack/react-query';

interface HintGameProps {
  gameCode: 'guess_player' | 'mystery_player';
  variant: 'guess' | 'mystery';
}

function MysterySilhouette({
  revealed,
  total,
}: {
  revealed: number;
  total: number;
}) {
  const level = total > 0 ? Math.min(1, revealed / total) : 0;
  return (
    <div className="relative mx-auto flex h-44 w-40 flex-col items-center justify-center overflow-hidden rounded-3xl border border-cyan-300/20 bg-black/40">
      <div
        className="pointer-events-none absolute inset-0 transition-opacity duration-700"
        style={{
          background:
            'radial-gradient(60% 54% at 50% 44%, rgba(91,227,192,0.28), transparent 72%)',
          opacity: 0.35 + level * 0.55,
        }}
      />
      <svg
        viewBox="0 0 200 220"
        className="relative h-36 w-32 transition-all duration-700"
        style={{
          filter: `blur(${(1 - level) * 1.4}px)`,
          opacity: 0.45 + level * 0.55,
        }}
      >
        <circle cx="100" cy="78" r="40" fill="#d9fff5" opacity="0.55" />
        <path d="M30 220 Q34 140 100 132 Q166 140 170 220 Z" fill="#d9fff5" opacity="0.5" />
        <g fill="#03171a" opacity={0.2 + level * 0.5}>
          <ellipse cx="84" cy="78" rx="4" ry="3" />
          <ellipse cx="116" cy="78" rx="4" ry="3" />
          <path d="M88 98 Q100 106 112 98" stroke="#03171a" strokeWidth="3" fill="none" />
        </g>
      </svg>
      <div
        className="cover-pixels pointer-events-none absolute inset-0 opacity-60 transition-opacity duration-700"
        style={{ opacity: 0.65 - level * 0.35 }}
      />
      <span
        className="pointer-events-none absolute inset-x-0 h-px bg-[#57edcb]/80 shadow-[0_0_18px_rgba(91,227,192,0.9)]"
        style={{ top: `${18 + level * 54}%` }}
      />
      <span className="relative mt-1 rounded-full border border-[#57edcb]/30 bg-black/50 px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.2em] text-[#57edcb]/80">
        {revealed} / {total} hints
      </span>
    </div>
  );
}

export function HintGame({ gameCode, variant }: HintGameProps) {
  const meta = GAME_META[gameCode];
  useDocumentTitle(meta.title);
  const [mode, setMode] = useState(meta.defaultMode);
  const [difficulty, setDifficulty] = useState('medium');
  const [answer, setAnswer] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [wrongFeedback, setWrongFeedback] = useState<number | null>(null);
  const [hintPulse, setHintPulse] = useState(0);
  const wrongFeedbackTimer = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (wrongFeedbackTimer.current !== null) {
        window.clearTimeout(wrongFeedbackTimer.current);
      }
    };
  }, []);
  const debouncedAnswer = useDebouncedValue(answer, 300);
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
  } = useMiniGame(gameCode);

  const { data: suggestions } = useQuery({
    queryKey: ['players', 'search', debouncedAnswer],
    queryFn: () =>
      playerService.list({ name: debouncedAnswer.trim(), limit: 6 }),
    enabled: debouncedAnswer.trim().length >= 2 && showSuggestions,
    staleTime: 60_000,
  });

  const answerPlayerId = result
    ? String(result.result_data.player_id ?? '')
    : '';
  const { data: answerCards } = useQuery({
    queryKey: ['players', answerPlayerId, 'cards'],
    queryFn: () => playerService.cards(answerPlayerId),
    enabled: Boolean(result && answerPlayerId),
    staleTime: 60_000,
  });
  const answerCard = answerCards?.[0];

  if (!session) {
    return (
      <div className="space-y-5">
        <GameStartCard
          meta={meta}
          mode={mode}
          onModeChange={setMode}
          onStart={() => start(mode, undefined, difficulty)}
          loading={starting}
          rules={[
            'Игра загадывает одного футболиста и открывает первую подсказку.',
            'Каждая новая подсказка снижает возможные очки.',
            'Сложность меняет базовые очки и количество попыток.',
            'Регистр и кириллица/латиница не важны.',
          ]}
        >
          <div className="space-y-2">
            {[
              {
                key: 'easy',
                label: 'Лёгкая',
                description: '4 попытки, базовые очки 90, мягкий штраф.',
              },
              {
                key: 'medium',
                label: 'Средняя',
                description: '3 попытки, базовые очки 100.',
              },
              {
                key: 'hard',
                label: 'Сложная',
                description: '2 попытки, базовые очки 130, жёсткий штраф.',
              },
            ].map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setDifficulty(item.key)}
                className={`flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2 text-left transition-colors ${
                  difficulty === item.key
                    ? 'border-accent-primary/50 bg-accent-primary/10'
                    : 'border-border bg-bg-secondary hover:border-accent-primary/30'
                }`}
              >
                <span>
                  <span className="block text-sm font-bold text-text-primary">
                    {item.label}
                  </span>
                  <span className="block text-[10px] text-text-muted">
                    {item.description}
                  </span>
                </span>
                {difficulty === item.key && (
                  <Badge variant="success">Выбрано</Badge>
                )}
              </button>
            ))}
          </div>
        </GameStartCard>
        <GameHistoryPanel gameCode={gameCode} />
      </div>
    );
  }

  const game = (state as unknown as HintGameState) ?? null;
  const hintPenalty =
    game?.hint_penalty ?? (variant === 'mystery' ? 15 : 20);
  const potentialScore =
    game?.potential_score ??
    Math.max(
      10,
      100 - hintPenalty * ((game?.hints_revealed ?? 1) - 1),
    );
  const attemptsLeft = (game?.max_attempts ?? 3) - (game?.attempts ?? 0);
  const hintScores = Array.from({ length: 5 }, (_, index) =>
    Math.max(10, 100 - hintPenalty * index),
  );
  const revealedHints = game?.hints ?? [];
  const latestHint = revealedHints[revealedHints.length - 1];

  if (result) {
    const answerName = String(result.result_data.answer ?? game?.answer ?? '—');
    const solved = result.score > 0;
    return (
      <GameShell
        title={meta.title}
        subtitle="Результат"
        backTo="/app/games"
      >
        <GameResultPanel
          result={result}
          outcome={solved ? 'win' : 'lose'}
          outcomeLabel={solved ? 'Футболист раскрыт' : 'Попробуйте ещё раз'}
          onReplay={() => {
            setAnswer('');
            setShowSuggestions(false);
            replay(
              game?.mode ?? mode,
              undefined,
              game?.difficulty ?? difficulty,
            );
          }}
          replayLoading={starting}
        >
          <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start">
            {answerCard && (
              <div
                className={`w-40 shrink-0 [perspective:900px] ${
                  solved
                    ? 'rounded-2xl ring-1 ring-accent-primary/40 shadow-[0_0_34px_-10px_rgba(200,255,61,0.6)]'
                    : 'rounded-2xl ring-1 ring-red/25'
                }`}
              >
                <motion.div
                  initial={{ rotateY: 92, opacity: 0, scale: 0.92 }}
                  animate={{ rotateY: 0, opacity: 1, scale: 1 }}
                  transition={{ duration: 0.65, ease: [0.16, 1, 0.3, 1], delay: 0.15 }}
                  style={{ transformStyle: 'preserve-3d' }}
                >
                  <PlayerCard card={answerCard} size="sm" />
                </motion.div>
              </div>
            )}
            <div className="flex flex-1 flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-wide text-text-muted">
                  Загаданный футболист
                </p>
                <p className="mt-1 flex items-center gap-2 text-lg font-bold text-accent-primary">
                  {answerName}
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide ${
                      solved
                        ? 'border-accent-primary/40 bg-accent-primary/10 text-accent-primary'
                        : 'border-red/30 bg-red/10 text-red'
                    }`}
                  >
                    {solved ? 'Раскрыт' : 'Не угадан'}
                  </span>
                </p>
                {answerCard && (
                  <p className="mt-1 text-xs text-text-secondary">
                    {answerCard.position} · {answerCard.club} · OVR{' '}
                    {answerCard.overall_rating}
                  </p>
                )}
              </div>
              <div className="text-right text-xs text-text-secondary">
                <p>Подсказок открыто: {game?.hints_revealed ?? '—'}</p>
                <p>Попыток использовано: {game?.attempts ?? 0}</p>
              </div>
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  const submitAnswer = async () => {
    if (!answer.trim() || acting) {
      return;
    }
    const response = await act('answer', { answer: answer.trim() });
    if (!response) {
      return;
    }
    if (response.finished) {
      setShowSuggestions(false);
      playSfx(response.message === 'Correct answer' ? 'correct' : 'lose');
      return;
    }
    if (response.message === 'Wrong answer') {
      playSfx('wrong');
      setWrongFeedback(Date.now());
      if (wrongFeedbackTimer.current !== null) {
        window.clearTimeout(wrongFeedbackTimer.current);
      }
      wrongFeedbackTimer.current = window.setTimeout(() => {
        setWrongFeedback(null);
        wrongFeedbackTimer.current = null;
      }, 950);
      const nextState = response.state as unknown as HintGameState | null;
      const attempts = nextState?.attempts ?? (game?.attempts ?? 0) + 1;
      const maxAttempts = nextState?.max_attempts ?? game?.max_attempts ?? 3;
      notify.warning(
        'Неверный ответ',
        `Осталось попыток: ${Math.max(0, maxAttempts - attempts)}`,
      );
    }
    setAnswer('');
    setShowSuggestions(false);
  };

  const revealHint = async () => {
    playSfx('hint');
    setHintPulse((value) => value + 1);
    await act('reveal_hint');
  };

  return (
    <GameShell
      title={meta.title}
      subtitle={
        variant === 'mystery'
          ? 'Раскрывайте подсказки и угадайте игрока'
          : 'Угадайте футболиста по подсказкам'
      }
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex items-center gap-2">
          <Badge variant="default">{game?.difficulty_label ?? 'Средняя'}</Badge>
          <Badge variant="info">
            <Sparkles className="h-3 w-3" />
            {formatNumber(potentialScore)}
          </Badge>
          <Badge variant="danger">
            <AnimatePresence initial={false}>
              {Array.from({ length: Math.max(0, attemptsLeft) }).map((_, index) => (
                <motion.span
                  key={index}
                  initial={{ scale: 0, opacity: 0 }}
                  animate={{ scale: 1, opacity: 1 }}
                  exit={{ scale: 0, opacity: 0 }}
                  transition={{ type: 'spring', stiffness: 400, damping: 18 }}
                  className="inline-flex"
                >
                  <Heart className="h-3 w-3 fill-current" />
                </motion.span>
              ))}
            </AnimatePresence>
          </Badge>
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center gap-2">
              <Lightbulb className="h-4 w-4 text-gold" />
              <p className="text-sm font-semibold text-text-primary">
                Подсказки
              </p>
              <span className="ml-auto text-xs text-text-muted">
                {game?.hints_revealed}/{game?.hints_total}
              </span>
            </div>
            <div className="mt-3 space-y-2">
              <AnimatePresence initial={false}>
                {(game?.hints ?? []).map((hint, index) => {
                  const latest = index === (game?.hints?.length ?? 0) - 1;
                  return (
                    <motion.div
                      key={`${hint}-${index}`}
                      layout
                      initial={{ opacity: 0, x: 12 }}
                      animate={{ opacity: 1, x: 0 }}
                      className={
                        latest && hintPulse > 0
                          ? 'rounded-lg border border-gold/40 bg-gold/[0.07] px-3 py-2 text-xs text-text-primary shadow-[0_0_22px_-8px_rgba(242,199,106,0.6)]'
                          : 'rounded-lg border border-border bg-bg-secondary px-3 py-2 text-xs text-text-secondary'
                      }
                    >
                      {hint}
                    </motion.div>
                  );
                })}
              </AnimatePresence>
            </div>
            <Button
              className="mt-3"
              fullWidth
              variant="secondary"
              size="sm"
              disabled={
                acting ||
                (game?.hints_revealed ?? 0) >= (game?.hints_total ?? 0)
              }
              onClick={() => void revealHint()}
              leftIcon={<Eye className="h-3.5 w-3.5" />}
            >
              {(game?.hints_revealed ?? 0) >= (game?.hints_total ?? 0)
                ? 'Все подсказки открыты'
                : 'Открыть подсказку'}
            </Button>
          </div>
          <div className="rounded-2xl border border-border bg-bg-card p-4 text-xs text-text-secondary">
            <p className="font-semibold text-text-primary">Правила</p>
            <ul className="mt-2 space-y-1.5">
              {hintScores.map((score, index) => (
                <li key={score}>
                  • {index + 1}{' '}
                  {index === 0
                    ? 'подсказка'
                    : index < 4
                      ? 'подсказки'
                      : 'подсказок'}{' '}
                  — {score} очков
                </li>
              ))}
            </ul>
          </div>
        </div>
      }
    >
      <div className="space-y-4">
        {variant === 'mystery' ? (
          <motion.div
            key={`mystery-${game?.hints_revealed ?? 0}`}
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.35 }}
            className="relative overflow-hidden rounded-3xl border border-cyan-500/25 bg-gradient-to-br from-cyan-950/60 via-bg-card to-bg-secondary p-6 text-center"
          >
            <div className="pointer-events-none absolute inset-0 grid-pattern opacity-30" />
            <div className="pointer-events-none absolute left-1/2 top-0 h-40 w-40 -translate-x-1/2 rounded-full bg-[#57edcb]/15 blur-3xl" />
            <div className="relative">
              <MysterySilhouette
                revealed={game?.hints_revealed ?? 1}
                total={game?.hints_total ?? 5}
              />
            </div>
            <p className="relative mt-4 text-sm font-semibold text-text-primary">
              Кто этот футболист?
            </p>
            <p className="relative mt-1 text-xs text-text-secondary">
              Каждая подсказка делает силуэт отчётливее
            </p>
            {latestHint && (
              <motion.p
                key={`${latestHint}-${game?.hints_revealed}`}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className="relative mx-auto mt-3 max-w-md rounded-xl border border-[#57edcb]/20 bg-black/30 px-3 py-2 text-sm text-text-secondary"
              >
                {latestHint}
              </motion.p>
            )}
          </motion.div>
        ) : (
          <div className="relative overflow-hidden rounded-3xl border border-blue/20 bg-gradient-to-br from-[#0b1c33] via-bg-card to-bg-secondary p-6">
            <div className="pointer-events-none absolute inset-0 grid-pattern opacity-30" />
            <div className="pointer-events-none absolute right-6 top-4 select-none font-display text-6xl font-extrabold text-white/[0.05]">
              ?
            </div>
            <div className="pointer-events-none absolute left-1/2 top-1/2 h-32 w-32 -translate-x-1/2 -translate-y-1/2 rounded-full border border-dashed border-blue/25" />
            <div className="pointer-events-none absolute left-1/2 top-1/2 h-20 w-20 -translate-x-1/2 -translate-y-1/2 rounded-full border border-blue/20" />
            <div className="pointer-events-none absolute right-6 top-1/2 hidden w-40 -translate-y-1/2 opacity-80 sm:block">
              <MysterySilhouette
                revealed={game?.hints_revealed ?? 1}
                total={game?.hints_total ?? 5}
              />
            </div>
            <div className="relative flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue/15 text-blue">
                <Search className="h-4 w-4" />
              </span>
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-blue/70">
                  Досье игрока
                </p>
                <p className="text-sm font-semibold text-text-primary">
                  Подсказка {game?.hints_revealed ?? 1} из {game?.hints_total ?? 5}
                </p>
              </div>
            </div>
            <div className="relative mx-auto mt-4 w-32 sm:hidden">
              <MysterySilhouette
                revealed={game?.hints_revealed ?? 1}
                total={game?.hints_total ?? 5}
              />
            </div>
            <motion.p
              key={`${latestHint}-${game?.hints_revealed}`}
              initial={{ opacity: 0, y: 8, filter: 'blur(4px)' }}
              animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
              transition={{ duration: 0.4 }}
              className="relative mt-4 max-w-xl text-base font-medium leading-relaxed text-text-primary"
            >
              {latestHint ?? 'Получаем первую подсказку...'}
            </motion.p>
            <div className="relative mt-4 flex items-center gap-1.5">
              {Array.from({ length: game?.hints_total ?? 5 }).map((_, index) => {
                const active = index < (game?.hints_revealed ?? 1);
                return (
                  <motion.span
                    key={index}
                    initial={{ scaleX: 0.4, opacity: 0.4 }}
                    animate={{ scaleX: 1, opacity: 1 }}
                    transition={{ delay: index * 0.03 }}
                    className="h-1 flex-1 origin-left rounded-full"
                    style={{
                      background: active
                        ? 'linear-gradient(90deg, #38d6ff, #8fc4ff)'
                        : 'rgba(255,255,255,0.12)',
                    }}
                  />
                );
              })}
            </div>
            <button
              type="button"
              onClick={() => void revealHint()}
              disabled={
                acting ||
                (game?.hints_revealed ?? 0) >= (game?.hints_total ?? 0)
              }
              className="relative mt-3 inline-flex items-center gap-1.5 text-[11px] font-semibold text-blue/80 transition-colors hover:text-blue disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Lightbulb className="h-3.5 w-3.5" />
              Открыть следующую подсказку · −{hintPenalty} очков
            </button>
          </div>
        )}

        <motion.div
          animate={
            wrongFeedback
              ? { x: [0, -8, 8, -5, 5, 0] }
              : { x: 0 }
          }
          transition={{ duration: 0.42 }}
          className="relative rounded-2xl border border-border bg-bg-card p-5"
        >
          <AnimatePresence>
            {wrongFeedback && (
              <motion.span
                key={wrongFeedback}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="pointer-events-none absolute inset-0 rounded-2xl ring-2 ring-red/60"
              />
            )}
          </AnimatePresence>
          <div className="mb-3 flex items-center justify-between">
            <p className="text-sm font-bold text-text-primary">
              Ваш ответ
            </p>
            <span className="text-xs text-text-muted">
              Попытки: {game?.attempts ?? 0}/{game?.max_attempts ?? 3}
            </span>
          </div>
          <div className="relative flex flex-col gap-2 sm:flex-row">
            <div className="relative flex-1">
              <Input
                placeholder="Введите имя футболиста..."
                value={answer}
                autoComplete="off"
                leftIcon={<Search className="h-4 w-4" />}
                onChange={(event) => {
                  setAnswer(event.target.value);
                  setShowSuggestions(true);
                }}
                onFocus={() => setShowSuggestions(true)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') {
                    event.preventDefault();
                    void submitAnswer();
                  }
                }}
              />
              {showSuggestions &&
                suggestions &&
                suggestions.data.length > 0 &&
                answer.trim().length >= 2 && (
                  <div className="absolute left-0 right-0 top-12 z-20 overflow-hidden rounded-xl border border-border bg-bg-secondary shadow-2xl">
                    {suggestions.data.map((player) => (
                      <button
                        key={player.id}
                        type="button"
                        onClick={() => {
                          setAnswer(player.full_name);
                          setShowSuggestions(false);
                        }}
                        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left hover:bg-bg-hover"
                      >
                        <span className="min-w-0">
                          <span className="block truncate text-sm text-text-primary">
                            {player.full_name}
                          </span>
                          <span className="block truncate text-[10px] text-text-muted">
                            {player.current_club} · {player.primary_position}
                          </span>
                        </span>
                        <span className="text-[10px] text-text-muted">
                          {player.nationality}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
            </div>
            <Button
              size="lg"
              className="sm:w-36"
              loading={acting}
              disabled={!answer.trim()}
              onClick={() => void submitAnswer()}
            >
              Ответить
            </Button>
          </div>
          <p className="mt-2 text-[11px] text-text-muted">
            Поддерживаются латиница и кириллица. Можно ответить только фамилией.
          </p>
        </motion.div>
      </div>
    </GameShell>
  );
}
