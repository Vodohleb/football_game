import { motion } from 'framer-motion';
import { ChevronRight, Eye, Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { Button } from '@/components/ui/Button';
import type { UserCard } from '@/types/api';
import { cn } from '@/utils/cn';
import { RARITY_ORDER, rarityStyle } from '@/utils/rarity';

interface PackCardRevealProps {
  card: UserCard;
  onNext: () => void;
  isLast: boolean;
  index: number;
  total: number;
}

export function PackCardReveal({
  card,
  onNext,
  isLast,
  index,
  total,
}: PackCardRevealProps) {
  const style = rarityStyle(card.card.rarity);
  const rank = RARITY_ORDER.indexOf(card.card.rarity);
  const [stage, setStage] = useState(0);

  useEffect(() => {
    setStage(0);
    const first = window.setTimeout(() => setStage(1), 550);
    const second = window.setTimeout(() => setStage(2), 1650);
    return () => {
      window.clearTimeout(first);
      window.clearTimeout(second);
    };
  }, [card.id]);

  return (
    <div className="flex w-full flex-col items-center">
      <div className="flex w-full max-w-xl items-center justify-between gap-2">
        <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-white/50">
          Карточка {index + 1} из {total}
        </p>
        <div className="flex items-center gap-2">
          {rank >= 2 && (
            <span
              className="rounded-full border px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.18em]"
              style={{ borderColor: `${style.accent}77`, color: style.accent }}
            >
              {style.label}
            </span>
          )}
          <button
            type="button"
            onClick={() => setStage(2)}
            className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-black/30 px-2.5 py-1 text-[10px] font-semibold text-white/60 hover:text-white"
          >
            <Eye className="h-3 w-3" />
            Показать
          </button>
        </div>
      </div>

      <div className="relative mt-5 flex flex-col items-center">
        <div
          className="pointer-events-none absolute inset-0 -z-10 scale-125 rounded-full blur-3xl"
          style={{ background: `${style.accent}33` }}
        />
        {rank >= 3 && (
          <>
            <div className="pointer-events-none absolute inset-0 -z-10 pack-rays animate-rays opacity-25" />
            {Array.from({ length: rank >= 4 ? 14 : 8 }).map((_, particle) => (
              <span
                key={particle}
                className="cover-spark pointer-events-none absolute h-1.5 w-1.5 rounded-full"
                style={{
                  left: `${6 + ((particle * 31) % 88)}%`,
                  top: `${4 + ((particle * 43) % 90)}%`,
                  background: style.accent,
                  animationDelay: `${particle * 0.16}s`,
                }}
              />
            ))}
          </>
        )}

        {stage === 0 ? (
          <motion.div
            initial={{ opacity: 0, rotateY: -90, scale: 0.9 }}
            animate={{ opacity: 1, rotateY: 0, scale: 1 }}
            transition={{ type: 'spring', stiffness: 160, damping: 18 }}
            className="relative flex h-72 w-52 flex-col items-center justify-center overflow-hidden rounded-2xl border border-white/20 sm:h-80 sm:w-60"
            style={{ background: style.surface }}
          >
            <div className="absolute inset-0 grid-pattern opacity-30" />
            <div className="foil absolute inset-0" />
            <Sparkles className="relative h-16 w-16 text-white/80" />
            <span className="relative mt-4 text-[10px] font-bold uppercase tracking-[0.3em] text-white/55">
              {style.label}
            </span>
            <span className="relative mt-1 font-display text-3xl font-extrabold text-white/80">
              ?
            </span>
          </motion.div>
        ) : (
          <motion.div
            initial={{ opacity: 0, rotateY: 70, scale: 0.9 }}
            animate={{ opacity: 1, rotateY: 0, scale: 1 }}
            transition={{ type: 'spring', stiffness: 170, damping: 18 }}
            className="relative w-52 sm:w-60"
          >
            <PlayerCard card={card.card} size="lg" />
            {stage === 1 && (
              <motion.div
                initial={{ opacity: 1 }}
                animate={{ opacity: 0 }}
                transition={{ delay: 0.9, duration: 0.5 }}
                onAnimationComplete={() => setStage(2)}
                className="pointer-events-none absolute inset-x-0 bottom-0 z-20 flex h-1/2 items-end justify-center rounded-b-2xl bg-gradient-to-t from-black via-black/90 to-transparent px-4 pb-5"
              >
                <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-white/60">
                  Имя · клуб · статистика
                </span>
              </motion.div>
            )}
          </motion.div>
        )}

        <div className="relative mt-4 text-center">
          <p className="text-sm font-bold text-white">
            {stage >= 2 ? card.card.player_full_name : 'Раскрываем карточку...'}
          </p>
          <p className="mt-0.5 text-[10px] uppercase tracking-wide text-white/45">
            {stage >= 2
              ? `${card.card.position} · ${card.card.club}`
              : `OVR ${card.card.overall_rating}`}
          </p>
        </div>
      </div>

      <div className="mt-5 flex items-center gap-2">
        {stage < 2 && (
          <Button size="sm" variant="ghost" onClick={() => setStage(2)}>
            Пропустить раскрытие
          </Button>
        )}
        <Button
          size="md"
          onClick={onNext}
          rightIcon={<ChevronRight className="h-4 w-4" />}
        >
          {isLast ? 'К результату' : 'Следующая карточка'}
        </Button>
      </div>

      <div className="mt-4 flex items-center gap-1.5">
        {Array.from({ length: total }).map((_, dot) => (
          <span
            key={dot}
            className={cn(
              'h-1.5 rounded-full transition-all',
              dot === index ? 'w-6' : 'w-1.5 bg-white/20',
            )}
            style={dot === index ? { background: style.accent } : undefined}
          />
        ))}
      </div>
    </div>
  );
}
