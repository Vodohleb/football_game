import { AnimatePresence, motion } from 'framer-motion';
import {
  BriefcaseBusiness,
  Clock3,
  Flame,
  Heart,
  Search,
  Sparkles,
  Trophy,
} from 'lucide-react';
import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { CareerTimeline } from '@/components/games/CareerTimeline';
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
import { GAME_META } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playSfx } from '@/services/soundService';
import { notify } from '@/stores/notificationStore';
import type {
  CareerEntry,
  GuessPlayerState,
  MiniGamePlayerProfile,
} from '@/types/api';
import { formatNumber } from '@/utils/format';

const MODE_LABEL: Record<string, string> = {
  classic: 'Classic',
  endless: 'Endless',
  daily: 'Daily',
};

const DIFFICULTIES = [
  {
    key: 'easy',
    label: 'Лёгкая',
    description: '4 попытки · мягкий множитель',
  },
  {
    key: 'medium',
    label: 'Средняя',
    description: '3 попытки · стандартный множитель',
  },
  {
    key: 'hard',
    label: 'Сложная',
    description: '2 попытки · +15% к очкам',
  },
];

function RoundResult({
  game,
  onNext,
  acting,
}: {
  game: GuessPlayerState;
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
      <div className="flex items-center gap-2">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-primary/15 text-accent-primary">
          <Trophy className="h-4 w-4" />
        </span>
        <div>
          <p className="text-sm font-bold text-text-primary">
            {result.correct ? 'Верно!' : 'Раунд завершён'}
          </p>
          <p className="text-[11px] text-text-muted">
            Раунд {game.round} · +{formatNumber(result.points)} очков
          </p>
        </div>
      </div>
      <GameProfilePanel profile={result.profile} className="mt-4" />
      {game.awaiting_next && (
        <Button
          className="mt-4"
          fullWidth
          loading={acting}
          onClick={onNext}
          leftIcon={<Flame className="h-4 w-4" />}
        >
          Следующий футболист
        </Button>
      )}
    </motion.div>
  );
}

export function GuessPlayerGame() {
  const meta = GAME_META.guess_player;
  const navigate = useNavigate();
  useDocumentTitle(meta.title);
  const [mode, setMode] = useState(meta.defaultMode);
  const [difficulty, setDifficulty] = useState('medium');

  const changeMode = (value: string) => {
    setMode(value);
    if (value === 'daily') {
      setDifficulty('medium');
    }
  };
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
  } = useMiniGame('guess_player');

  if (!session) {
    return (
      <div className="space-y-5">
        <GameStartCard
          meta={meta}
          mode={mode}
          onModeChange={changeMode}
          onStart={() =>
            start(mode, undefined, mode === 'daily' ? 'medium' : difficulty)
          }
          loading={starting}
          showCover={false}
          rules={[
            'Сразу показываем фото, национальность, позицию и всю карьеру.',
            'Ответьте как можно быстрее — за скорость начисляется бонус.',
            'Можно ответить только фамилией; регистр и раскладка не важны.',
            'Endless: серия продолжается, пока ответы верные.',
            'Daily: один футболист для всех, сложность фиксирована, награда — раз в день.',
          ]}
        >
          <div className="space-y-2">
            {DIFFICULTIES.map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setDifficulty(item.key)}
                disabled={mode === 'daily'}
                className={`flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
                  difficulty === item.key
                    ? 'border-blue/50 bg-blue/10'
                    : 'border-border bg-bg-secondary hover:border-blue/30'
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
                  <Badge variant="info">Выбрано</Badge>
                )}
              </button>
            ))}
            {mode === 'daily' && (
              <p className="rounded-lg border border-gold/20 bg-gold/[0.06] px-3 py-2 text-[10px] text-gold/90">
                В Daily Challenge сложность фиксирована — средняя. Это
                обеспечивает честный рейтинг.
              </p>
            )}
          </div>
        </GameStartCard>
        <div className="grid gap-5 lg:grid-cols-2">
          <GameHistoryPanel gameCode="guess_player" />
          <DailyLeaderboard gameCode="guess_player" />
        </div>
      </div>
    );
  }

  const game = state as unknown as GuessPlayerState | null;
  if (!game) {
    return null;
  }

  const answerName = String(result?.result_data?.answer ?? game.answer ?? '—');
  const resultProfile = result?.result_data?.player as
    | MiniGamePlayerProfile
    | undefined;
  const resultCareer = (result?.result_data?.career ?? []) as CareerEntry[];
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
          outcomeLabel={solved ? 'Футболист угадан' : 'Попробуйте ещё раз'}
          onReplay={
            isDaily
              ? undefined
              : () => {
                  setAnswer('');
                  replay(game.mode, undefined, game.difficulty);
                }
          }
          replayLoading={starting}
          actions={
            isDaily ? (
              <div className="flex flex-col gap-2 sm:flex-row">
                <Button fullWidth variant="secondary" disabled>
                  Daily на сегодня завершён
                </Button>
                <Button
                  fullWidth
                  onClick={() => navigate('/app/games')}
                >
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
            {resultCareer.length > 0 && (
              <CareerTimeline entries={resultCareer} compact />
            )}
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {[
                ['Раунды', result.result_data?.rounds],
                ['Верно', result.result_data?.correct_count],
                ['Ошибки', result.result_data?.wrong_count],
                ['Серия', result.result_data?.best_streak],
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

  const submitAnswer = async () => {
    if (!answer.trim() || acting || game.awaiting_next) {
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
        `Осталось попыток: ${Math.max(
          0,
          game.max_attempts - (game.attempts + 1),
        )}`,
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
      subtitle="Угадайте футболиста по фото и карьере"
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="purple">{MODE_LABEL[game.mode] ?? game.mode}</Badge>
          <Badge variant="info">{game.player_difficulty_label}</Badge>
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
              <Flame className="h-3 w-3" />
              {formatNumber(game.score)} · серия {game.streak}
            </Badge>
          )}
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center gap-2">
              <Clock3 className="h-4 w-4 text-blue" />
              <p className="text-sm font-semibold text-text-primary">Раунд</p>
              <span className="ml-auto text-xs text-text-muted">
                {game.round}
              </span>
            </div>
            <div className="mt-3 space-y-1.5 text-xs text-text-secondary">
              <p className="flex justify-between">
                <span>База за игрока</span>
                <span className="font-bold text-text-primary">
                  {game.base_score}
                </span>
              </p>
              <p className="flex justify-between">
                <span>Бонус за скорость</span>
                <span className="font-bold text-text-primary">до 60</span>
              </p>
              <p className="flex justify-between">
                <span>Штраф за ошибку</span>
                <span className="font-bold text-red">−10</span>
              </p>
            </div>
          </div>
          <div className="rounded-2xl border border-border bg-bg-card p-4 text-xs text-text-secondary">
            <p className="font-semibold text-text-primary">Подсказка</p>
            <p className="mt-2 leading-relaxed">
              Можно ответить только фамилией. Регистр и раскладка не важны.
              Если фамилия неоднозначна (например, Ronaldo), введите имя и
              фамилию.
            </p>
          </div>
        </div>
      }
    >
      <div className="space-y-4">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="relative overflow-hidden rounded-3xl border border-blue/20 bg-gradient-to-br from-[#0b1c33] via-bg-card to-bg-secondary p-5"
        >
          <div className="pointer-events-none absolute inset-0 grid-pattern opacity-25" />
          <div className="pointer-events-none absolute -right-5 -top-8 select-none font-display text-8xl font-black text-white/[0.04]">
            ?
          </div>
          <div className="relative grid gap-5 lg:grid-cols-[minmax(0,280px)_minmax(0,1fr)]">
            <QuizPlayerPhoto
              name=""
              photoUrl={game.photo_url}
              className="mx-auto max-w-xs lg:max-w-none"
              priority
            />
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue/15 text-blue">
                  <BriefcaseBusiness className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-blue/70">
                    Досье · раунд {game.round}
                  </p>
                  <p className="text-sm font-bold text-text-primary">
                    Кто этот футболист?
                  </p>
                </div>
                <div className="ml-auto flex flex-wrap items-center gap-2">
                  <Badge variant="info">
                    <CountryFlag
                      nationality={game.nationality}
                      code={game.nationality_code}
                      size="xs"
                    />
                    {game.nationality}
                  </Badge>
                  <Badge variant="default">{game.position}</Badge>
                  <Badge variant="default">
                    {game.career.length}{' '}
                    {game.career.length === 1 ? 'клуб' : 'клубов'}
                  </Badge>
                  {game.is_retired && (
                    <Badge variant="default">Завершил карьеру</Badge>
                  )}
                </div>
              </div>
              {(game.career_start_year || game.career_end_year) && (
                <p className="mt-2 text-[11px] font-semibold text-text-muted">
                  Карьера:{' '}
                  {game.career_start_year ?? '—'}–
                  {game.career_end_year ?? 'н.в.'}
                </p>
              )}
              <div className="mt-4">
                <CareerTimeline entries={game.career} />
              </div>
            </div>
          </div>
        </motion.div>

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
                disabled={!answer.trim()}
                onClick={() => void submitAnswer()}
              >
                Ответить
              </Button>
            </div>
            <p className="mt-2 text-[11px] text-text-muted">
              Поддерживаются латиница и кириллица. Достаточно фамилии.
            </p>
          </motion.div>
        )}
      </div>
    </GameShell>
  );
}
