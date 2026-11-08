import { useMutation } from '@tanstack/react-query';
import {
  ArrowRight,
  Copy,
  DoorOpen,
  KeyRound,
  Plus,
  Swords,
  Users,
} from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { GameIcon } from '@/components/games/GameIcon';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { PVP_GAMES } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { pvpService } from '@/services/pvpService';
import { notify } from '@/stores/notificationStore';
import { usePvpStore } from '@/stores/pvpStore';
import { errorMessage } from '@/utils/errors';

const GAME_COPY: Record<
  string,
  { desc: string; bullets: string[]; accent: string }
> = {
  pvp_penalty: {
    desc: '5 раундов пенальти. Побеждает тот, кто забьёт больше.',
    bullets: ['9 секторов', 'Случайный вратарь', 'ELO'],
    accent: '#ff6d79',
  },
  pvp_quiz: {
    desc: '5 вопросов о клубах футболистов. Одинаковые вопросы для обоих.',
    bullets: ['5 вопросов', 'Клубы', 'ELO'],
    accent: '#38d6ff',
  },
};

export default function RoomsPage() {
  useDocumentTitle('Игровые комнаты');
  const navigate = useNavigate();
  const setLastRoom = usePvpStore((state) => state.setLastRoom);
  const lastRoomId = usePvpStore((state) => state.lastRoomId);
  const lastGameCode = usePvpStore((state) => state.lastGameCode);
  const [gameCode, setGameCode] = useState('pvp_penalty');
  const [joinCode, setJoinCode] = useState('');

  const createMutation = useMutation({
    mutationFn: () => pvpService.createRoom(gameCode),
    onSuccess: (room) => {
      setLastRoom(room.id, room.game_code);
      notify.success('Комната создана', `Код: ${room.code}`);
      navigate(`/app/competitions/rooms/${room.id}`);
    },
    onError: (error) =>
      notify.error('Не удалось создать комнату', errorMessage(error)),
  });

  const joinMutation = useMutation({
    mutationFn: () => pvpService.joinRoom(joinCode.trim().toUpperCase()),
    onSuccess: (room) => {
      setLastRoom(room.id, room.game_code);
      notify.success('Вы подключились', `Комната ${room.code}`);
      navigate(`/app/competitions/rooms/${room.id}`);
    },
    onError: (error) =>
      notify.error('Не удалось подключиться', errorMessage(error)),
  });

  return (
    <div className="space-y-5">
      <section className="tunnel-banner noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-transparent" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-purple/15 blur-3xl animate-spotlight" />
        <div className="relative flex flex-col gap-5 p-5 sm:p-7 lg:flex-row lg:items-center lg:justify-between lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="purple" dot>
                Приватный матч
              </Badge>
              <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                Комната по коду
              </span>
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl">
              Игровые <span className="text-gradient">комнаты</span>
            </h1>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-text-secondary">
              Создайте комнату и поделитесь кодом с другом. Матч начнётся
              автоматически, когда оба игрока нажмут «Готов».
            </p>
          </div>
          <Link to="/app/competitions/quick-match">
            <Button
              size="lg"
              variant="secondary"
              rightIcon={<ArrowRight className="h-4 w-4" />}
            >
              Быстрый поиск соперника
            </Button>
          </Link>
        </div>
      </section>

      {lastRoomId && (
        <div className="premium-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl border-gold/40 px-4 py-3">
          <div className="flex flex-wrap items-center gap-2 text-sm text-gold">
            <DoorOpen className="h-4 w-4" />
            Незавершённая комната
            {lastGameCode && (
              <Badge variant="gold">{lastGameCode.replace('pvp_', '')}</Badge>
            )}
          </div>
          <Link to={`/app/competitions/rooms/${lastRoomId}`}>
            <Button
              size="sm"
              variant="gold"
              rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
            >
              Вернуться в комнату
            </Button>
          </Link>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="premium-panel relative overflow-hidden rounded-3xl p-5 sm:p-6">
          <div className="pointer-events-none absolute -right-10 -top-16 h-44 w-44 rounded-full bg-accent-primary/10 blur-3xl" />
          <div className="relative flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-accent-primary/20 bg-accent-primary/10 text-accent-primary">
              <Plus className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-lg font-extrabold text-text-primary">
                Создать комнату
              </h2>
              <p className="text-xs text-text-secondary">
                Вы станете хостом, друг подключится по коду
              </p>
            </div>
          </div>

          <div className="relative mt-5 space-y-2">
            {PVP_GAMES.map((game) => {
              const copy = GAME_COPY[game.value] ?? GAME_COPY.pvp_penalty;
              const selected = gameCode === game.value;
              return (
                <button
                  key={game.value}
                  type="button"
                  onClick={() => setGameCode(game.value)}
                  className={`group relative flex w-full items-center gap-3 overflow-hidden rounded-2xl border px-3 py-3 text-left transition-all ${
                    selected
                      ? 'border-accent-primary/40 bg-accent-primary/10'
                      : 'border-border bg-bg-secondary hover:border-white/20'
                  }`}
                >
                  <span
                    className="pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full blur-2xl transition-opacity"
                    style={{
                      background: copy.accent,
                      opacity: selected ? 0.22 : 0.08,
                    }}
                  />
                  <GameIcon code={game.value} size="md" />
                  <span className="relative min-w-0 flex-1">
                    <span className="flex flex-wrap items-center gap-2 text-sm font-bold text-text-primary">
                      {game.label}
                      {selected && <Badge variant="success">Выбрано</Badge>}
                    </span>
                    <span className="mt-0.5 block text-[11px] text-text-secondary">
                      {copy.desc}
                    </span>
                    <span className="mt-2 flex flex-wrap gap-1">
                      {copy.bullets.map((bullet) => (
                        <span
                          key={bullet}
                          className="rounded-full border border-border bg-black/20 px-2 py-0.5 text-[9px] font-semibold text-text-muted"
                        >
                          {bullet}
                        </span>
                      ))}
                    </span>
                  </span>
                </button>
              );
            })}
          </div>

          <Button
            className="relative mt-5"
            size="lg"
            fullWidth
            loading={createMutation.isPending}
            onClick={() => createMutation.mutate()}
            leftIcon={<Plus className="h-4 w-4" />}
          >
            Создать комнату
          </Button>
        </div>

        <div className="premium-panel relative overflow-hidden rounded-3xl p-5 sm:p-6">
          <div className="pointer-events-none absolute -right-10 -top-16 h-44 w-44 rounded-full bg-purple/10 blur-3xl" />
          <div className="relative flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-purple/20 bg-purple/10 text-purple">
              <KeyRound className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-lg font-extrabold text-text-primary">
                Подключиться
              </h2>
              <p className="text-xs text-text-secondary">
                Введите код комнаты, который прислал друг
              </p>
            </div>
          </div>

          <div className="relative mt-5">
            <Input
              label="Код комнаты"
              placeholder="Например, A1B2C3"
              value={joinCode}
              maxLength={16}
              className="text-center font-mono text-lg uppercase tracking-[0.3em]"
              leftIcon={<KeyRound className="h-4 w-4" />}
              onChange={(event) =>
                setJoinCode(event.target.value.toUpperCase())
              }
              onKeyDown={(event) => {
                if (event.key === 'Enter' && joinCode.trim().length >= 4) {
                  joinMutation.mutate();
                }
              }}
            />
            <Button
              className="mt-3"
              size="lg"
              fullWidth
              variant="secondary"
              loading={joinMutation.isPending}
              disabled={joinCode.trim().length < 4}
              onClick={() => joinMutation.mutate()}
              leftIcon={<Users className="h-4 w-4" />}
            >
              Подключиться к комнате
            </Button>
          </div>

          <div className="relative mt-5 rounded-2xl border border-border bg-bg-secondary p-4 text-xs text-text-secondary">
            <p className="flex items-center gap-1.5 text-sm font-bold text-text-primary">
              <Swords className="h-4 w-4 text-accent-primary" />
              Как проходит матч
            </p>
            <ol className="mt-3 space-y-2">
              {[
                'Создатель выбирает режим и создаёт комнату.',
                'Второй игрок вводит код комнаты.',
                'Оба нажимают «Готов» — матч начинается автоматически.',
              ].map((step, index) => (
                <li key={step} className="flex items-start gap-2.5">
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent-primary/10 text-[10px] font-bold text-accent-primary">
                    {index + 1}
                  </span>
                  {step}
                </li>
              ))}
            </ol>
          </div>

          <div className="relative mt-3 flex items-center gap-2 rounded-xl border border-border bg-bg-secondary px-3 py-2 text-[11px] text-text-muted">
            <Copy className="h-3.5 w-3.5 text-accent-primary" />
            Код можно скопировать в лобби одним нажатием.
          </div>
        </div>
      </div>
    </div>
  );
}
