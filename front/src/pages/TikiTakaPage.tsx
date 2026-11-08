import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  CheckCircle2,
  ChevronRight,
  Grid3X3,
  Search,
  ShieldQuestion,
  Sparkles,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { GameHistoryPanel } from '@/components/games/GameHistoryPanel';
import { GameResultPanel } from '@/components/games/GameResultPanel';
import { GameShell } from '@/components/games/GameShell';
import { GameStartCard } from '@/components/games/GameStartCard';
import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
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
import type { TikiState } from '@/types/api';

const LINES = [
  [0, 1, 2],
  [3, 4, 5],
  [6, 7, 8],
  [0, 3, 6],
  [1, 4, 7],
  [2, 5, 8],
  [0, 4, 8],
  [2, 4, 6],
];

interface CellFeedback {
  cellId: number | null;
  ok: boolean;
  id: number;
}

export default function TikiTakaPage() {
  useDocumentTitle('Tiki-Taka-Toe');
  const meta = GAME_META.tiki_taka_toe;
  const [mode, setMode] = useState(meta.defaultMode);
  const [selectedCell, setSelectedCell] = useState<number | null>(null);
  const [search, setSearch] = useState('');
  const [feedback, setFeedback] = useState<CellFeedback | null>(null);
  const feedbackTimer = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (feedbackTimer.current !== null) {
        window.clearTimeout(feedbackTimer.current);
      }
    };
  }, []);
  const debouncedSearch = useDebouncedValue(search, 300);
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
  } = useMiniGame('tiki_taka_toe');

  const { data: players, isFetching } = useQuery({
    queryKey: ['players', 'tiki-taka', debouncedSearch],
    queryFn: () =>
      playerService.list({ name: debouncedSearch.trim(), limit: 8 }),
    enabled:
      selectedCell !== null && debouncedSearch.trim().length >= 2,
    staleTime: 30_000,
  });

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
            'Каждая ячейка — пересечение позиции и национальности.',
            'Введите футболиста, подходящего под оба условия.',
            'Одного игрока нельзя использовать дважды. Три ошибки завершают игру.',
            'Заполненные линии сетки подсвечиваются и считаются в статистике.',
          ]}
        >
          <div className="flex flex-wrap gap-2">
            <Badge variant="purple">Classic</Badge>
            <Badge variant="info">Daily</Badge>
            <Badge variant="success">9 ячеек</Badge>
            <Badge variant="gold">Линии сетки</Badge>
          </div>
        </GameStartCard>
        <GameHistoryPanel gameCode="tiki_taka_toe" />
      </div>
    );
  }

  const game = (state as unknown as TikiState) ?? null;
  const cells = game?.cells ?? [];
  const filled = game?.filled ?? {};
  const usedPlayerIds = new Set(
    Object.values(filled).map((entry) => entry.player_id),
  );
  const selected = selectedCell === null ? null : cells[selectedCell];
  const completedCells = new Set<number>();
  let completedLineCount = 0;
  LINES.forEach((line) => {
    const isComplete = line.every((index) => {
      const cell = cells[index];
      return cell ? Boolean(filled[String(cell.cell_id)]) : false;
    });
    if (isComplete) {
      completedLineCount += 1;
      line.forEach((index) => {
        const cell = cells[index];
        if (cell) {
          completedCells.add(cell.cell_id);
        }
      });
    }
  });

  if (result) {
    return (
      <GameShell
        title={meta.title}
        subtitle="Сетка заполнена"
        backTo="/app/games"
      >
        <GameResultPanel
          result={result}
          outcome={Object.keys(filled).length === cells.length ? 'win' : 'lose'}
          outcomeLabel={
            Object.keys(filled).length === cells.length
              ? 'Сетка собрана'
              : 'Не все ячейки заполнены'
          }
          onReplay={() => {
            setSelectedCell(null);
            setSearch('');
            replay(game?.mode ?? mode);
          }}
          replayLoading={starting}
        >
          <div className="space-y-3">
            <div className="grid grid-cols-3 gap-1.5">
              {cells.map((cell) => {
                const entry = filled[String(cell.cell_id)];
                return (
                  <div
                    key={cell.cell_id}
                    className={`flex aspect-square flex-col items-center justify-center gap-0.5 rounded-lg border p-1 text-center ${
                      entry
                        ? 'border-accent-primary/40 bg-accent-primary/10'
                        : 'border-border bg-bg-secondary'
                    }`}
                  >
                    <span className="text-[9px] font-bold text-text-secondary">
                      {cell.position}
                    </span>
                    <span className="max-w-full truncate text-[8px] text-text-muted">
                      {cell.nationality}
                    </span>
                    <span className="max-w-full truncate text-[8px] font-semibold text-accent-primary">
                      {entry?.player_name ?? '—'}
                    </span>
                  </div>
                );
              })}
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-xl border border-accent-primary/25 bg-accent-primary/10 py-2.5">
                <p className="font-score text-xl font-bold text-accent-primary">
                  {Object.keys(filled).length}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Верных ячеек
                </p>
              </div>
              <div className="rounded-xl border border-red/25 bg-red/10 py-2.5">
                <p className="font-score text-xl font-bold text-red">
                  {game?.mistakes ?? 0}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Ошибок
                </p>
              </div>
              <div className="rounded-xl border border-gold/25 bg-gold/10 py-2.5">
                <p className="font-score text-xl font-bold text-gold">
                  {game?.completed_lines ?? completedLineCount}
                </p>
                <p className="text-[10px] uppercase tracking-wide text-text-muted">
                  Линий сетки
                </p>
              </div>
            </div>
          </div>
        </GameResultPanel>
      </GameShell>
    );
  }

  const placePlayer = async (playerId: string) => {
    if (selectedCell === null) {
      return;
    }
    const cellId = selectedCell;
    const response = await act('place', {
      cell_id: cellId,
      player_id: playerId,
    });
    if (!response) {
      return;
    }
    if (response.message === 'Correct player') {
      playSfx('correct');
      setFeedback({ cellId, ok: true, id: Date.now() });
      notify.success('Верно!', 'Ячейка занята футболистом.');
      setSelectedCell(null);
    } else {
      playSfx('wrong');
      setFeedback({ cellId, ok: false, id: Date.now() });
      notify.warning('Не подходит', response.message ?? 'Попробуйте другого игрока');
    }
    if (feedbackTimer.current !== null) {
      window.clearTimeout(feedbackTimer.current);
    }
    feedbackTimer.current = window.setTimeout(() => {
      setFeedback(null);
      feedbackTimer.current = null;
    }, 1100);
    setSearch('');
  };

  return (
    <GameShell
      title={meta.title}
      subtitle="Выберите ячейку и найдите подходящего футболиста"
      backTo="/app/games"
      expiresAt={session.expiresAt}
      totalSeconds={session.timeLimitSeconds}
      onExpire={reset}
      headerRight={
        <div className="flex items-center gap-2">
          <Badge variant="success">
            <Sparkles className="h-3 w-3" />
            <AnimatedNumber value={game?.score ?? 0} duration={500} />
          </Badge>
          <Badge variant="gold">
            Линии {game?.completed_lines ?? 0}
          </Badge>
          <Badge variant="danger">
            Ошибки {game?.mistakes ?? 0}/{game?.max_mistakes ?? 3}
          </Badge>
        </div>
      }
      aside={
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <div className="flex items-center gap-2">
              <Grid3X3 className="h-4 w-4 text-purple" />
              <p className="text-sm font-semibold text-text-primary">
                Прогресс сетки
              </p>
            </div>
            <p className="mt-2 font-display text-3xl font-extrabold text-purple">
              <AnimatedNumber value={Object.keys(filled).length} duration={450} />
              <span className="text-lg text-text-muted"> / {cells.length}</span>
            </p>
            <p className="mt-1 text-xs text-text-secondary">
              Заполнено ячеек. За каждую верную — 20 очков.
            </p>
          </div>

          <div className="rounded-2xl border border-border bg-bg-card p-4">
            <p className="mb-2 flex items-center gap-2 text-sm font-semibold text-text-primary">
              <ShieldQuestion className="h-4 w-4 text-accent-primary" />
              Как играть
            </p>
            <ul className="space-y-1.5 text-xs text-text-secondary">
              <li>1. Нажмите на свободную ячейку.</li>
              <li>2. Введите имя футболиста.</li>
              <li>3. Выберите вариант из подсказок.</li>
              <li>4. Игрок должен подходить под позицию и страну.</li>
            </ul>
          </div>

          {selected && (
            <div className="rounded-2xl border border-accent-primary/30 bg-accent-primary/5 p-4">
              <p className="text-xs uppercase tracking-wide text-text-muted">
                Выбранная ячейка
              </p>
              <p className="mt-1 text-sm font-bold text-text-primary">
                {selected.position} · {selected.nationality}
              </p>
              <p className="mt-1 text-[11px] text-text-secondary">
                Нужен игрок этой позиции (или дополнительной) из этой страны.
              </p>
            </div>
          )}
        </div>
      }
    >
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border bg-bg-card px-3 py-2 text-xs">
          <span className="flex flex-wrap items-center gap-2 font-semibold text-text-secondary">
            <motion.span
              animate={{ opacity: [0.4, 1, 0.4] }}
              transition={{ duration: 1.8, repeat: Infinity }}
              className={`h-2 w-2 rounded-full ${
                selected ? 'bg-gold' : 'bg-accent-primary'
              }`}
            />
            <span className="text-text-primary">Ход игрока</span>
            <span className="text-text-muted">·</span>
            <span
              className={
                selected ? 'text-text-muted line-through' : 'text-accent-primary'
              }
            >
              1. Ячейка
            </span>
            <ChevronRight className="h-3 w-3 text-text-muted" />
            <span
              className={
                selected ? 'font-bold text-gold' : 'text-text-muted'
              }
            >
              2. Футболист
            </span>
            {selected && (
              <span className="hidden items-center gap-1 rounded-full border border-gold/25 bg-gold/10 px-2 py-0.5 text-[10px] font-bold text-gold sm:inline-flex">
                {selected.position} · {selected.nationality}
              </span>
            )}
          </span>
          {completedLineCount > 0 && (
            <span className="rounded-full border border-gold/30 bg-gold/10 px-2 py-0.5 font-bold text-gold">
              Линий собрано: {completedLineCount}
            </span>
          )}
        </div>
        <div className="mx-auto grid w-full max-w-2xl grid-cols-3 gap-2 sm:gap-3">
          {cells.map((cell) => {
            const entry = filled[String(cell.cell_id)];
            const isSelected = selectedCell === cell.cell_id;
            const isLine = completedCells.has(cell.cell_id);
            const cellFeedback =
              feedback && feedback.cellId === cell.cell_id ? feedback : null;
            return (
              <motion.button
                key={cell.cell_id}
                type="button"
                whileTap={{ scale: 0.97 }}
                animate={
                  cellFeedback && !cellFeedback.ok
                    ? { x: [0, -5, 5, -3, 3, 0] }
                    : { x: 0 }
                }
                onClick={() => {
                  playSfx('click');
                  setSelectedCell((current) =>
                    current === cell.cell_id ? null : cell.cell_id,
                  );
                }}
                className={`relative flex aspect-square flex-col items-center justify-center gap-1 rounded-2xl border p-2 text-center transition-all ${
                  entry
                    ? 'border-accent-primary/40 bg-accent-primary/10'
                    : isSelected
                      ? 'border-accent-primary bg-accent-primary/15 ring-2 ring-accent-primary/40'
                      : 'border-border bg-bg-card hover:border-accent-primary/40'
                } ${
                  cellFeedback
                    ? cellFeedback.ok
                      ? 'ring-2 ring-accent-primary/70'
                      : 'ring-2 ring-red/60'
                    : ''
                } ${
                  isLine
                    ? 'shadow-[0_0_24px_-6px_rgba(242,199,106,0.65)] ring-1 ring-gold/50'
                    : ''
                }`}
              >
                {isLine && (
                  <span className="absolute -top-1.5 left-1/2 -translate-x-1/2 rounded-full bg-gold px-1.5 py-0.5 text-[7px] font-extrabold uppercase tracking-wide text-[#2a1d00]">
                    Линия
                  </span>
                )}
                <span className="rounded-full bg-bg-hover px-2 py-0.5 text-[10px] font-bold text-text-secondary">
                  {cell.position}
                </span>
                <span className="max-w-full truncate text-[10px] text-text-muted">
                  {cell.nationality}
                </span>
                {entry ? (
                  <motion.span
                    key={entry.player_id}
                    initial={{ opacity: 0, scale: 0.6, y: 4 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    transition={{ type: 'spring', stiffness: 380, damping: 20 }}
                    className="mt-1 flex items-center gap-1 text-[11px] font-bold text-accent-primary"
                  >
                    <CheckCircle2 className="h-3 w-3 shrink-0" />
                    <span className="truncate">{entry.player_name}</span>
                  </motion.span>
                ) : (
                  <span className="mt-1 text-[10px] text-text-muted">
                    {isSelected ? 'Выбрано' : 'Свободно'}
                  </span>
                )}
              </motion.button>
            );
          })}
        </div>

        <div className="rounded-2xl border border-border bg-bg-card p-4 sm:p-5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <p className="text-sm font-bold text-text-primary">
              {selected
                ? `Футболист: ${selected.position} · ${selected.nationality}`
                : 'Выберите ячейку на сетке'}
            </p>
            {selected && (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => {
                  setSelectedCell(null);
                  setSearch('');
                }}
              >
                Сбросить
              </Button>
            )}
          </div>
          <Input
            placeholder={
              selected
                ? 'Начните вводить имя футболиста...'
                : 'Сначала выберите ячейку'
            }
            value={search}
            disabled={!selected}
            leftIcon={<Search className="h-4 w-4" />}
            onChange={(event) => setSearch(event.target.value)}
          />
          {selected && search.trim().length >= 2 && (
            <div className="mt-3 space-y-1.5">
              {isFetching && (
                <p className="text-xs text-text-muted">Поиск...</p>
              )}
              {(players?.data ?? []).map((player, index) => {
                const used = usedPlayerIds.has(player.id);
                return (
                  <motion.button
                    key={player.id}
                    type="button"
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.04 }}
                    disabled={acting || used}
                    onClick={() => void placePlayer(player.id)}
                    className="flex w-full items-center justify-between gap-3 rounded-xl border border-border bg-bg-secondary px-3 py-2 text-left transition-colors hover:border-accent-primary/50 hover:bg-bg-hover disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-semibold text-text-primary">
                        {player.full_name}
                      </span>
                      <span className="block truncate text-[11px] text-text-muted">
                        {player.primary_position} · {player.current_club}
                      </span>
                    </span>
                    <span className="shrink-0 text-[11px] text-text-secondary">
                      {used ? 'Уже использован' : player.nationality}
                    </span>
                  </motion.button>
                );
              })}
              {!isFetching && players?.data.length === 0 && (
                <p className="text-xs text-text-muted">Ничего не найдено.</p>
              )}
            </div>
          )}
        </div>
      </div>
    </GameShell>
  );
}
