import {
  buildQuery,
  getData,
  getEnvelope,
  patchData,
  postData,
  putData,
} from '@/services/api';
import type {
  AdminMatch,
  AdminQuestion,
  AdminTransaction,
  AdminUser,
  AnalyticsOverview,
  AntiCheatEvent,
  AppSetting,
  AuditLog,
  Card,
  GamePopularity,
  Pack,
  Player,
  UploadResult,
} from '@/types/api';

export interface AdminPlayer extends Player {
  external_id: string | null;
  created_at: string;
}

export interface AdminCareerEntry {
  id: string;
  player_id: string;
  team_name: string;
  team_type: 'club' | 'national';
  league: string | null;
  country: string | null;
  position: string | null;
  start_date: string | null;
  end_date: string | null;
  source: string;
  is_active: boolean;
}

export interface AdminCard extends Omit<Card, 'player_full_name' | 'nationality' | 'position' | 'club' | 'league' | 'season'> {
  position: string | null;
  season: string | null;
}

export interface ImportJob {
  id: string;
  provider: string;
  import_type: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | string;
  started_at: string | null;
  finished_at: string | null;
  records_processed: number;
  records_created: number;
  records_updated: number;
  records_failed: number;
  error_log: string | null;
  created_at: string | null;
}

export interface AdminUserFilters {
  search?: string;
  role?: string;
  status?: string;
  page?: number;
  limit?: number;
}

export interface AdminMatchFilters {
  source?: string;
  game_code?: string;
  status?: string;
  user_id?: string;
  page?: number;
  limit?: number;
}

export const adminService = {
  users(filters: AdminUserFilters | string = '', page = 1, limit = 20) {
    const params =
      typeof filters === 'string'
        ? { search: filters, page, limit }
        : { page, limit, ...filters };
    return getEnvelope<AdminUser[]>(
      `/admin/users${buildQuery(params)}`,
    );
  },
  matches(filters: AdminMatchFilters = {}) {
    return getEnvelope<AdminMatch[]>(
      `/admin/matches${buildQuery(filters)}`,
    );
  },
  gamePopularity() {
    return getData<GamePopularity[]>('/admin/analytics/games');
  },
  uploadImage(file: File) {
    const body = new FormData();
    body.append('file', file);
    return postData<UploadResult>('/admin/uploads', body);
  },
  updateUser(
    userId: string,
    body: { role?: string; status?: string; email_verified?: boolean },
  ) {
    return patchData<AdminUser>(`/admin/users/${userId}`, body);
  },
  adjustBalance(body: {
    user_id: string;
    amount: number;
    reason: string;
    idempotency_key?: string;
  }) {
    return postData<AdminTransaction>('/admin/economy/adjust', body);
  },
  transactions(
    page = 1,
    limit = 20,
    userId?: string,
    type?: string,
  ) {
    return getEnvelope<AdminTransaction[]>(
      `/admin/economy/transactions${buildQuery({
        page,
        limit,
        user_id: userId,
        type,
      })}`,
    );
  },
  auditLogs(page = 1, limit = 20) {
    return getEnvelope<AuditLog[]>(
      `/admin/audit-logs${buildQuery({ page, limit })}`,
    );
  },
  antiCheatEvents(page = 1, limit = 20) {
    return getEnvelope<AntiCheatEvent[]>(
      `/admin/anti-cheat/events${buildQuery({ page, limit })}`,
    );
  },
  analytics() {
    return getData<AnalyticsOverview>('/admin/analytics/overview');
  },
  settings() {
    return getData<AppSetting[]>('/admin/settings');
  },
  updateSetting(key: string, value: unknown, description?: string) {
    return putData<AppSetting>(
      `/admin/settings/${encodeURIComponent(key)}`,
      { value, description: description ?? null },
    );
  },
  players(search = '', page = 1, limit = 20) {
    return getEnvelope<AdminPlayer[]>(
      `/admin/players${buildQuery({ search, page, limit })}`,
    );
  },
  createPlayer(body: Record<string, unknown>) {
    return postData<AdminPlayer>('/admin/players', body);
  },
  updatePlayer(playerId: string, body: Record<string, unknown>) {
    return patchData<AdminPlayer>(`/admin/players/${playerId}`, body);
  },
  playerCareer(playerId: string) {
    return getData<AdminCareerEntry[]>(`/admin/players/${playerId}/career`);
  },
  cards(search = '', page = 1, limit = 20) {
    return getEnvelope<AdminCard[]>(
      `/admin/cards${buildQuery({ search, page, limit })}`,
    );
  },
  createCard(body: Record<string, unknown>) {
    return postData<AdminCard>('/admin/cards', body);
  },
  updateCard(cardId: string, body: Record<string, unknown>) {
    return patchData<AdminCard>(`/admin/cards/${cardId}`, body);
  },
  packs(page = 1, limit = 20) {
    return getEnvelope<Pack[]>(`/admin/packs${buildQuery({ page, limit })}`);
  },
  createPack(body: Record<string, unknown>) {
    return postData<Pack>('/admin/packs', body);
  },
  updatePack(packId: string, body: Record<string, unknown>) {
    return patchData<Pack>(`/admin/packs/${packId}`, body);
  },
  replacePackProbabilities(packId: string, body: unknown[]) {
    return putData<Pack>(`/admin/packs/${packId}/probabilities`, body);
  },
  importJobs(page = 1, limit = 5) {
    return getEnvelope<ImportJob[]>(
      `/admin/import/jobs${buildQuery({ page, limit })}`,
    );
  },
  startPlayerImport(provider: string, pages = 1, league?: string) {
    return postData<{ job_id: string; provider: string; status: string }>(
      `/admin/import/players${buildQuery({ provider, pages, league })}`,
      {},
    );
  },
  questions(gameCode?: string, page = 1, limit = 20) {
    return getEnvelope<AdminQuestion[]>(
      `/admin/questions${buildQuery({ game_code: gameCode, page, limit })}`,
    );
  },
  createQuestion(body: Record<string, unknown>) {
    return postData<AdminQuestion>('/admin/questions', body);
  },
  updateQuestion(questionId: string, body: Record<string, unknown>) {
    return patchData<AdminQuestion>(
      `/admin/questions/${questionId}`,
      body,
    );
  },
};
