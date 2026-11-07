import { motion } from 'framer-motion';
import {
  Clock,
  Coins,
  Home,
  RotateCcw,
  ShieldX,
  Sparkles,
  Star,
  Trophy,
  Zap,
} from 'lucide-react';
import { useEffect, type CSSProperties, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';

import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Button } from '@/components/ui/Button';
import { PALETTE } from '@/constants/palette';
import { playSfx } from '@/services/soundService';
import { useAuthStore } from '@/stores/authStore';
import { useGameStore } from '@/stores/gameStore';
import { notify } from '@/stores/notificationStore';
import { bestScoreKey, useUserStore } from '@/stores/userStore';
import type { GameResult } from '@/types/api';

export type GameOutcome = 'win' | 'lose' | 'neutral';

interface GameResultPanelProps {
  result: GameResult;
  onReplay?: () => void;
  replayLoading?: boolean;
  title?: string;
  outcome?: GameOutcome;
  outcomeLabel?: string;
  children?: ReactNode;
  /** Replaces the default replay/catalogue row with mode-specific actions. */
  actions?: ReactNode;
}

const CONFETTI_COLORS = [
  PALETTE.emerald,
  PALETTE.gold,
  PALETTE.blue,
  PALETTE.purple,
  PALETTE.cyan,
];

const CONFETTI = Array.from({ length: 18 }, (_, index) => ({
  left: `${4 + ((index * 37) % 92)}%`,
  delay: `${(index % 9) * 0.08}s`,
  duration: `${1.5 + (index % 5) * 0.22}s`,
  drift: `${((index % 2 === 0 ? 1 : -1) * (10 + (index % 4) * 8))}px`,
  rotate: `${(index * 47) % 360}deg`,
  color: CONFETTI_COLORS[index % CONFETTI_COLORS.length],
  size: index % 3 === 0 ? 7 : 4,
}));

export function GameResultPanel({
  result,
  onReplay,
  replayLoading,
  title = 'Игра завершена',
  outcome,
  outcomeLabel,
  children,
  actions,
}: GameResultPanelProps) {
  const navigate = useNavigate();
  const userId = useAuthStore((state) => state.user?.id);
  const bestScore = useUserStore((state) =>
    userId
      ? state.bestScores[bestScoreKey(userId, result.game_code)]
      : undefined,
  );
  const newRecord = useGameStore(
    (state) => Boolean(state.sessions[result.game_code]?.newRecord),
  );

  const resolvedOutcome: GameOutcome =
    outcome ?? (result.score > 0 ? 'win' : 'neutral');
  const isWin = resolvedOutcome === 'win';
  const isLose = resolvedOutcome === 'lose';
  const hasRewards = result.coins_earned > 0 || result.xp_earned > 0;

  useEffect(() => {
    playSfx(isLose ? 'lose' : isWin ? 'win' : 'cardReveal');
    const timer = window.setTimeout(() => {
      if (newRecord) {
        notify.record('Новый рекорд!', `${result.score} очков`);
      } else if (hasRewards) {
        playSfx('reward');
      }
    }, 520);
    return () => window.clearTimeout(timer);
  }, [result.session_id, isLose, isWin, newRecord, hasRewards]);

  const outcomeStyles = isLose
    ? {
        panel: 'border-red/20 bg-gradient-to-b from-[#1a1114] to-bg-secondary',
        icon: 'border-red/25 bg-red/10 text-red',
        glow: 'bg-red/10',
        ring: 'bg-red/10',
        label: 'text-red',
        badge: 'border-red/30 bg-red/10 text-red',
      }
    : isWin
      ? {
          panel:
            'border-accent-primary/20 bg-gradient-to-b from-[#0c1e17] to-bg-secondary',
          icon: 'border-accent-primary/35 bg-accent-primary/10 text-accent-primary',
          glow: 'bg-accent-primary/10',
          ring: 'bg-accent-primary/10',
          label: 'text-accent-primary',
          badge:
            'border-accent-primary/35 bg-accent-primary/10 text-accent-primary',
        }
      : {
          panel: 'border-gold/20 bg-gradient-to-b from-[#1b1710] to-bg-secondary',
          icon: 'border-gold/30 bg-gold/10 text-gold',
          glow: 'bg-gold/10',
          ring: 'bg-gold/10',
          label: 'text-gold',
          badge: 'border-gold/30 bg-gold/10 text-gold',
        };

  const outcomeText = outcomeLabel ?? (isLose ? 'Поражение' : isWin ? 'Победа' : 'Завершено');

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
      className={`relative overflow-hidden rounded-3xl border ${outcomeStyles.panel}`}
    >
      {!isLose && (isWin || newRecord) && (
        <div className="pointer-events-none absolute inset-x-0 top-0 z-20 h-56 overflow-hidden">
          {CONFETTI.map((piece, index) => (
            <span
              key={index}
              className="result-confetti absolute top-0 block rounded-[2px]"
              style={
                {
                  left: piece.left,
                  width: piece.size,
                  height: piece.size * 1.8,
                  background: piece.color,
                  '--confetti-delay': piece.delay,
                  '--confetti-duration': piece.duration,
                  '--confetti-drift': piece.drift,
                  '--confetti-rotate': piece.rotate,
                } as CSSProperties
              }
            />
          ))}
        </div>
      )}

      <div className="relative border-b border-border px-5 py-8 text-center sm:px-8">
        <div className="pointer-events-none absolute inset-0 grid-pattern opacity-40" />
        <div
          className={`pointer-events-none absolute left-1/2 top-6 h-36 w-36 -translate-x-1/2 rounded-full blur-3xl ${outcomeStyles.glow}`}
        />
        <motion.div
          initial={{ scale: 0.4, rotate: -10 }}
          animate={{ scale: 1, rotate: 0 }}
          transition={{ type: 'spring', delay: 0.1, damping: 12 }}
          className={`relative mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-3xl border ${outcomeStyles.icon}`}
        >
          {!isLose && (
            <span className={`absolute inset-0 rounded-3xl animate-pulse-ring ${outcomeStyles.ring}`} />
          )}
          {isLose ? (
            <ShieldX className="relative h-10 w-10" />
          ) : isWin ? (
            <Trophy className="relative h-10 w-10" />
          ) : (
            <Star className="relative h-10 w-10" />
          )}
        </motion.div>
        <span
          className={`relative inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[9px] font-extrabold uppercase tracking-[0.2em] ${outcomeStyles.badge}`}
        >
          {isLose ? 'Поражение' : isWin ? 'Победа' : 'Завершено'}
        </span>
        <p className="relative mt-3 text-[11px] font-bold uppercase tracking-[0.22em] text-text-muted">
          {result.game_name}
        </p>
        <motion.h2
          initial={{ opacity: 0, scale: 0.92, y: 6 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ delay: 0.08, type: 'spring', stiffness: 280, damping: 20 }}
          className={`relative mt-1 font-display text-4xl font-extrabold tracking-tight sm:text-5xl ${outcomeStyles.label}`}
        >
          {isLose ? 'Поражение' : isWin ? 'Победа!' : title}
        </motion.h2>
        {resolvedOutcome !== 'neutral' && (
          <h3 className="relative mt-1 text-[10px] font-bold uppercase tracking-[0.24em] text-text-muted">
            {title}
          </h3>
        )}
        <p className={`relative mt-1 text-xs font-semibold ${outcomeStyles.label}`}>
          {outcomeText}
        </p>
        <div className="relative mt-5">
          <motion.span
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.12, duration: 0.3 }}
            className="inline-block font-display text-5xl font-extrabold text-text-primary"
          >
            <AnimatedNumber value={result.score} from={0} duration={1100} />
          </motion.span>
          <span className="ml-2 text-sm text-text-secondary">очков</span>
        </div>
        {newRecord && (
          <motion.div
            initial={{ opacity: 0, scale: 0.7, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={{ delay: 0.35, type: 'spring', stiffness: 320, damping: 18 }}
            className="relative mt-3 inline-flex items-center gap-1.5 rounded-full border border-gold/40 bg-gold/10 px-3 py-1 text-[10px] font-extrabold uppercase tracking-[0.18em] text-gold shadow-[0_0_26px_-8px_rgba(242,199,106,0.8)]"
          >
            <Sparkles className="h-3.5 w-3.5 animate-pulse" />
            Новый рекорд
          </motion.div>
        )}
      </div>

      <div className="grid grid-cols-2 divide-x divide-border border-b border-border sm:grid-cols-4">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="px-2 py-4 text-center"
        >
          <Coins className="mx-auto mb-1 h-5 w-5 text-gold" />
          <p className="text-lg font-bold text-text-primary">
            +<AnimatedNumber value={result.coins_earned} from={0} duration={900} />
          </p>
          <p className="text-[10px] uppercase tracking-wide text-text-muted">
            Монеты
          </p>
        </motion.div>
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.16 }}
          className="px-2 py-4 text-center"
        >
          <Zap className="mx-auto mb-1 h-5 w-5 text-accent-primary" />
          <p className="text-lg font-bold text-text-primary">
            +<AnimatedNumber value={result.xp_earned} from={0} duration={900} />
          </p>
          <p className="text-[10px] uppercase tracking-wide text-text-muted">
            XP
          </p>
        </motion.div>
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.22 }}
          className="px-2 py-4 text-center"
        >
          <Clock className="mx-auto mb-1 h-5 w-5 text-blue" />
          <p className="text-lg font-bold text-text-primary">
            {result.duration_seconds}s
          </p>
          <p className="text-[10px] uppercase tracking-wide text-text-muted">
            Время
          </p>
        </motion.div>
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.28 }}
          className={
            newRecord
              ? 'relative bg-gold/[0.06] px-2 py-4 text-center ring-1 ring-inset ring-gold/30'
              : 'px-2 py-4 text-center'
          }
        >
          <Trophy
            className={`mx-auto mb-1 h-5 w-5 ${newRecord ? 'text-gold' : 'text-purple'}`}
          />
          <p className="text-lg font-bold text-text-primary">
            <AnimatedNumber
              value={bestScore ?? result.score}
              from={0}
              duration={900}
            />
          </p>
          <p className="text-[10px] uppercase tracking-wide text-text-muted">
            Рекорд
          </p>
          {newRecord && (
            <span className="mt-1 inline-flex items-center gap-0.5 rounded bg-gold px-1 py-0.5 text-[7px] font-extrabold uppercase tracking-wide text-[#2a1d00]">
              <Sparkles className="h-2 w-2" />
              New
            </span>
          )}
        </motion.div>
      </div>

      {hasRewards && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.4 }}
          className="flex items-center justify-center gap-2 border-b border-border bg-accent-primary/[0.04] px-4 py-2 text-[11px] font-semibold text-accent-primary"
        >
          <span className="h-1.5 w-1.5 rounded-full bg-accent-primary" />
          {result.replayed
            ? 'Результат уже был засчитан ранее'
            : 'Награды зачислены на счёт'}
        </motion.div>
      )}

      {children && <div className="border-b border-border px-5 py-4">{children}</div>}

      {actions ? (
        <div className="p-5">{actions}</div>
      ) : (
        <div className="flex flex-col gap-2 p-5 sm:flex-row">
          {onReplay && (
            <Button
              fullWidth
              onClick={onReplay}
              loading={replayLoading}
              leftIcon={<RotateCcw className="h-4 w-4" />}
            >
              {isLose ? 'Попробовать снова' : 'Играть снова'}
            </Button>
          )}
          <Button
            fullWidth
            variant="secondary"
            onClick={() => navigate('/app/games')}
            leftIcon={<Home className="h-4 w-4" />}
          >
            К списку игр
          </Button>
        </div>
      )}
    </motion.div>
  );
}
