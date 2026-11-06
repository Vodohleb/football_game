import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowRight,
  Check,
  Gauge,
  Layers3,
  Plus,
  Search,
  Shield,
  Sparkles,
  Star,
  Trash2,
  Users,
} from 'lucide-react';
import { useEffect, useMemo, useState, type DragEvent } from 'react';
import { Link } from 'react-router-dom';

import { CardPlaceholder, PlayerCard } from '@/components/cards/PlayerCard';
import { LoadingScreen } from '@/components/feedback/LoadingScreen';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input, Select } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { cardService } from '@/services/cardService';
import { squadService } from '@/services/squadService';
import { notify } from '@/stores/notificationStore';
import type { Formation } from '@/types/api';
import { errorMessage } from '@/utils/errors';
import { formatNumber } from '@/utils/format';

const SLOT_COORDS: Record<string, { x: number; y: number }> = {
  GK: { x: 50, y: 90 },
  LB: { x: 12, y: 72 },
  CB1: { x: 36, y: 74 },
  CB2: { x: 64, y: 74 },
  CB3: { x: 50, y: 74 },
  RB: { x: 88, y: 72 },
  LWB: { x: 10, y: 58 },
  RWB: { x: 90, y: 58 },
  CDM: { x: 50, y: 60 },
  CDM1: { x: 38, y: 60 },
  CDM2: { x: 62, y: 60 },
  CM1: { x: 30, y: 48 },
  CM2: { x: 50, y: 48 },
  CM3: { x: 70, y: 48 },
  LM: { x: 12, y: 48 },
  RM: { x: 88, y: 48 },
  CAM: { x: 50, y: 36 },
  LW: { x: 15, y: 22 },
  RW: { x: 85, y: 22 },
  ST: { x: 50, y: 12 },
  ST1: { x: 36, y: 12 },
  ST2: { x: 64, y: 12 },
};

function slotCoords(slotId: string, index: number) {
  return SLOT_COORDS[slotId] ?? { x: 20 + (index % 4) * 20, y: 15 + Math.floor(index / 4) * 25 };
}

export default function SquadPage() {
  useDocumentTitle('Мой состав');
  const queryClient = useQueryClient();
  const [selectedSquadId, setSelectedSquadId] = useState<string | null>(null);
  const [selectedSlot, setSelectedSlot] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [newName, setNewName] = useState('My Squad');
  const [newFormation, setNewFormation] = useState('4-3-3');
  const [playerSearch, setPlayerSearch] = useState('');
  const [showAllPositions, setShowAllPositions] = useState(false);
  const [dragOverSlot, setDragOverSlot] = useState<string | null>(null);
  const [draggingCardId, setDraggingCardId] = useState<string | null>(null);

  const { data: formations } = useQuery({
    queryKey: ['formations'],
    queryFn: squadService.formations,
    staleTime: 10 * 60_000,
  });
  const squadsQuery = useQuery({
    queryKey: ['squads'],
    queryFn: squadService.list,
  });
  const collectionQuery = useQuery({
    queryKey: ['collection', 'squad-picker'],
    queryFn: () => cardService.collection({ page: 1, limit: 100, sort: 'rating_desc' }),
  });
  const squadQuery = useQuery({
    queryKey: ['squads', selectedSquadId],
    queryFn: () => squadService.detail(selectedSquadId as string),
    enabled: Boolean(selectedSquadId),
  });

  const squads = squadsQuery.data ?? [];
  const squad = squadQuery.data;
  const formation = useMemo(
    () => formations?.find((item) => item.code === squad?.formation),
    [formations, squad?.formation],
  );
  const collection = collectionQuery.data?.data ?? [];

  useEffect(() => {
    if (!selectedSquadId && squads.length > 0) {
      const active = squads.find((item) => item.is_active) ?? squads[0];
      setSelectedSquadId(active.id);
    }
  }, [squads, selectedSquadId]);

  const invalidate = (squadId?: string) => {
    queryClient.invalidateQueries({ queryKey: ['squads'] });
    if (squadId) {
      queryClient.invalidateQueries({ queryKey: ['squads', squadId] });
    }
  };

  const createMutation = useMutation({
    mutationFn: () =>
      squadService.create({
        name: newName.trim(),
        formation: newFormation,
        is_active: squads.length === 0,
      }),
    onSuccess: (data) => {
      setSelectedSquadId(data.id);
      setCreateOpen(false);
      invalidate();
      notify.success('Состав создан', data.name);
    },
    onError: (error) => notify.error('Не удалось создать состав', errorMessage(error)),
  });

  const deleteMutation = useMutation({
    mutationFn: () => squadService.remove(selectedSquadId as string),
    onSuccess: () => {
      setSelectedSquadId(null);
      setDeleteOpen(false);
      invalidate();
      notify.success('Состав удалён');
    },
    onError: (error) => notify.error('Не удалось удалить состав', errorMessage(error)),
  });

  const slotMutation = useMutation({
    mutationFn: ({ slotId, userCardId }: { slotId: string; userCardId: string | null }) =>
      squadService.updateSlot(selectedSquadId as string, slotId, userCardId),
    onSuccess: () => {
      invalidate(selectedSquadId ?? undefined);
      setSelectedSlot(null);
      notify.success('Состав обновлён');
    },
    onError: (error) => notify.error('Не удалось изменить состав', errorMessage(error)),
  });

  const formationMutation = useMutation({
    mutationFn: (code: string) =>
      squadService.update(selectedSquadId as string, { formation: code }),
    onSuccess: () => {
      invalidate(selectedSquadId ?? undefined);
      notify.success('Схема изменена');
    },
    onError: (error) => notify.error('Не удалось изменить схему', errorMessage(error)),
  });

  const createModal = (
    <Modal
      open={createOpen}
      onClose={() => setCreateOpen(false)}
      title="Новый состав"
      description="Дайте составу имя и выберите схему. Игроков добавите на поле."
      size="sm"
      footer={
        <>
          <Button variant="secondary" onClick={() => setCreateOpen(false)}>
            Отмена
          </Button>
          <Button
            onClick={() => createMutation.mutate()}
            loading={createMutation.isPending}
            disabled={!newName.trim()}
          >
            Создать
          </Button>
        </>
      }
    >
      <div className="space-y-3">
        <Input
          label="Название"
          value={newName}
          onChange={(event) => setNewName(event.target.value)}
          maxLength={64}
        />
        <Select
          label="Схема"
          options={(formations ?? []).map((item: Formation) => ({
            value: item.code,
            label: item.name,
          }))}
          value={newFormation}
          onChange={(event) => setNewFormation(event.target.value)}
        />
      </div>
    </Modal>
  );

  if (squadsQuery.isLoading) {
    return <LoadingScreen label="Загружаем составы..." />;
  }

  if (squadsQuery.isError) {
    return (
      <ErrorState
        error={squadsQuery.error}
        onRetry={() => squadsQuery.refetch()}
      />
    );
  }

  if (squads.length === 0) {
    return (
      <div className="space-y-5">
        <PageHeader
          eyebrow="Мой клуб"
          title="Мой состав"
          subtitle="Создайте состав, выберите схему и расставьте карточки."
        />
        <EmptyState
          icon={<Shield className="h-6 w-6" />}
          title="У вас пока нет состава"
          description="Создайте первый состав и заполните его карточками из коллекции."
          action={
            <Button
              onClick={() => setCreateOpen(true)}
              leftIcon={<Plus className="h-4 w-4" />}
            >
              Создать состав
            </Button>
          }
        />
        {createModal}
      </div>
    );
  }

  const selectedSlotData = formation?.slots.find(
    (slot) => slot.slot_id === selectedSlot,
  );
  const usedUserCardIds = new Set(
    (squad?.players ?? []).map((player) => player.user_card_id),
  );
  const compatibleCards = collection
    .filter((userCard) => !usedUserCardIds.has(userCard.id))
    .filter((userCard) =>
      playerSearch.trim()
        ? userCard.card.player_full_name
            .toLowerCase()
            .includes(playerSearch.trim().toLowerCase())
        : true,
    )
    .filter((userCard) =>
      showAllPositions || !selectedSlotData
        ? true
        : userCard.card.position === selectedSlotData.position,
    )
    .sort((a, b) => {
      if (!selectedSlotData) return 0;
      const aMatch = a.card.position === selectedSlotData.position ? 1 : 0;
      const bMatch = b.card.position === selectedSlotData.position ? 1 : 0;
      return bMatch - aMatch || b.card.overall_rating - a.card.overall_rating;
    });

  const benchCards = collection
    .filter((userCard) => !usedUserCardIds.has(userCard.id))
    .sort((a, b) => b.card.overall_rating - a.card.overall_rating)
    .slice(0, 12);

  const handleDrop = (slotId: string, event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragOverSlot(null);
    const userCardId =
      event.dataTransfer.getData('text/plain') || draggingCardId;
    setDraggingCardId(null);
    if (userCardId) {
      slotMutation.mutate({ slotId, userCardId });
    }
  };

  const filledPercent =
    squad && squad.total_slots > 0
      ? Math.round((squad.filled_slots / squad.total_slots) * 100)
      : 0;
  const squadValue = (squad?.players ?? []).reduce(
    (sum, player) => sum + player.card.overall_rating,
    0,
  );

  return (
    <div className="space-y-5">
      <section className="pitch-banner noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-bg-primary/20" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-accent-primary/15 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute right-1/3 top-0 h-64 w-64 rounded-full bg-blue/10 blur-3xl" />

        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.2fr_0.8fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="success" dot>
                Мой клуб
              </Badge>
              {squad?.is_active && <Badge variant="gold">Активный состав</Badge>}
              {squad?.formation && (
                <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                  {squad.formation}
                </span>
              )}
            </div>

            <h1 className="mt-4 truncate font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl lg:text-5xl">
              {squad?.name ?? 'Мой состав'}
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Расставь карточки по позициям, следи за средним рейтингом и
              собирай состав под свою схему. Изменения сохраняются автоматически.
            </p>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Button
                size="lg"
                onClick={() => setCreateOpen(true)}
                leftIcon={<Plus className="h-4 w-4" />}
              >
                Новый состав
              </Button>
              <Link to="/app/club/collection">
                <Button
                  size="lg"
                  variant="secondary"
                  leftIcon={<Users className="h-4 w-4" />}
                >
                  Коллекция
                </Button>
              </Link>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-4 sm:gap-6">
            <div
              className="relative flex h-32 w-32 items-center justify-center rounded-full p-1.5"
              style={{
                background: `conic-gradient(#48d597 ${filledPercent}%, rgba(255,255,255,0.08) 0)`,
              }}
            >
              <div className="flex h-full w-full flex-col items-center justify-center rounded-full border border-white/10 bg-bg-primary/90 backdrop-blur">
                <span className="font-score text-3xl font-bold text-white">
                  {(squad?.rating ?? 0).toFixed(1)}
                </span>
                <span className="text-[9px] font-bold uppercase tracking-[0.18em] text-white/45">
                  Средний OVR
                </span>
              </div>
            </div>
            <div className="space-y-2">
              <div className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 backdrop-blur">
                <p className="text-[9px] uppercase tracking-wide text-white/45">
                  Слоты
                </p>
                <p className="font-score text-sm font-bold text-white">
                  {squad?.filled_slots ?? 0} / {squad?.total_slots ?? 11}
                </p>
              </div>
              <div className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 backdrop-blur">
                <p className="text-[9px] uppercase tracking-wide text-white/45">
                  Суммарный OVR
                </p>
                <p className="font-score text-sm font-bold text-gold">
                  {formatNumber(squadValue)}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="premium-panel rounded-2xl p-4">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
            <Layers3 className="h-3.5 w-3.5" />
            Состав
          </p>
          <Select
            className="mt-2"
            options={squads.map((item) => ({
              value: item.id,
              label: `${item.name}${item.is_active ? ' · активный' : ''}`,
            }))}
            value={selectedSquadId ?? ''}
            onChange={(event) => setSelectedSquadId(event.target.value)}
            aria-label="Выбор состава"
          />
        </div>
        <div className="premium-panel rounded-2xl p-4">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
            <Gauge className="h-3.5 w-3.5" />
            Схема
          </p>
          <Select
            className="mt-2"
            options={(formations ?? []).map((item: Formation) => ({
              value: item.code,
              label: item.name,
            }))}
            value={squad?.formation ?? '4-3-3'}
            onChange={(event) => formationMutation.mutate(event.target.value)}
            disabled={formationMutation.isPending}
            aria-label="Схема"
          />
        </div>
        <div className="premium-panel rounded-2xl p-4">
          <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
            <Sparkles className="h-3.5 w-3.5" />
            Прогресс
          </p>
          <div className="mt-2 flex items-baseline justify-between">
            <span className="font-score text-lg font-bold text-accent-primary">
              {filledPercent}%
            </span>
            <span className="text-[11px] text-text-muted">
              {squad?.filled_slots ?? 0}/{squad?.total_slots ?? 11}
            </span>
          </div>
          <ProgressBar
            value={squad?.filled_slots ?? 0}
            max={squad?.total_slots ?? 11}
            className="mt-2"
          />
        </div>
        <div className="premium-panel flex flex-col justify-between rounded-2xl p-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
                <Star className="h-3.5 w-3.5" />
                Управление
              </p>
              <p className="mt-2 truncate text-sm font-semibold text-text-primary">
                {squad?.name ?? '—'}
              </p>
            </div>
            <Link to="/app/club/collection">
              <Button variant="ghost" size="sm" className="px-2">
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="mt-2 justify-start text-red hover:bg-red/10 hover:text-red"
            onClick={() => setDeleteOpen(true)}
            leftIcon={<Trash2 className="h-3.5 w-3.5" />}
          >
            Удалить состав
          </Button>
        </div>
      </div>

      {squadQuery.isLoading ? (
        <LoadingScreen label="Загружаем состав..." />
      ) : squadQuery.isError ? (
        <ErrorState error={squadQuery.error} onRetry={() => squadQuery.refetch()} />
      ) : (
        <div className="grid gap-5 xl:grid-cols-[1fr_320px]">
          <div
            data-testid="squad-pitch"
            className="pitch-premium noise-overlay relative min-h-[520px] overflow-hidden rounded-3xl border border-white/10 p-3 sm:min-h-[600px]"
          >
            <div className="pointer-events-none absolute inset-x-0 top-0 h-28 bg-gradient-to-b from-black/55 to-transparent" />
            <div className="pointer-events-none absolute inset-3 rounded-2xl border border-white/15" />
            <div className="pointer-events-none absolute left-3 right-3 top-1/2 h-px -translate-y-1/2 bg-white/15" />
            <div className="pointer-events-none absolute left-1/2 top-3 h-28 w-52 -translate-x-1/2 rounded-b-2xl border border-white/15 sm:w-72" />
            <div className="pointer-events-none absolute left-1/2 top-3 h-14 w-28 -translate-x-1/2 rounded-b-xl border border-white/12 sm:w-40" />
            <div className="pointer-events-none absolute bottom-3 left-1/2 h-28 w-52 -translate-x-1/2 rounded-t-2xl border border-white/15 sm:w-72" />
            <div className="pointer-events-none absolute bottom-3 left-1/2 h-14 w-28 -translate-x-1/2 rounded-t-xl border border-white/12 sm:w-40" />
            <div className="pointer-events-none absolute left-1/2 top-1/2 h-28 w-28 -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/15" />
            <div className="pointer-events-none absolute left-1/2 top-1/2 h-1.5 w-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white/40" />
            <div className="pointer-events-none absolute left-1/2 top-1/2 h-44 w-44 -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent-primary/5 blur-2xl" />

            {(formation?.slots ?? []).map((slot, index) => {
              const coords = slotCoords(slot.slot_id, index);
              const placed = squad?.players.find(
                (player) => player.slot_id === slot.slot_id,
              );
              return (
                <div
                  key={slot.slot_id}
                  className={`absolute w-[19%] max-w-28 -translate-x-1/2 -translate-y-1/2 rounded-xl transition-shadow ${
                    dragOverSlot === slot.slot_id
                      ? 'ring-2 ring-accent-primary/70 shadow-[0_0_30px_-4px_rgba(72,213,151,0.55)]'
                      : ''
                  }`}
                  style={{ left: `${coords.x}%`, top: `${coords.y}%` }}
                  onDragOver={(event) => {
                    event.preventDefault();
                    setDragOverSlot(slot.slot_id);
                  }}
                  onDragLeave={() =>
                    setDragOverSlot((current) =>
                      current === slot.slot_id ? null : current,
                    )
                  }
                  onDrop={(event) => handleDrop(slot.slot_id, event)}
                >
                  {placed ? (
                    <PlayerCard
                      card={placed.card}
                      size="xs"
                      showStats={false}
                      onClick={() => setSelectedSlot(slot.slot_id)}
                    />
                  ) : (
                    <CardPlaceholder
                      position={slot.position}
                      className="h-20 sm:h-24"
                      onClick={() => {
                        setSelectedSlot(slot.slot_id);
                        setPlayerSearch('');
                        setShowAllPositions(false);
                      }}
                    />
                  )}
                  {placed && (
                    <p className="mt-1 text-center text-[9px] font-bold uppercase tracking-wider text-white/50">
                      {slot.position}
                    </p>
                  )}
                </div>
              );
            })}
          </div>

          <div className="space-y-4">
            <div className="premium-panel rounded-2xl p-4">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold text-text-primary">
                  Заполнение
                </p>
                <Badge variant="success">
                  {squad?.filled_slots ?? 0}/{squad?.total_slots ?? 11}
                </Badge>
              </div>
              <p className="mt-2 text-[11px] text-text-muted">
                {squad?.filled_slots ?? 0} из {squad?.total_slots ?? 11}{' '}
                позиций
              </p>
              <div className="mt-3 space-y-1.5">
                {(formation?.slots ?? []).map((slot) => {
                  const placed = squad?.players.find(
                    (player) => player.slot_id === slot.slot_id,
                  );
                  return (
                    <button
                      key={slot.slot_id}
                      type="button"
                      onClick={() => {
                        setSelectedSlot(slot.slot_id);
                        setPlayerSearch('');
                        setShowAllPositions(false);
                      }}
                      className="flex w-full items-center justify-between gap-2 rounded-lg border border-border bg-bg-secondary px-2.5 py-1.5 text-left text-xs transition-colors hover:border-accent-primary/40"
                    >
                      <span className="flex items-center gap-2">
                        <span className="w-9 font-bold text-text-muted">
                          {slot.position}
                        </span>
                        <span
                          className={
                            placed
                              ? 'truncate text-text-primary'
                              : 'text-text-muted'
                          }
                        >
                          {placed ? placed.card.player_name : 'Пусто'}
                        </span>
                      </span>
                      {placed ? (
                        <Check className="h-3.5 w-3.5 text-accent-primary" />
                      ) : (
                        <Plus className="h-3.5 w-3.5 text-text-muted" />
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="premium-panel rounded-2xl p-4 text-xs text-text-secondary">
              <p className="flex items-center gap-2 text-sm font-semibold text-text-primary">
                <Shield className="h-4 w-4 text-accent-primary" />
                Правила состава
              </p>
              <ul className="mt-2 space-y-1.5">
                <li>• 11 позиций по выбранной схеме.</li>
                <li>• Нельзя использовать одну карточку дважды.</li>
                <li>• Позиция карточки должна подходить ячейке.</li>
                <li>• Используются только ваши карточки.</li>
              </ul>
            </div>

            <div className="premium-panel rounded-2xl p-4">
              <p className="text-sm font-semibold text-text-primary">
                Сила состава
              </p>
              <p className="mt-1 font-display text-2xl font-extrabold text-text-primary">
                {formatNumber(squadValue)}
              </p>
              <p className="text-[11px] text-text-muted">суммарный OVR</p>
            </div>

            <div className="premium-panel rounded-2xl p-4">
              <div className="flex items-center justify-between gap-2">
                <p className="text-sm font-semibold text-text-primary">Скамейка</p>
                <span className="text-[10px] uppercase tracking-wide text-text-muted">
                  drag & drop
                </span>
              </div>
              <p className="mt-1 text-[11px] text-text-muted">
                Перетащите карточку на позицию поля или нажмите на слот.
              </p>
              {benchCards.length === 0 ? (
                <p className="mt-3 text-[11px] text-text-muted">
                  Нет свободных карточек — откройте пак.
                </p>
              ) : (
                <div className="mt-3 grid grid-cols-2 gap-2">
                  {benchCards.map((userCard) => (
                    <div
                      key={userCard.id}
                      draggable
                      onDragStart={(event) => {
                        event.dataTransfer.setData('text/plain', userCard.id);
                        event.dataTransfer.effectAllowed = 'move';
                        setDraggingCardId(userCard.id);
                      }}
                      onDragEnd={() => {
                        setDraggingCardId(null);
                        setDragOverSlot(null);
                      }}
                      className="cursor-grab active:cursor-grabbing"
                    >
                      <PlayerCard
                        card={userCard.card}
                        size="xs"
                        showStats={false}
                        interactive={false}
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {createModal}

      <Modal
        open={selectedSlot !== null}
        onClose={() => setSelectedSlot(null)}
        title={`Позиция ${selectedSlotData?.position ?? ''}`}
        description="Выберите карточку из коллекции или снимите игрока с позиции."
        size="lg"
        footer={
          selectedSlot &&
          squad?.players.some((player) => player.slot_id === selectedSlot) ? (
            <Button
              variant="danger"
              onClick={() =>
                slotMutation.mutate({ slotId: selectedSlot, userCardId: null })
              }
              loading={slotMutation.isPending}
              leftIcon={<Trash2 className="h-4 w-4" />}
            >
              Убрать игрока
            </Button>
          ) : null
        }
      >
        <div className="space-y-3">
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input
              placeholder="Поиск карточки..."
              value={playerSearch}
              leftIcon={<Search className="h-4 w-4" />}
              onChange={(event) => setPlayerSearch(event.target.value)}
            />
            <Button
              variant="secondary"
              onClick={() => setShowAllPositions((value) => !value)}
            >
              {showAllPositions ? 'Только подходящие' : 'Показать все'}
            </Button>
          </div>
          {compatibleCards.length === 0 ? (
            <EmptyState
              title="Нет подходящих карточек"
              description="Откройте пак или покажите все позиции."
              className="py-8"
            />
          ) : (
            <div className="grid max-h-[58vh] grid-cols-2 gap-2 overflow-y-auto pr-1 sm:grid-cols-3">
              {compatibleCards.slice(0, 30).map((userCard) => {
                const matches =
                  !selectedSlotData ||
                  userCard.card.position === selectedSlotData.position;
                return (
                  <PlayerCard
                    key={userCard.id}
                    card={userCard.card}
                    size="sm"
                    showStats={false}
                    badge={
                      matches ? (
                        <span className="rounded bg-accent-primary/20 px-1.5 py-0.5 text-[9px] font-bold text-accent-primary">
                          {userCard.card.position}
                        </span>
                      ) : (
                        <span className="rounded bg-black/20 px-1.5 py-0.5 text-[9px] text-white/50">
                          {userCard.card.position}
                        </span>
                      )
                    }
                    disabled={slotMutation.isPending}
                    onClick={() =>
                      selectedSlot &&
                      slotMutation.mutate({
                        slotId: selectedSlot,
                        userCardId: userCard.id,
                      })
                    }
                  />
                );
              })}
            </div>
          )}
        </div>
      </Modal>

      <ConfirmDialog
        open={deleteOpen}
        title="Удалить состав?"
        description={squad ? `Состав «${squad.name}» будет удалён.` : undefined}
        confirmLabel="Удалить"
        destructive
        loading={deleteMutation.isPending}
        onConfirm={() => deleteMutation.mutate()}
        onClose={() => setDeleteOpen(false)}
      />
    </div>
  );
}
