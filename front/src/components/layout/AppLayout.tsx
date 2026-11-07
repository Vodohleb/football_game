import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { useQuery } from '@tanstack/react-query';
import { Trophy } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useLocation, useOutlet } from 'react-router-dom';

import { Header } from '@/components/layout/Header';
import { MobileDrawer } from '@/components/layout/MobileDrawer';
import { MobileNav } from '@/components/layout/MobileNav';
import { AchievementWatcher } from '@/components/feedback/AchievementWatcher';
import { LoadingScreen } from '@/components/feedback/LoadingScreen';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { useMe } from '@/hooks/useMe';
import { economyService } from '@/services/economyService';
import { playSfx } from '@/services/soundService';
import { useAuthStore } from '@/stores/authStore';
import { normalizeError } from '@/utils/errors';

export function AppLayout() {
  const { data: me, error, isLoading } = useMe();
  const { data: xpProgress } = useQuery({
    queryKey: ['economy', 'progress'],
    queryFn: economyService.progress,
    staleTime: 30_000,
  });
  const clear = useAuthStore((state) => state.clear);
  const location = useLocation();
  const outlet = useOutlet();
  const reduceMotion = useReducedMotion();
  const [levelUp, setLevelUp] = useState<number | null>(null);
  const level = me?.profile?.level;
  const userId = me?.user.id;

  useEffect(() => {
    if (error && normalizeError(error).status === 401) {
      clear();
    }
  }, [error, clear]);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [location.pathname]);

  useEffect(() => {
    if (!level || !userId) {
      return;
    }
    const key = `football-arena-level-${userId}`;
    const previousRaw = localStorage.getItem(key);
    if (previousRaw !== null && level > Number(previousRaw)) {
      setLevelUp(level);
    }
    localStorage.setItem(key, String(level));
  }, [level, userId]);

  useEffect(() => {
    if (levelUp !== null) {
      playSfx('levelUp');
    }
  }, [levelUp]);

  if (isLoading) {
    return <LoadingScreen label="Загружаем профиль..." fullscreen />;
  }

  return (
    <div className="app-ambient relative min-h-screen">
      <div className="pointer-events-none fixed inset-0 -z-10 grid-pattern opacity-20" />
      <div className="pointer-events-none fixed inset-x-0 top-0 -z-10 h-[420px] stadium-lights opacity-40" />
      <Header />
      <main className="mx-auto w-full max-w-[1560px] px-3 pb-24 pt-5 sm:px-5 lg:px-8 lg:pb-10">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={location.pathname}
            initial={
              reduceMotion
                ? false
                : { opacity: 0, y: 12, filter: 'blur(5px)' }
            }
            animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
            exit={
              reduceMotion
                ? { opacity: 0 }
                : { opacity: 0, y: -6, filter: 'blur(3px)' }
            }
            transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
          >
            {outlet}
          </motion.div>
        </AnimatePresence>
      </main>
      <MobileNav />
      <MobileDrawer />
      <AchievementWatcher />

      <Modal
        open={levelUp !== null}
        onClose={() => setLevelUp(null)}
        title="Новый уровень!"
        size="sm"
        footer={
          <Button fullWidth onClick={() => setLevelUp(null)}>
            Продолжить
          </Button>
        }
      >
        <div className="text-center">
          <motion.div
            initial={reduceMotion ? false : { scale: 0.5, rotate: -12 }}
            animate={{ scale: 1, rotate: 0 }}
            transition={{ type: 'spring', damping: 12 }}
            className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl border border-gold/30 bg-gold/10 text-gold"
          >
            <Trophy className="h-10 w-10" />
          </motion.div>
          <p className="mt-4 font-display text-5xl font-extrabold text-text-primary">
            {levelUp}
          </p>
          <p className="mt-1 text-sm text-text-secondary">
            Открыт новый уровень профиля. Продолжайте играть, чтобы получать
            ещё больше наград.
          </p>
          <div className="mt-5">
            <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wide text-text-muted">
              <span>Прогресс уровня</span>
              <span className="text-accent-primary">
                {xpProgress?.xp ?? me?.profile?.xp ?? 0} XP
              </span>
            </div>
            <div className="mt-2 h-2 overflow-hidden rounded-full bg-bg-hover">
              <motion.div
                initial={{ width: '0%' }}
                animate={{
                  width: `${Math.min(100, xpProgress?.progress_percent ?? 0)}%`,
                }}
                transition={{ duration: 1.1, ease: [0.16, 1, 0.3, 1], delay: 0.15 }}
                className="h-full rounded-full bg-gradient-to-r from-accent-secondary via-accent-primary to-gold shadow-[0_0_18px_rgba(72,213,151,0.5)]"
              />
            </div>
            <p className="mt-2 text-[11px] text-text-muted">
              Прогресс нового уровня
              {xpProgress?.xp_to_next_level
                ? ` · ещё ${xpProgress.xp_to_next_level} XP до следующего`
                : ''}
            </p>
          </div>
        </div>
      </Modal>
    </div>
  );
}
