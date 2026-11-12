import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { DownloadCloud, Plus, Search, Trash2, UserRound } from 'lucide-react';
import { useEffect, useState } from 'react';

import { ImageUploadField } from '@/components/admin/ImageUploadField';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input, Select } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { Pagination } from '@/components/ui/Pagination';
import { Skeleton } from '@/components/ui/Skeleton';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { adminService, type AdminPlayer } from '@/services/adminService';
import { notify } from '@/stores/notificationStore';
import { errorMessage } from '@/utils/errors';

interface PlayerForm {
  full_name: string;
  short_name: string;
  first_name: string;
  last_name: string;
  alternative_names: string;
  nationality: string;
  birth_date: string;
  primary_position: string;
  secondary_positions: string;
  current_club: string;
  league: string;
  photo_url: string;
  photo_source: string;
  career_start_year: string;
  career_end_year: string;
  is_retired: boolean;
  popularity_level: string;
  achievements: string;
  quiz_enabled: boolean;
  is_active: boolean;
}

interface CareerForm {
  team_name: string;
  league: string;
  country: string;
  position: string;
  start_year: string;
  end_year: string;
}

const EMPTY_FORM: PlayerForm = {
  full_name: '',
  short_name: '',
  first_name: '',
  last_name: '',
  alternative_names: '',
  nationality: '',
  birth_date: '',
  primary_position: 'ST',
  secondary_positions: '',
  current_club: '',
  league: '',
  photo_url: '',
  photo_source: '',
  career_start_year: '',
  career_end_year: '',
  is_retired: false,
  popularity_level: '3',
  achievements: '',
  quiz_enabled: false,
  is_active: true,
};

const EMPTY_CAREER: CareerForm = {
  team_name: '',
  league: '',
  country: '',
  position: '',
  start_year: '',
  end_year: '',
};

function splitList(value: string): string[] {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

function yearOf(value: string | null): string {
  return value ? String(new Date(value).getUTCFullYear()) : '';
}

export default function AdminPlayersPage() {
  useDocumentTitle('Администрирование: футболисты');
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const debouncedSearch = useDebouncedValue(search, 350);
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<AdminPlayer | null>(null);
  const [form, setForm] = useState<PlayerForm>(EMPTY_FORM);
  const [career, setCareer] = useState<CareerForm[]>([]);
  const [careerLoaded, setCareerLoaded] = useState(false);
  const [provider, setProvider] = useState('api_football');
  const [importPages, setImportPages] = useState('1');
  const [importLeague, setImportLeague] = useState('');

  const importJobsQuery = useQuery({
    queryKey: ['admin', 'import', 'jobs'],
    queryFn: () => adminService.importJobs(1, 5),
    refetchInterval: 6000,
  });
  const importMutation = useMutation({
    mutationFn: () =>
      adminService.startPlayerImport(
        provider,
        Math.max(1, Number(importPages) || 1),
        importLeague.trim() || undefined,
      ),
    onSuccess: (data) => {
      notify.success(
        'Импорт запущен',
        `Задача ${data.job_id.slice(0, 8)} · провайдер ${data.provider}`,
      );
      queryClient.invalidateQueries({ queryKey: ['admin', 'import', 'jobs'] });
    },
    onError: (error) =>
      notify.error('Не удалось запустить импорт', errorMessage(error)),
  });

  const playersQuery = useQuery({
    queryKey: ['admin', 'players', page, debouncedSearch],
    queryFn: () => adminService.players(debouncedSearch, page, 20),
  });

  const careerQuery = useQuery({
    queryKey: ['admin', 'player-career', editing?.id],
    queryFn: () => adminService.playerCareer(editing?.id ?? ''),
    enabled: Boolean(editing),
  });

  useEffect(() => {
    if (!editing || !careerQuery.data) {
      return;
    }
    setCareer(
      careerQuery.data.map((entry) => ({
        team_name: entry.team_name,
        league: entry.league ?? '',
        country: entry.country ?? '',
        position: entry.position ?? '',
        start_year: yearOf(entry.start_date),
        end_year: yearOf(entry.end_date),
      })),
    );
    setCareerLoaded(true);
  }, [careerQuery.data, editing]);

  const saveMutation = useMutation({
    mutationFn: () => {
      const body: Record<string, unknown> = {
        full_name: form.full_name.trim(),
        short_name: form.short_name.trim(),
        first_name: form.first_name.trim() || null,
        last_name: form.last_name.trim() || null,
        alternative_names: splitList(form.alternative_names),
        nationality: form.nationality.trim(),
        birth_date: form.birth_date || null,
        primary_position: form.primary_position.trim().toUpperCase(),
        secondary_positions: splitList(form.secondary_positions).map((value) =>
          value.toUpperCase(),
        ),
        current_club: form.current_club.trim(),
        league: form.league.trim(),
        photo_url: form.photo_url.trim() || null,
        photo_source: form.photo_source.trim() || null,
        career_start_year: form.career_start_year
          ? Number(form.career_start_year)
          : null,
        career_end_year: form.career_end_year
          ? Number(form.career_end_year)
          : null,
        is_retired: form.is_retired,
        popularity_level: Number(form.popularity_level) || 3,
        achievements: splitList(form.achievements),
        quiz_enabled: form.quiz_enabled,
        is_active: form.is_active,
      };
      const careerEntries = career
        .filter((entry) => entry.team_name.trim().length > 0)
        .map((entry) => ({
          team_name: entry.team_name.trim(),
          team_type: 'club',
          league: entry.league.trim() || null,
          country: entry.country.trim() || null,
          position: entry.position.trim().toUpperCase() || null,
          start_year: entry.start_year ? Number(entry.start_year) : null,
          end_year: entry.end_year ? Number(entry.end_year) : null,
          is_active: true,
        }));
      if (!editing || careerLoaded) {
        body.career_entries = careerEntries;
      }
      return editing
        ? adminService.updatePlayer(editing.id, body)
        : adminService.createPlayer(body);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'players'] });
      queryClient.invalidateQueries({ queryKey: ['admin', 'player-career'] });
      notify.success(editing ? 'Футболист обновлён' : 'Футболист создан');
      setOpen(false);
      setEditing(null);
      setCareerLoaded(false);
    },
    onError: (error) => notify.error('Не удалось сохранить футболиста', errorMessage(error)),
  });

  const openCreate = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setCareer([]);
    setCareerLoaded(true);
    setOpen(true);
  };

  const openEdit = (player: AdminPlayer) => {
    setEditing(player);
    setCareer([]);
    setCareerLoaded(false);
    setForm({
      full_name: player.full_name,
      short_name: player.short_name,
      first_name: player.first_name ?? '',
      last_name: player.last_name ?? '',
      alternative_names: (player.alternative_names ?? []).join(', '),
      nationality: player.nationality,
      birth_date: player.birth_date ?? '',
      primary_position: player.primary_position,
      secondary_positions: player.secondary_positions.join(', '),
      current_club: player.current_club,
      league: player.league,
      photo_url: player.photo_url ?? '',
      photo_source: player.photo_source ?? '',
      career_start_year: player.career_start_year
        ? String(player.career_start_year)
        : '',
      career_end_year: player.career_end_year
        ? String(player.career_end_year)
        : '',
      is_retired: Boolean(player.is_retired),
      popularity_level: String(player.popularity_level ?? 3),
      achievements: (player.achievements ?? []).join(', '),
      quiz_enabled: Boolean(player.quiz_enabled),
      is_active: player.is_active,
    });
    setOpen(true);
  };

  const updateCareer = (index: number, patch: Partial<CareerForm>) => {
    setCareer((current) =>
      current.map((entry, entryIndex) =>
        entryIndex === index ? { ...entry, ...patch } : entry,
      ),
    );
  };

  const valid =
    form.full_name.trim().length > 0 &&
    form.short_name.trim().length > 0 &&
    form.nationality.trim().length > 0 &&
    form.primary_position.trim().length > 0 &&
    form.current_club.trim().length > 0 &&
    form.league.trim().length > 0 &&
    (!form.quiz_enabled ||
      career.some((entry) => entry.team_name.trim().length > 0));

  const players = playersQuery.data?.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Administration"
        title="Футболисты"
        subtitle="База реальных футболистов и карьерных этапов для квизов."
        actions={
          <Button onClick={openCreate} leftIcon={<Plus className="h-4 w-4" />}>
            Добавить
          </Button>
        }
      />

      <section className="premium-panel rounded-2xl p-4">
        <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
          <div className="min-w-0">
            <p className="flex items-center gap-2 text-sm font-bold text-text-primary">
              <DownloadCloud className="h-4 w-4 text-accent-primary" />
              Импорт футболистов
            </p>
            <p className="mt-1 max-w-xl text-xs text-text-secondary">
              Загрузка из API-Football, Sportmonks или TheSportsDB выполняется
              в фоне. Ключи хранятся только на backend и не передаются в браузер.
            </p>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <div className="w-full sm:w-48">
              <Select
                aria-label="Провайдер"
                options={[
                  { value: 'api_football', label: 'API-Football' },
                  { value: 'sportmonks', label: 'Sportmonks' },
                  { value: 'thesportsdb', label: 'TheSportsDB' },
                ]}
                value={provider}
                onChange={(event) => setProvider(event.target.value)}
              />
            </div>
            <div className="w-24">
              <Input
                aria-label="Страниц"
                type="number"
                min={1}
                max={100}
                value={importPages}
                onChange={(event) => setImportPages(event.target.value)}
              />
            </div>
            <div className="w-40">
              <Input
                aria-label="ID лиги"
                placeholder="ID лиги (опц.)"
                value={importLeague}
                onChange={(event) => setImportLeague(event.target.value)}
              />
            </div>
            <Button
              leftIcon={<DownloadCloud className="h-4 w-4" />}
              loading={importMutation.isPending}
              onClick={() => importMutation.mutate()}
            >
              Запустить
            </Button>
          </div>
        </div>

        {(importJobsQuery.data?.data.length ?? 0) > 0 && (
          <div className="mt-4 space-y-1.5 border-t border-border pt-3">
            {importJobsQuery.data?.data.map((job) => (
              <div
                key={job.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2 text-xs"
              >
                <span className="flex items-center gap-2">
                  <Badge
                    variant={
                      job.status === 'COMPLETED'
                        ? 'success'
                        : job.status === 'FAILED'
                          ? 'danger'
                          : 'info'
                    }
                  >
                    {job.status}
                  </Badge>
                  <span className="text-text-primary">{job.provider}</span>
                  <span className="text-text-muted">
                    {job.records_processed} обработано · {job.records_created}{' '}
                    создано · {job.records_updated} обновлено
                  </span>
                </span>
                {job.error_log && (
                  <span className="max-w-md truncate text-red">
                    {job.error_log}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="flex flex-col gap-3 rounded-2xl border border-border bg-bg-card p-4 sm:flex-row sm:items-center">
        <Input
          placeholder="Поиск по имени..."
          value={search}
          leftIcon={<Search className="h-4 w-4" />}
          onChange={(event) => {
            setSearch(event.target.value);
            setPage(1);
          }}
        />
        <Badge variant="info">{playersQuery.data?.meta?.total ?? 0} записей</Badge>
      </div>

      {playersQuery.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 8 }).map((_, index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : playersQuery.isError ? (
        <ErrorState error={playersQuery.error} onRetry={() => playersQuery.refetch()} />
      ) : (
        <div className="space-y-1.5">
          {players.map((player) => (
            <div
              key={player.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-bg-card px-4 py-3"
            >
              <div className="flex min-w-0 items-center gap-3">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-bg-hover text-text-secondary">
                  <UserRound className="h-4 w-4" />
                </span>
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-text-primary">
                    {player.full_name}
                  </p>
                  <p className="truncate text-[11px] text-text-muted">
                    {player.primary_position} · {player.current_club} · {player.league}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="info">{player.nationality}</Badge>
                {player.is_retired && <Badge variant="default">retired</Badge>}
                {player.quiz_enabled && <Badge variant="success">quiz</Badge>}
                <Badge variant={player.is_active ? 'success' : 'default'}>
                  {player.is_active ? 'active' : 'archived'}
                </Badge>
                <Button size="sm" variant="secondary" onClick={() => openEdit(player)}>
                  Изменить
                </Button>
              </div>
            </div>
          ))}
          {players.length === 0 && (
            <div className="rounded-xl border border-border bg-bg-card px-4 py-10 text-center text-sm text-text-secondary">
              Футболисты не найдены
            </div>
          )}
        </div>
      )}

      <Pagination meta={playersQuery.data?.meta} onPageChange={setPage} />

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title={editing ? 'Изменить футболиста' : 'Новый футболист'}
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)}>
              Отмена
            </Button>
            <Button
              onClick={() => saveMutation.mutate()}
              loading={saveMutation.isPending}
              disabled={!valid}
            >
              Сохранить
            </Button>
          </>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Полное имя"
            value={form.full_name}
            onChange={(event) => setForm({ ...form, full_name: event.target.value })}
          />
          <Input
            label="Короткое имя"
            value={form.short_name}
            onChange={(event) => setForm({ ...form, short_name: event.target.value })}
          />
          <Input
            label="Имя"
            value={form.first_name}
            onChange={(event) => setForm({ ...form, first_name: event.target.value })}
          />
          <Input
            label="Фамилия"
            value={form.last_name}
            onChange={(event) => setForm({ ...form, last_name: event.target.value })}
          />
          <Input
            label="Альтернативные имена (через запятую)"
            value={form.alternative_names}
            onChange={(event) =>
              setForm({ ...form, alternative_names: event.target.value })
            }
          />
          <Input
            label="Национальность"
            value={form.nationality}
            onChange={(event) => setForm({ ...form, nationality: event.target.value })}
          />
          <Input
            label="Дата рождения"
            type="date"
            value={form.birth_date}
            onChange={(event) => setForm({ ...form, birth_date: event.target.value })}
          />
          <Input
            label="Основная позиция"
            value={form.primary_position}
            onChange={(event) =>
              setForm({ ...form, primary_position: event.target.value.toUpperCase() })
            }
          />
          <Input
            label="Доп. позиции (через запятую)"
            value={form.secondary_positions}
            onChange={(event) =>
              setForm({ ...form, secondary_positions: event.target.value })
            }
          />
          <Input
            label="Клуб"
            value={form.current_club}
            onChange={(event) => setForm({ ...form, current_club: event.target.value })}
          />
          <Input
            label="Лига"
            value={form.league}
            onChange={(event) => setForm({ ...form, league: event.target.value })}
          />
          <Input
            label="Год начала карьеры"
            type="number"
            value={form.career_start_year}
            onChange={(event) =>
              setForm({ ...form, career_start_year: event.target.value })
            }
          />
          <Input
            label="Год завершения карьеры"
            type="number"
            value={form.career_end_year}
            onChange={(event) =>
              setForm({ ...form, career_end_year: event.target.value })
            }
          />
          <Select
            label="Узнаваемость"
            options={[
              { value: '5', label: '5 — суперзвезда' },
              { value: '4', label: '4 — топ-игрок' },
              { value: '3', label: '3 — известный' },
              { value: '2', label: '2 — нишевый' },
              { value: '1', label: '1 — редкий' },
            ]}
            value={form.popularity_level}
            onChange={(event) =>
              setForm({ ...form, popularity_level: event.target.value })
            }
          />
          <Input
            label="Достижения (через запятую)"
            value={form.achievements}
            onChange={(event) => setForm({ ...form, achievements: event.target.value })}
          />
          <div className="sm:col-span-2">
            <ImageUploadField
              label="Фото"
              value={form.photo_url}
              onChange={(value) =>
                setForm({ ...form, photo_url: value })
              }
            />
          </div>
          <Input
            label="Источник фото / лицензия"
            value={form.photo_source}
            onChange={(event) => setForm({ ...form, photo_source: event.target.value })}
          />
          <label className="flex items-center justify-between gap-3 rounded-xl border border-border bg-bg-secondary px-3 py-2.5 text-sm text-text-primary">
            Завершил карьеру
            <input
              type="checkbox"
              checked={form.is_retired}
              onChange={(event) => setForm({ ...form, is_retired: event.target.checked })}
              className="h-4 w-4 accent-accent-primary"
            />
          </label>
          <label className="flex items-center justify-between gap-3 rounded-xl border border-border bg-bg-secondary px-3 py-2.5 text-sm text-text-primary">
            Доступен в квизах
            <input
              type="checkbox"
              checked={form.quiz_enabled}
              onChange={(event) => setForm({ ...form, quiz_enabled: event.target.checked })}
              className="h-4 w-4 accent-accent-primary"
            />
          </label>
          <label className="flex items-center justify-between gap-3 rounded-xl border border-border bg-bg-secondary px-3 py-2.5 text-sm text-text-primary sm:col-span-2">
            Активен
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(event) => setForm({ ...form, is_active: event.target.checked })}
              className="h-4 w-4 accent-accent-primary"
            />
          </label>

          <div className="sm:col-span-2">
            <div className="flex items-center justify-between gap-2 border-t border-border pt-3">
              <div>
                <p className="text-sm font-bold text-text-primary">Карьерные этапы</p>
                <p className="text-[11px] text-text-muted">
                  Клуб, лига, страна и годы. Нужны для режимов угадывания.
                </p>
              </div>
              <Button
                size="sm"
                variant="secondary"
                leftIcon={<Plus className="h-3.5 w-3.5" />}
                onClick={() => setCareer((current) => [...current, EMPTY_CAREER])}
              >
                Добавить этап
              </Button>
            </div>
            {careerQuery.isLoading && editing ? (
              <Skeleton className="mt-3 h-24" />
            ) : (
              <div className="mt-3 space-y-2">
                {career.map((entry, index) => (
                  <div
                    key={index}
                    className="grid gap-2 rounded-xl border border-border bg-bg-secondary/50 p-3 sm:grid-cols-2"
                  >
                    <Input
                      placeholder="Клуб"
                      value={entry.team_name}
                      onChange={(event) =>
                        updateCareer(index, { team_name: event.target.value })
                      }
                    />
                    <Input
                      placeholder="Лига"
                      value={entry.league}
                      onChange={(event) =>
                        updateCareer(index, { league: event.target.value })
                      }
                    />
                    <Input
                      placeholder="Страна"
                      value={entry.country}
                      onChange={(event) =>
                        updateCareer(index, { country: event.target.value })
                      }
                    />
                    <Input
                      placeholder="Позиция"
                      value={entry.position}
                      onChange={(event) =>
                        updateCareer(index, { position: event.target.value })
                      }
                    />
                    <Input
                      placeholder="С года"
                      type="number"
                      value={entry.start_year}
                      onChange={(event) =>
                        updateCareer(index, { start_year: event.target.value })
                      }
                    />
                    <div className="flex gap-2">
                      <Input
                        placeholder="По год"
                        type="number"
                        value={entry.end_year}
                        onChange={(event) =>
                          updateCareer(index, { end_year: event.target.value })
                        }
                      />
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() =>
                          setCareer((current) =>
                            current.filter((_, entryIndex) => entryIndex !== index),
                          )
                        }
                        aria-label="Удалить этап"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}
                {career.length === 0 && (
                  <p className="rounded-xl border border-dashed border-border px-3 py-4 text-center text-xs text-text-muted">
                    Карьерные этапы не добавлены.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      </Modal>
    </div>
  );
}
