import { buildQuery, getData, getEnvelope, postData } from '@/services/api';
import type {
  GameActionResponse,
  GameResult,
  GameSession,
  GameType,
  MatchHistoryItem,
} from '@/types/api';

export interface MatchHistoryFilters {
  game_code?: string;
  source?: 'solo' | 'pvp';
  page?: number;
  limit?: number;
}

export const gameService = {
  list() {
    return getData<GameType[]>('/games');
  },
  start(gameCode: string, mode?: string, formation?: string) {
    return postData<GameSession>(`/games/${gameCode}/start`, {
      mode: mode ?? null,
      formation: formation ?? null,
    });
  },
  history(filters: MatchHistoryFilters = {}) {
    return getEnvelope<MatchHistoryItem[]>(
      `/games/history${buildQuery(filters)}`,
    );
  },
  action(
    sessionId: string,
    action: string,
    payload: Record<string, unknown> = {},
  ) {
    return postData<GameActionResponse>(
      `/games/sessions/${sessionId}/action`,
      { action, payload },
    );
  },
  complete(sessionId: string, score: number, resultData?: Record<string, unknown>) {
    return postData<GameResult>(`/games/sessions/${sessionId}/complete`, {
      score,
      result_data: resultData ?? null,
    });
  },
};
