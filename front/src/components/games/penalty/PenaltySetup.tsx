import { AnimatePresence, motion } from 'framer-motion';
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Crown,
  Flame,
  Flag,
  Play,
  Shield,
  Target,
  type LucideIcon,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import { GameCover } from '@/components/games/GameCover';
import { GameIcon } from '@/components/games/GameIcon';
import { PenaltyDifficultyStars } from '@/components/games/penalty/PenaltyDifficultyStars';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  PENALTY_DIFFICULTIES,
  penaltyDifficultyMeta,
  type PenaltyDifficulty,
} from '@/constants/penaltyDifficulty';
import { playSfx } from '@/services/soundService';
import { cn } from '@/utils/cn';

const ICONS: Record<PenaltyDifficulty, LucideIcon> = {
  easy: Flag,
  medium: Shield,
  hard: Flame,
  expert: Crown,
};

interface PenaltySetupProps {
  difficulty: PenaltyDifficulty;
  onDifficultyChange: (difficulty: PenaltyDifficulty) => void;
  onStart: () => void;
  starting?: boolean;
  error?: string | null;
}

export function PenaltySetup({
  difficulty,
  onDifficultyChange,
  onStart,
  starting = false,
  error = null,
}: PenaltySetupProps) {
  const selected = penaltyDifficultyMeta(difficulty);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/app/games"
          className="inline-flex items-center gap-2 rounded-xl border border-border-strong bg-bg-card/80 px-3 py-2 text-xs font-semibold text-text-secondary transition-colors hover:border-border-strong hover:bg-bg-elevated hover:text-text-primary"
        >
          <ArrowLeft className="h-4 w-4" />
          Каталог игр
        </Link>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="danger">5 ударов</Badge>
          <Badge variant="info">9 секторов</Badge>
          <Badge variant="gold">Прогноз вратаря +40</Badge>
          <Badge variant="purple">4 сложности</Badge>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-[1.12fr_0.88fr]">
        <motion.section
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.42, ease: [0.16, 1, 0.3, 1] }}
          className="group/start relative min-h-[380px] overflow-hidden rounded-[2rem] border border-white/10 shadow-card sm:min-h-[440px] lg:min-h-[640px]"
        >
          <GameCover code="penalty" fill showGlyph={false} />
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/72 via-bg-primary/22 to-transparent" />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-4/5 bg-gradient-to-t from-bg-primary via-bg-primary/80 to-transparent" />
          <div className="relative flex h-full flex-col justify-end p-6 sm:p-8 lg:p-10">
            <motion.div
              initial={{ opacity: 0, scale: 0.8, rotate: -8 }}
              animate={{ opacity: 1, scale: 1, rotate: 0 }}
              transition={{ type: 'spring', stiffness: 260, damping: 20, delay: 0.06 }}
            >
              <GameIcon code="penalty" size="lg" />
            </motion.div>
            <p className="mt-5 text-[10px] font-bold uppercase tracking-[0.24em] text-red">
              Игровой режим · Solo
            </p>
            <h1 className="mt-1 font-display text-4xl font-extrabold leading-[0.98] text-white text-shadow-hero sm:text-5xl lg:text-6xl">
              Penalty Shootout
            </h1>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-white/75 sm:text-[15px]">
              Пять ударов, девять секторов и вратарь, который учится читать
              ваши решения. Перед ударом можно спрогнозировать прыжок вратаря и
              получить +40 очков за точный прогноз. Выберите сложность перед
              каждым матчем.
            </p>
            <div className="mt-5 grid max-w-lg grid-cols-3 gap-2">
              {[
                { label: 'Ударов', value: '5' },
                { label: 'Секторов', value: '9' },
                { label: 'Сложности', value: '4' },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-2xl border border-white/15 bg-black/40 px-3 py-2 backdrop-blur"
                >
                  <p className="font-score text-lg font-bold text-white">
                    {item.value}
                  </p>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/50">
                    {item.label}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </motion.section>

        <motion.section
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.42, delay: 0.06, ease: [0.16, 1, 0.3, 1] }}
          className="premium-panel flex flex-col rounded-[2rem] p-5 sm:p-6"
        >
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-accent-primary">
              Подготовка к матчу
            </p>
            <h2 className="mt-1 text-2xl font-extrabold text-text-primary">
              Выберите сложность
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-text-secondary">
              Уровень меняет поведение вратаря и скорость его реакции.
              По умолчанию выбрана средняя сложность.
            </p>
          </div>

          <div
            role="radiogroup"
            aria-label="Сложность Penalty Shootout"
            className="mt-4 space-y-2"
          >
            {PENALTY_DIFFICULTIES.map((item) => {
              const Icon = ICONS[item.key];
              const active = item.key === difficulty;
              return (
                <motion.button
                  key={item.key}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  whileTap={{ scale: 0.985 }}
                  onClick={() => {
                    playSfx('click');
                    onDifficultyChange(item.key);
                  }}
                  className={cn(
                    'relative w-full overflow-hidden rounded-2xl border p-3 text-left transition-[background-color,border-color,box-shadow] duration-300',
                    active
                      ? 'bg-white/[0.065] shadow-card'
                      : 'border-border-strong/70 bg-bg-card/70 hover:border-border-strong hover:bg-bg-elevated',
                  )}
                  style={
                    active
                      ? {
                          borderColor: `${item.color}aa`,
                          boxShadow: `0 18px 44px -28px ${item.color}, inset 0 1px 0 rgba(255,255,255,0.08)`,
                        }
                      : undefined
                  }
                >
                  <span
                    className="pointer-events-none absolute inset-y-0 left-0 w-[3px]"
                    style={{
                      background: active ? item.color : 'transparent',
                    }}
                  />
                  <div className="flex items-center gap-3">
                    <span
                      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border"
                      style={{
                        background: item.soft,
                        borderColor: `${item.color}44`,
                        color: item.color,
                      }}
                    >
                      <Icon className="h-4 w-4" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-extrabold text-text-primary">
                          {item.label}
                        </span>
                        <PenaltyDifficultyStars
                          stars={item.stars}
                          color={item.color}
                        />
                      </div>
                      <p className="mt-0.5 text-[11px] text-text-secondary">
                        {item.tagline}
                      </p>
                    </div>
                    <CheckCircle2
                      className={cn(
                        'h-4 w-4 shrink-0 transition-opacity',
                        active ? 'opacity-100' : 'opacity-0',
                      )}
                      style={{ color: item.color }}
                    />
                  </div>
                  <AnimatePresence initial={false}>
                    {active && (
                      <motion.div
                        key={`${item.key}-keeper`}
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.24, ease: 'easeOut' }}
                        className="overflow-hidden"
                      >
                        <p className="mt-2.5 border-t border-white/10 pt-2 text-[11px] leading-relaxed text-text-muted">
                          <span style={{ color: item.color }}>
                            Вратарь:{' '}
                          </span>
                          {item.keeper}
                        </p>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.button>
              );
            })}
          </div>

          <AnimatePresence mode="wait">
            <motion.div
              key={selected.key}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.2 }}
              className="mt-3 rounded-xl border border-white/10 bg-black/25 px-3 py-2.5"
            >
              <p
                className="text-[10px] font-bold uppercase tracking-[0.18em]"
                style={{ color: selected.color }}
              >
                {selected.label}
              </p>
              <p className="mt-1 text-[11px] leading-relaxed text-text-secondary">
                {selected.description}
              </p>
            </motion.div>
          </AnimatePresence>

          <div className="mt-auto pt-4">
            {error ? (
              <div
                role="alert"
                className="mb-2.5 flex items-start gap-2 rounded-xl border border-red/30 bg-red/10 px-3 py-2.5 text-[11px] leading-relaxed text-red"
              >
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <span>{error}</span>
              </div>
            ) : null}
            <Button
              size="lg"
              fullWidth
              sound={false}
              leftIcon={<Play className="h-4 w-4 fill-current" />}
              loading={starting}
              onClick={() => {
                playSfx('start');
                onStart();
              }}
            >
              Начать матч
            </Button>
            <Link
              to="/app/games"
              className="mt-2 flex h-10 items-center justify-center gap-2 rounded-xl text-xs font-semibold text-text-muted transition-colors hover:text-text-primary"
            >
              <Target className="h-3.5 w-3.5" />
              Вернуться в каталог
            </Link>
          </div>
        </motion.section>
      </div>
    </div>
  );
}
