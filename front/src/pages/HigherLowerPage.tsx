import { AnimatePresence, motion } from 'framer-motion';
import { ArrowDown, ArrowUp, CheckCircle2, XCircle } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { GameHistoryPanel } from '@/components/games/GameHistoryPanel';
import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { PlayerCard } from '@/components/cards/PlayerCard';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { GAME_META, STAT_LABELS } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMiniGame } from '@/hooks/useMiniGame';
import { playSfx } from '@/services/soundService';
import type { HigherLowerState, GameActionResponse } from '@/types/api';

export default function HigherLowerPage() {
  useDocumentTitle('Higher or Lower');
  const meta = GAME_META.higher_lower;
  const [mode, setMode] = useState(meta.defaultMode);
  const [lastResponse, setLastResponse] = useState<GameActionResponse | null>(
    null,
  );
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
  } = useMiniGame('higher_lower');

  const previewGame = (state as unknown as HigherLowerState | null) ?? null;
  const previewLogLength = previewGame?.log?.length ?? 0;
  const previewLastEntry = previewGame?.log?.[previewLogLength - 1];
  const playedRoundRef = useRef(0);
  useEffect(() => {
    if (!previewLastEntry || previewLogLength === playedRoundRef.current) {
      return;
    }
    playedRoundRef.current = previewLogLength;
    playSfx(previewLastEntry.correct ? 'correct' : 'wrong');
  }, [previewLastEntry, previewLogLength]);

  if (!session) {
    return (
      <div className="space-y-5">
        <GameStartCard
          meta={meta}
          mode={mode}
          onModeChange={setMode}
          onStart={() => start(mode)}
          loading={starting}
          rules={[
            'Сравните двух футболистов по выбранной характеристике.',
            'Higher — у следующего игрока значение выше, Lower — ниже.',
            'Серия правильных ответов повышает множитель очков до ×5.',
            'Равные значения не попадают в раунд — сравнение всегда однозначно.',
            'Classic: 7 раундов и одна ошибка. Endless: игра до 3 ошибок.',
          ]}
        >
          <div className="flex flex-wrap gap-2">
            <Badge variant="success">Classic</Badge>
            <Badge variant="info">Endless</Badge>
            <Badge variant="purple">Daily</Badge>
            <Badge variant="gold">Множитель до ×5</Badge>
          </div>
        </GameStartCard>
        <GameHistoryPanel gameCode="higher_lower" />
      </div>
    );
  }

  const game = (state as unknown as HigherLowerState) ?? null;
  const stat = game?.stat ?? 'overall_rating';
  const statLabel = STAT_LABELS[stat] ?? stat;
  const currentValue = game?.current?.stats?.[stat as keyof typeof game.current.stats];
  const isEndless = (game?.mode ?? mode) === 'endless';
  const lastLog = lastResponse?.state
    ? ((lastResponse.state as unknown as HigherLowerState).log ?? []).slice(-1)[0]
    : undefined;
  const log = game?.log ?? [];
  let streak = 0;
  for (let index = log.length - 1; index >= 0; index -= 1) {
    if (!log[index]?.correct) {
      break;
    }
    streak += 1;
  }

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
            (game?.mistakes ?? 0) >= (game?.max_mistakes ?? 1)
              ? 'lose'
              : 'win'
          }
          outcomeLabel={
            (game?.mistakes ?? 0) >= (game?.max_mistakes ?? 1)
              ? 'Серия прервана'
              : 'Серия завершена'
          }
          onReplay={() => {
            setLastResponse(null);
            replay(game?.mode ?? mode);
          }}
          replayLoading={starting}
        >
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <div className="rounded-xl border border-border bg-bg-secondary p-3 text-center">
              <p className="font-score text-xl font-bold text-text-primary">
                {Number(result.result_data.rounds_played ?? game?.log.length ?? 0)}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Раундов
              </p>
            </div>
            <div className="rounded-xl border border-accent-primary/20 bg-accent-primary/5 p-3 text-center">
              <p className="font-score text-xl font-bold text-accent-primary">
                {Number(result.result_data.correct_answers ?? game?.correct_answers ?? 0)}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Верных
              </p>
            </div>
            <div className="rounded-xl border border-red/20 bg-red/5 p-3 text-center">
              <p className="font-score text-xl font-bold text-red">
                {Number(result.result_data.mistakes ?? game?.mistakes ?? 0)}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Ошибок
              </p>
            </div>
            <div className="rounded-xl border border-gold/20 bg-gold/5 p-3 text-center">
              <p className="font-score text-xl font-bold text-gold">
                {Number(result.result_data.best_streak ?? game?.best_streak ?? 0)}
              </p>
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Лучшая серия
              </p>
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  const guess = async (choice: 'higher' | 'lower') => {
    const response = await act('guess', { choice });
    if (response) {
      setLastResponse(response);
    }
  };

  return (
    <GameShell
      title={meta.title}
      subtitle={`У кого выше ${statLabel}?`}
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex items-center gap-2">
          <Badge variant="success">
            <CheckCircle2 className="h-3 w-3" />
            <AnimatedNumber value={game?.score ?? 0} duration={500} />
          </Badge>
          <Badge variant="gold">×{game?.multiplier ?? 1}</Badge>
          <Badge variant="danger">
            Ошибки {game?.mistakes ?? 0}/{game?.max_mistakes ?? 1}
          </Badge>
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-text-primary">Раунд</p>
              <span className="text-xs text-text-secondary">
                {isEndless
                  ? `#${game?.round ?? 1} · до ${game?.max_mistakes ?? 3} ошибок`
                  : `${game?.round ?? 1} / ${game?.total_rounds ?? 7}`}
              </span>
            </div>
            {isEndless ? (
              <div className="mt-3 rounded-xl border border-red/20 bg-red/5 px-3 py-2.5 text-xs text-text-secondary">
                Endless продолжается, пока не закончатся карточки или не будет
                допущено {game?.max_mistakes ?? 3} ошибки.
              </div>
            ) : (
              <ProgressBar
                value={game?.round ?? 1}
                max={game?.total_rounds ?? 7}
                className="mt-3"
              />
            )}
            <p className="mt-3 text-xs text-text-secondary">
              Ошибок допустимо: {game?.max_mistakes ?? 1}
            </p>
            <div className="mt-3 flex items-center justify-between rounded-xl border border-gold/20 bg-gold/[0.05] px-3 py-2">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-text-secondary">
                Серия
              </span>
              <span className="flex items-baseline gap-1 font-score text-lg font-bold text-gold">
                <AnimatedNumber value={streak} duration={400} />
                <span className="text-[10px] font-medium text-gold/60">верно</span>
              </span>
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-center">
              <div className="rounded-xl border border-gold/20 bg-gold/5 py-2">
                <p className="font-score text-lg font-bold text-gold">
                  ×{game?.multiplier ?? 1}
                </p>
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Множитель
                </p>
              </div>
              <div className="rounded-xl border border-purple/20 bg-purple/5 py-2">
                <p className="font-score text-lg font-bold text-purple">
                  {game?.best_streak ?? 0}
                </p>
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Лучшая серия
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <p className="mb-2 text-sm font-semibold text-text-primary">
              Категории сравнения
            </p>
            <div className="grid grid-cols-2 gap-1.5">
              {Object.entries(STAT_LABELS).map(([key, label]) => (
                <div
                  key={key}
                  className={`rounded-lg border px-2 py-1.5 text-[10px] font-semibold capitalize ${
                    key === stat
                      ? 'border-accent-primary/40 bg-accent-primary/10 text-accent-primary'
                      : 'border-border bg-bg-secondary text-text-muted'
                  }`}
                >
                  {label}
                </div>
              ))}
            </div>
            <p className="mt-2 text-[10px] text-text-muted">
              Характеристика меняется каждый раунд.
            </p>
          </div>
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <p className="mb-2 text-sm font-semibold text-text-primary">
              Последние раунды
            </p>
            <div className="space-y-1.5">
              {(game?.log ?? [])
                .slice(-5)
                .reverse()
                .map((entry) => (
                  <div
                    key={entry.round}
                    className="flex items-center justify-between rounded-lg border border-border bg-bg-secondary px-2.5 py-1.5 text-[11px]"
                  >
                    <span className="text-text-muted">#{entry.round}</span>
                    <span className="truncate px-2 text-text-secondary">
                      {entry.current_value} → {entry.next_value}
                    </span>
                    {entry.correct ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-accent-primary" />
                    ) : (
                      <XCircle className="h-3.5 w-3.5 text-red" />
                    )}
                  </div>
                ))}
              {(game?.log?.length ?? 0) === 0 && (
                <p className="text-xs text-text-muted">
                  Сделайте первый выбор.
                </p>
              )}
            </div>
          </div>
        </div>
      }
    >
      <div className="space-y-4">
        <div className="grid items-stretch gap-3 sm:grid-cols-[1fr_auto_1fr]">
          <div>
            <p className="mb-2 text-center text-[10px] font-bold uppercase tracking-[0.2em] text-text-muted">
              Игрок A
            </p>
            <AnimatePresence mode="popLayout" initial={false}>
              {game?.current ? (
                <motion.div
                  key={game.current.card_id}
                  initial={{ opacity: 0, x: 34, rotate: 1.5 }}
                  animate={{ opacity: 1, x: 0, rotate: 0 }}
                  exit={{ opacity: 0, x: -34, scale: 0.96 }}
                  transition={{ type: 'spring', stiffness: 320, damping: 30 }}
                  className={
                    lastLog
                      ? `rounded-2xl ring-2 ${
                          lastLog.correct
                            ? 'ring-accent-primary/45'
                            : 'ring-red/45'
                        }`
                      : ''
                  }
                >
                  <PlayerCard card={game.current} size="md" highlightStat={stat} />
                </motion.div>
              ) : null}
            </AnimatePresence>
          </div>

          <div className="flex flex-col items-center justify-center gap-2 py-2">
            <div className="rounded-2xl border border-border bg-bg-card px-3 py-2 text-center">
              <p className="text-[10px] uppercase tracking-wide text-text-muted">
                Показатель
              </p>
              <p className="text-sm font-bold text-accent-primary">{statLabel}</p>
              <p className="mt-1 font-display text-2xl font-extrabold text-text-primary">
                {typeof currentValue === 'number' ? (
                  <AnimatedNumber value={currentValue} duration={450} />
                ) : (
                  '—'
                )}
              </p>
            </div>
            <span className="text-[10px] font-bold uppercase tracking-wide text-text-muted">
              vs
            </span>
          </div>

          <div>
            <p className="mb-2 text-center text-[10px] font-bold uppercase tracking-[0.2em] text-text-muted">
              Игрок B
            </p>
            <AnimatePresence mode="popLayout" initial={false}>
              {game?.next ? (
                <motion.div
                  key={game.next.card_id}
                  initial={{ opacity: 0, x: 34, scale: 0.97 }}
                  animate={{ opacity: 1, x: 0, scale: 1 }}
                  exit={{ opacity: 0, x: 34, scale: 0.96 }}
                  transition={{ type: 'spring', stiffness: 320, damping: 30 }}
                >
                  <PlayerCard card={game.next} size="md" highlightStat={stat} />
                </motion.div>
              ) : null}
            </AnimatePresence>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <Button
            size="lg"
            variant="secondary"
            loading={acting}
            onClick={() => void guess('higher')}
            leftIcon={<ArrowUp className="h-5 w-5 text-accent-primary" />}
          >
            Higher · значение выше
          </Button>
          <Button
            size="lg"
            variant="secondary"
            loading={acting}
            onClick={() => void guess('lower')}
            leftIcon={<ArrowDown className="h-5 w-5 text-red" />}
          >
            Lower · значение ниже
          </Button>
        </div>

        <AnimatePresence mode="wait">
          {lastLog && (
            <motion.div
              key={`${lastLog.round}-${lastLog.correct}`}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border px-4 py-3 text-sm ${
                lastLog.correct
                  ? 'border-accent-primary/30 bg-accent-primary/10 text-accent-primary'
                  : 'border-red/30 bg-red/10 text-red'
              }`}
            >
              <span className="flex items-center gap-2 font-semibold">
                {lastLog.correct ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : (
                  <XCircle className="h-4 w-4" />
                )}
                {lastLog.correct ? 'Верно!' : 'Неверно'}
              </span>
              <span className="flex items-center gap-2 text-xs">
                <motion.span
                  key={`banner-arrow-${lastLog.round}`}
                  initial={{
                    y: lastLog.next_value > lastLog.current_value ? 5 : -5,
                    opacity: 0,
                  }}
                  animate={{ y: 0, opacity: 1 }}
                  transition={{ type: 'spring', stiffness: 420, damping: 18 }}
                  className="inline-flex"
                >
                  {lastLog.next_value > lastLog.current_value ? (
                    <ArrowUp className="h-3 w-3" />
                  ) : (
                    <ArrowDown className="h-3 w-3" />
                  )}
                </motion.span>
                {lastLog.current_player}: {lastLog.current_value} ·{' '}
                {lastLog.next_player}: {lastLog.next_value}
                <span className="font-bold">
                  {lastLog.next_value > lastLog.current_value ? '+' : ''}
                  {lastLog.next_value - lastLog.current_value}
                </span>
              </span>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </GameShell>
  );
}
