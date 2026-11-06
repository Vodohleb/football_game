import { getData } from '@/services/api';
import type {
  Achievement,
  AchievementProgress,
  UserAchievement,
} from '@/types/api';

export const achievementService = {
  list() {
    return getData<Achievement[]>('/achievements');
  },
  mine() {
    return getData<UserAchievement[]>('/users/me/achievements');
  },
  progress() {
    return getData<AchievementProgress[]>(
      '/users/me/achievements/progress',
    );
  },
  forUser(userId: string) {
    return getData<UserAchievement[]>(`/users/${userId}/achievements`);
  },
};
