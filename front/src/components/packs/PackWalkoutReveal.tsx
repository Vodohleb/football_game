import { motion } from 'framer-motion';
import { ChevronRight, FastForward, Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { CountryFlag } from '@/components/players/CountryFlag';
import { EntityCrest } from '@/components/players/EntityCrest';
import { Button } from '@/components/ui/Button';
import type { UserCard } from '@/types/api';
import { RARITY_ORDER, rarityStyle } from '@/utils/rarity';

interface PackWalkoutRevealProps {
  card: UserCard;
  reason?: string | null;
  onDone: () => void;
}

export function PackWalkoutReveal({
  card,
  reason,
  onDone,
}: PackWalkoutRevealProps) {
  const style = rarityStyle(card.card.rarity);
  const rank = RARITY_ORDER.indexOf(card.card.rarity);
  const [stage, setStage] = useState(0);

  useEffect(() => {
    setStage(0);
    const first = window.setTimeout(() => setStage(1), 1500);
    const second = window.setTimeout(() => setStage(2), 3600);
    return () => {
      window.clearTimeout(first);
      window.clearTimeout(second);
    };
  }, [card.id]);

  return (
    <div className="relative flex min-h-[520px] w-full flex-col items-center justify-center overflow-hidden rounded-3xl border border-white/10 px-4 py-8 text-center">
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background: `radial-gradient(circle at 50% 42%, ${style.accent}55, transparent 45%), radial-gradient(circle at 50% 62%, rgba(5,8,12,0.2), rgba(5,8,12,0.98) 78%)`,
        }}
      />
      <div className="pointer-events-none absolute inset-0 pack-rays animate-rays opacity-30" />
      {Array.from({ length: 20 }).map((_, particle) => (
        <span
          key={particle}
          className="cover-spark pointer-events-none absolute h-1.5 w-1.5 rounded-full"
          style={{
            left: `${4 + ((particle * 29) % 92)}%`,
            top: `${4 + ((particle * 47) % 92)}%`,
            background: style.accent,
            animationDelay: `${particle * 0.12}s`,
          }}
        />
      ))}

      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        className="relative inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-[10px] font-extrabold uppercase tracking-[0.3em]"
        style={{
          borderColor: `${style.accent}88`,
          color: style.accent,
          background: 'rgba(0,0,0,0.45)',
          boxShadow: `0 0 30px ${style.accent}55`,
        }}
      >
        <Sparkles className="h-3.5 w-3.5" />
        Walkout {reason === 'overall' ? '· OVR' : ''}
      </motion.div>

      <div className="relative mt-6 flex flex-col items-center">
        <div
          className="pointer-events-none absolute inset-0 scale-125 rounded-full blur-3xl"
          style={{ background: `${style.accent}44` }}
        />
        <motion.div
          animate={
            stage === 0
              ? {
                  scale: [1, 1.02, 1],
                  filter: [
                    'brightness(0) blur(6px)',
                    'brightness(0) blur(2px)',
                    'brightness(0) blur(6px)',
                  ],
                }
              : { scale: 1, filter: 'brightness(1) blur(0px)' }
          }
          transition={
            stage === 0
              ? { duration: 1.2, repeat: Infinity }
              : { duration: 0.8, ease: 'easeOut' }
          }
          className="relative w-52 sm:w-60"
          style={{ filter: stage === 0 ? 'brightness(0) blur(4px)' : undefined }}
        >
          <PlayerCard
            card={card.card}
            size="lg"
            showStats={stage >= 2}
          />
        </motion.div>

        <div className="relative mt-4 min-h-16">
          <motion.p
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: stage >= 1 ? 1 : 0, y: 0 }}
            className="font-display text-2xl font-extrabold text-white"
          >
            {stage >= 1 ? card.card.player_full_name : '???'}
          </motion.p>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: stage >= 1 ? 1 : 0 }}
            className="mt-2 flex items-center justify-center gap-2 text-sm text-white/70"
          >
            <CountryFlag
              nationality={card.card.nationality}
              code={card.card.nationality_code}
              flagUrl={card.card.flag_url}
              size="sm"
            />
            <span className="truncate">{card.card.nationality}</span>
            <span className="text-white/25">·</span>
            <EntityCrest
              kind="club"
              name={card.card.club}
              shortName={card.card.club_short_name}
              logoUrl={card.card.club_logo_url}
              size="xs"
            />
            <span className="truncate">{card.card.club}</span>
          </motion.div>
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: stage >= 2 ? 1 : 0 }}
            className="mt-1 text-[10px] font-bold uppercase tracking-[0.22em] text-white/45"
          >
            {card.card.position} · {card.card.overall_rating} OVR
            {rank >= 5 ? ' · Legendary' : rank >= 4 ? ' · Icon' : ''}
          </motion.p>
        </div>
      </div>

      <div className="relative mt-5 flex items-center gap-2">
        {stage < 2 && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setStage(2)}
            leftIcon={<FastForward className="h-3.5 w-3.5" />}
          >
            Пропустить
          </Button>
        )}
        {stage >= 2 && (
          <Button
            size="md"
            onClick={onDone}
            rightIcon={<ChevronRight className="h-4 w-4" />}
          >
            Продолжить
          </Button>
        )}
      </div>
    </div>
  );
}
