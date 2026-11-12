import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { gameService } from '@/services/gameService';
import { useAuthStore } from '@/stores/authStore';
import { useGameStore } from '@/stores/gameStore';
import { notify } from '@/stores/notificationStore';
import { useUserStore, bestScoreKey } from '@/stores/userStore';
import type { GameActionResponse } from '@/types/api';
import { errorMessage, normalizeError } from '@/utils/errors';

const INVALIDATE_KEYS = [
  ['users', 'me'],
  ['leaderboard', 'me'],
  ['leaderboard', 'daily'],
  ['quests'],
  ['achievements'],
  ['economy'],
  ['games', 'history'],
  ['games', 'draft', 'history'],
];

export function useMiniGame(gameCode: string) {
  const queryClient = useQueryClient();
  const session = useGameStore((state) => state.sessions[gameCode]);
  const setSession = useGameStore((state) => state.setSession);
  const updateState = useGameStore((state) => state.updateSessionState);
  const setResult = useGameStore((state) => state.setResult);
  const clearSession = useGameStore((state) => state.clearSession);
  const [acting, setActing] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);

  const invalidate = () => {
    INVALIDATE_KEYS.forEach((key) => {
      queryClient.invalidateQueries({ queryKey: key });
    });
  };

  const startMutation = useMutation({
    mutationFn: ({
      mode,
      formation,
      difficulty,
      challenge,
    }: {
      mode?: string;
      formation?: string;
      difficulty?: string;
      challenge?: string;
    }) => gameService.start(gameCode, mode, formation, difficulty, challenge),
    onMutate: () => {
      setStartError(null);
    },
    onSuccess: (data) => {
      setStartError(null);
      useUserStore.getState().markGamePlayed(gameCode);
      setSession(gameCode, {
        sessionId: data.session_id,
        gameCode,
        mode: data.mode,
        state: data.state,
        startedAt: data.started_at,
        expiresAt: data.expires_at,
        timeLimitSeconds: data.time_limit_seconds,
        result: null,
      });
    },
    onError: (error) => {
      const message = errorMessage(error);
      setStartError(message);
      notify.error('Не удалось начать игру', message);
    },
  });

  const start = (
    mode?: string,
    formation?: string,
    difficulty?: string,
    challenge?: string,
  ) => startMutation.mutate({ mode, formation, difficulty, challenge });

  const act = async (
    action: string,
    payload: Record<string, unknown> = {},
  ): Promise<GameActionResponse | null> => {
    if (!session || acting) {
      return null;
    }
    setActing(true);
    try {
      const response = await gameService.action(
        session.sessionId,
        action,
        payload,
      );
      updateState(gameCode, response.state);
      if (response.finished && response.result) {
        const userId = useAuthStore.getState().user?.id;
        let newRecord = false;
        if (userId) {
          const previousBest =
            useUserStore.getState().bestScores[
              bestScoreKey(userId, gameCode)
            ] ?? 0;
          newRecord = response.result.score > previousBest;
          useUserStore
            .getState()
            .recordScore(userId, gameCode, response.result.score);
          useUserStore.getState().recordHistory(userId, {
            gameCode,
            gameName: response.result.game_name,
            score: response.result.score,
            coins: response.result.coins_earned,
            xp: response.result.xp_earned,
            finishedAt: response.result.completed_at,
            mode: 'solo',
          });
        }
        setResult(gameCode, response.result, newRecord);
        invalidate();
      }
      return response;
    } catch (error) {
      const normalized = normalizeError(error);
      if (
        normalized.code === 'SESSION_EXPIRED' ||
        normalized.code === 'SESSION_NOT_ACTIVE'
      ) {
        clearSession(gameCode);
        notify.warning('Сессия завершена', 'Начните игру заново.');
      } else {
        notify.error('Ошибка игрового действия', normalized.message);
      }
      return null;
    } finally {
      setActing(false);
    }
  };

  const reset = () => clearSession(gameCode);

  const clearStartError = () => setStartError(null);
  const replay = (
    mode?: string,
    formation?: string,
    difficulty?: string,
    challenge?: string,
  ) => {
    reset();
    start(
      mode ?? session?.mode ?? undefined,
      formation,
      difficulty,
      challenge,
    );
  };

  return {
    session,
    state: session?.state ?? null,
    result: session?.result ?? null,
    starting: startMutation.isPending,
    startError,
    clearStartError,
    acting,
    start,
    act,
    reset,
    replay,
    invalidate,
  };
}
