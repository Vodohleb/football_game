import { AnimatePresence, motion } from 'framer-motion';
import {
  Eye,
  Heart,
  Lock,
  MapPin,
  Search,
  ShieldQuestion,
  Sparkles,
  Trophy,
  UserRound,
  type LucideIcon,
} from 'lucide-react';
import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { DailyLeaderboard } from '@/components/games/DailyLeaderboard';
import { GameHistoryPanel } from '@/components/games/GameHistoryPanel';
import { GameProfilePanel } from '@/components/games/GameProfilePanel';
import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { QuizPlayerPhoto } from '@/components/games/QuizPlayerPhoto';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { CountryFlag } from '@/components/players/CountryFlag';
import { EntityCrest } from '@/components/players/EntityCrest';
import { GAME_META } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playSfx } from '@/services/soundService';
import { notify } from '@/stores/notificationStore';
import type {
  MiniGamePlayerProfile,
  MysteryHint,
  MysteryPlayerState,
} from '@/types/api';
import { formatNumber } from '@/utils/format';

const MODE_LABEL: Record<string, string> = {
  classic: 'Classic',
  endless: 'Endless',
  daily: 'Daily',
};

const HINT_ICONS: Record<string, LucideIcon> = {
  nationality: MapPin,
  league: Trophy,
  position: UserRound,
  club: ShieldQuestion,
};

function HintValue({ hint }: { hint: MysteryHint }) {
  if (hint.key === 'nationality') {
    return (
      <div className="flex items-center gap-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg border border-white/10 bg-black/30 p-1">
          <CountryFlag
            nationality={hint.value ?? ''}
            code={hint.nationality_code}
            size="fill"
            className="rounded-[2px]"
          />
        </span>
        <span className="truncate text-sm font-bold text-text-primary">
          {hint.value}
        </span>
      </div>
    );
  }
  if (hint.key === 'league' || hint.key === 'club') {
    return (
      <div className="flex items-center gap-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg border border-white/10 bg-black/30 p-1">
          <EntityCrest
            kind={hint.key === 'club' ? 'club' : 'league'}
            name={hint.value ?? ''}
            shortName={hint.short_name}
            size="fill"
          />
        </span>
        <span className="truncate text-sm font-bold text-text-primary">
          {hint.value}
        </span>
      </div>
    );
  }
  return (
    <p className="text-sm font-extrabold text-text-primary">
      {hint.value}
    </p>
  );
}

function HintCard({
  hint,
  index,
  ready,
  onReveal,
  disabled,
}: {
  hint: MysteryHint;
  index: number;
  ready: boolean;
  onReveal: () => void;
  disabled: boolean;
}) {
  const Icon = HINT_ICONS[hint.key] ?? ShieldQuestion;
  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className={`relative overflow-hidden rounded-2xl border p-4 transition-colors ${
        hint.revealed
          ? 'border-cyan-400/30 bg-gradient-to-br from-cyan-950/50 to-bg-card'
          : ready
            ? 'border-cyan-400/20 bg-bg-card/80'
            : 'border-border bg-bg-secondary/50'
      }`}
    >
      <div className="flex items-center gap-2">
        <span
          className={`flex h-8 w-8 items-center justify-center rounded-lg ${
            hint.revealed
              ? 'bg-cyan-400/15 text-cyan-300'
              : 'bg-white/5 text-text-muted'
          }`}
        >
          {hint.revealed ? (
            <Icon className="h-4 w-4" />
          ) : (
            <Lock className="h-3.5 w-3.5" />
          )}
        </span>
        <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-text-muted">
          Подсказка {index + 1} · {hint.label}
        </p>
        {hint.revealed && (
          <span className="ml-auto h-1.5 w-1.5 rounded-full bg-cyan-300 shadow-[0_0_12px_rgba(34,211,238,0.9)]" />
        )}
      </div>
      <div className="mt-3 min-h-10">
        {hint.revealed ? (
          <HintValue hint={hint} />
        ) : (
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs text-text-muted">
              {ready ? 'Готово к открытию' : 'Сначала откройте предыдущую'}
            </p>
            {ready && (
              <Button
                size="sm"
                variant="secondary"
                disabled={disabled}
                onClick={onReveal}
                leftIcon={<Eye className="h-3.5 w-3.5" />}
              >
                Открыть
              </Button>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}

function RoundResult({
  game,
  onNext,
  acting,
}: {
  game: MysteryPlayerState;
  onNext: () => void;
  acting: boolean;
}) {
  const result = game.round_result;
  if (!result) {
    return null;
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-2xl border border-accent-primary/25 bg-gradient-to-br from-accent-primary/[0.08] to-bg-card p-5"
    >
      <div className="flex items-center justify-between gap-2">
        <div>
          <p className="text-sm font-bold text-text-primary">
            {result.correct ? 'Верно!' : 'Раунд завершён'}
          </p>
          <p className="text-[11px] text-text-muted">
            Раунд {game.round} · +{formatNumber(result.points)} очков
          </p>
        </div>
        <Badge variant="gold">Подсказок: {result.hints_revealed}</Badge>
      </div>
      <GameProfilePanel profile={result.profile} className="mt-4" />
      {game.awaiting_next && (
        <Button
          className="mt-4"
          fullWidth
          loading={acting}
          onClick={onNext}
          leftIcon={<Sparkles className="h-4 w-4" />}
        >
          Следующий футболист
        </Button>
      )}
    </motion.div>
  );
}

export function MysteryPlayerGame() {
  const meta = GAME_META.mystery_player;
  const navigate = useNavigate();
  useDocumentTitle(meta.title);
  const [mode, setMode] = useState(meta.defaultMode);
  const [answer, setAnswer] = useState('');
  const [wrongFeedback, setWrongFeedback] = useState<number | null>(null);
  const wrongTimer = useRef<number | null>(null);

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
  } = useMiniGame('mystery_player');

  if (!session) {
    return (
      <div className="space-y-5">
        <GameStartCard
          meta={meta}
          mode={mode}
          onModeChange={setMode}
          onStart={() => start(mode)}
          loading={starting}
          showCover={false}
          rules={[
            'На экране есть фото футболиста, но имя скрыто.',
            'Четыре подсказки открываются строго по порядку.',
            'Страна → лига → позиция → клуб.',
            'Ответить можно после любой подсказки.',
            'После ошибки нужно открыть следующую подсказку.',
            'Чем раньше ответ — тем больше очков.',
          ]}
        />
        <div className="grid gap-5 lg:grid-cols-2">
          <GameHistoryPanel gameCode="mystery_player" />
          <DailyLeaderboard gameCode="mystery_player" />
        </div>
      </div>
    );
  }

  const game = state as unknown as MysteryPlayerState | null;
  if (!game) {
    return null;
  }

  const answerName = String(result?.result_data?.answer ?? game.answer ?? '—');
  const resultProfile = result?.result_data?.player as
    | MiniGamePlayerProfile
    | undefined;
  const isDaily = game.mode === 'daily';
  const solved = (result?.score ?? 0) > 0;

  if (result) {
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
          onReplay={
            isDaily
              ? undefined
              : () => {
                  setAnswer('');
                  replay(game.mode);
                }
          }
          replayLoading={starting}
          actions={
            isDaily ? (
              <div className="flex flex-col gap-2 sm:flex-row">
                <Button fullWidth variant="secondary" disabled>
                  Daily на сегодня завершён
                </Button>
                <Button fullWidth onClick={() => navigate('/app/games')}>
                  К списку игр
                </Button>
              </div>
            ) : undefined
          }
        >
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-text-muted">
                  Загаданный футболист
                </p>
                <p className="mt-1 text-lg font-extrabold text-accent-primary">
                  {answerName}
                </p>
              </div>
              <Badge variant={solved ? 'success' : 'danger'}>
                {solved ? 'Раскрыт' : 'Не угадан'}
              </Badge>
            </div>
            {resultProfile && <GameProfilePanel profile={resultProfile} />}
            <div className="grid grid-cols-3 gap-2">
              {[
                ['Раунд', result.result_data?.round],
                ['Подсказки', result.result_data?.hints_revealed],
                ['Верно', result.result_data?.correct_count],
              ].map(([label, value]) => (
                <div
                  key={String(label)}
                  className="rounded-xl border border-white/10 bg-black/20 px-3 py-2 text-center"
                >
                  <p className="text-base font-extrabold text-text-primary">
                    {String(value ?? 0)}
                  </p>
                  <p className="text-[9px] uppercase tracking-wide text-text-muted">
                    {String(label)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  const attemptsLeft = Math.max(0, game.max_attempts - game.attempts);
  const nextIndex = game.hints.findIndex((hint) => !hint.revealed);

  const revealHint = async () => {
    if (acting || game.hints_revealed >= game.hints_total) {
      return;
    }
    playSfx('hint');
    await act('reveal_hint');
  };

  const submitAnswer = async () => {
    if (!answer.trim() || acting || game.awaiting_next || !game.can_answer) {
      return;
    }
    const response = await act('answer', { answer: answer.trim() });
    if (!response) {
      return;
    }
    if (response.message === 'Wrong answer') {
      playSfx('wrong');
      setWrongFeedback(Date.now());
      if (wrongTimer.current !== null) {
        window.clearTimeout(wrongTimer.current);
      }
      wrongTimer.current = window.setTimeout(() => {
        setWrongFeedback(null);
        wrongTimer.current = null;
      }, 900);
      notify.warning(
        'Неверный ответ',
        'Откройте следующую подсказку, чтобы попробовать снова.',
      );
    } else if (response.message === 'Correct answer') {
      playSfx('correct');
    } else if (response.message === 'No attempts left') {
      playSfx('lose');
    }
    setAnswer('');
  };

  return (
    <GameShell
      title={meta.title}
      subtitle="Фото и четыре подсказки — один футболист"
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="purple">{MODE_LABEL[game.mode] ?? game.mode}</Badge>
          <Badge variant="gold">
            <Sparkles className="h-3 w-3" />
            {formatNumber(game.potential_score)}
          </Badge>
          <Badge variant="danger">
            <AnimatePresence initial={false}>
              {Array.from({ length: attemptsLeft }).map((_, index) => (
                <motion.span
                  key={index}
                  initial={{ scale: 0, opacity: 0 }}
                  animate={{ scale: 1, opacity: 1 }}
                  exit={{ scale: 0, opacity: 0 }}
                  className="inline-flex"
                >
                  <Heart className="h-3 w-3 fill-current" />
                </motion.span>
              ))}
            </AnimatePresence>
          </Badge>
          {game.mode === 'endless' && (
            <Badge variant="success">
              {formatNumber(game.score)} · серия {game.streak}
            </Badge>
          )}
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center gap-2">
              <Eye className="h-4 w-4 text-cyan-300" />
              <p className="text-sm font-semibold text-text-primary">
                Стоимость подсказок
              </p>
            </div>
            <ul className="mt-3 space-y-1.5 text-xs text-text-secondary">
              {(game.hint_rewards ?? [400, 300, 200, 100]).map(
                (score, index) => (
                  <li
                    key={`${index}-${score}`}
                    className={`flex justify-between ${
                      index + 1 === game.hints_revealed
                        ? 'font-bold text-cyan-300'
                        : ''
                    }`}
                  >
                    <span>{index + 1} подсказка</span>
                    <span>{score}</span>
                  </li>
                ),
              )}
            </ul>
          </div>
          <div className="rounded-2xl border border-border bg-bg-card p-4 text-xs text-text-secondary">
            <p className="font-semibold text-text-primary">Правила</p>
            <p className="mt-2 leading-relaxed">
              Открывайте подсказки по одной. После ошибки следующая подсказка
              обязательна — она же даёт новую попытку.
            </p>
          </div>
        </div>
      }
    >
      <div className="space-y-4">
        <div className="grid gap-4 lg:grid-cols-[minmax(0,300px)_minmax(0,1fr)]">
          <QuizPlayerPhoto
            name=""
            photoUrl={game.photo_url}
            className="mx-auto max-w-xs lg:max-w-none"
            priority
          />
          <div className="grid gap-2 sm:grid-cols-2">
            {game.hints.map((hint, index) => (
              <HintCard
                key={hint.key}
                hint={hint}
                index={index}
                ready={index === nextIndex}
                onReveal={() => void revealHint()}
                disabled={acting}
              />
            ))}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-bg-card px-4 py-3">
          <div className="flex items-center gap-2 text-xs text-text-secondary">
            <ShieldQuestion className="h-4 w-4 text-cyan-300" />
            Открыто {game.hints_revealed} из {game.hints_total} · осталось{' '}
            {game.hints_remaining}
          </div>
          <Button
            variant="secondary"
            size="sm"
            disabled={acting || game.hints_revealed >= game.hints_total}
            onClick={() => void revealHint()}
            leftIcon={<Eye className="h-3.5 w-3.5" />}
          >
            {game.hints_revealed >= game.hints_total
              ? 'Все подсказки открыты'
              : 'Открыть следующую'}
          </Button>
        </div>

        {game.awaiting_next && game.round_result ? (
          <RoundResult
            game={game}
            acting={acting}
            onNext={() => {
              void act('next_round');
              playSfx('start');
              setAnswer('');
            }}
          />
        ) : (
          <motion.div
            animate={wrongFeedback ? { x: [0, -8, 8, -5, 5, 0] } : { x: 0 }}
            transition={{ duration: 0.4 }}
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
              <p className="text-sm font-bold text-text-primary">Ваш ответ</p>
              <span className="text-xs text-text-muted">
                Попытки: {game.attempts}/{game.max_attempts}
              </span>
            </div>
            <div className="flex flex-col gap-2 sm:flex-row">
              <Input
                placeholder="Введите имя футболиста..."
                value={answer}
                autoComplete="off"
                disabled={!game.can_answer}
                leftIcon={<Search className="h-4 w-4" />}
                onChange={(event) => setAnswer(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') {
                    event.preventDefault();
                    void submitAnswer();
                  }
                }}
              />
              <Button
                size="lg"
                className="sm:w-36"
                loading={acting}
                disabled={!answer.trim() || !game.can_answer}
                onClick={() => void submitAnswer()}
              >
                Ответить
              </Button>
            </div>
            <p className="mt-2 text-[11px] text-text-muted">
              {game.can_answer
                ? 'Поддерживаются латиница и кириллица. Если фамилия неоднозначна — введите имя и фамилию.'
                : 'Неверно. Откройте следующую подсказку, чтобы попробовать снова.'}
            </p>
          </motion.div>
        )}
      </div>
    </GameShell>
  );
}
