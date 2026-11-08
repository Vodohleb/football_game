import { ArrowRight, Lock, PackageOpen, Sparkles } from 'lucide-react';

import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { CurrencyDisplay } from '@/components/ui/CurrencyDisplay';
import type { Pack, PackProbability } from '@/types/api';
import { cn } from '@/utils/cn';
import { rarityStyle } from '@/utils/rarity';

function PackArt({ pack }: { pack: Pack }) {
  const accent =
    pack.code === 'legend'
      ? 'from-rose-500/40 via-fuchsia-900/30 to-bg-card'
      : pack.code === 'gold'
        ? 'from-amber-500/40 via-yellow-900/30 to-bg-card'
        : 'from-blue-500/30 via-slate-800/40 to-bg-card';
  const Glow = pack.code === 'legend' ? Sparkles : PackageOpen;

  return (
    <div
      className={cn(
        'noise-overlay relative flex h-44 items-center justify-center overflow-hidden rounded-2xl border border-white/10 bg-gradient-to-br',
        accent,
      )}
    >
      <div className="pointer-events-none absolute -right-10 -top-10 h-44 w-44 rounded-full bg-white/15 blur-2xl" />
      <div className="pointer-events-none absolute inset-0 grid-pattern opacity-30" />
      <div className="pointer-events-none absolute inset-0 pack-rays opacity-20" />
      {pack.image_url ? (
        <img
          src={pack.image_url}
          alt={pack.name}
          loading="lazy"
          decoding="async"
          className="absolute inset-0 h-full w-full object-cover opacity-80 transition-transform duration-700 group-hover:scale-105"
        />
      ) : null}
      <div className="relative flex h-28 w-24 flex-col items-center justify-center rounded-xl border border-white/20 bg-black/30 shadow-2xl backdrop-blur transition-transform duration-500 group-hover:-translate-y-1 group-hover:rotate-1">
        <div className="foil pointer-events-none absolute inset-0 rounded-xl" />
        <Glow className="relative h-9 w-9 text-white/85" />
        <span className="relative mt-1 text-[9px] font-bold uppercase tracking-[0.18em] text-white/50">
          {pack.cards_count} cards
        </span>
      </div>
      <Badge className="absolute left-3 top-3" variant="default">
        {pack.code}
      </Badge>
    </div>
  );
}

const CATEGORY_LABELS: Record<string, string> = {
  bronze: 'Bronze',
  silver: 'Silver',
  gold: 'Gold',
  rare_gold: 'Rare Gold',
  epic: 'Epic',
  legendary: 'Legendary',
  special: 'Special',
  icon: 'Icon',
  standard: 'Standard',
};

const PERIOD_LABELS: Record<string, string> = {
  daily: 'в день',
  weekly: 'в неделю',
  lifetime: 'всего',
};

function ProbabilityRow({ probability }: { probability: PackProbability }) {
  const style = rarityStyle(probability.rarity);
  return (
    <div className="flex items-center gap-2">
      <span className="w-20 shrink-0 text-[10px] font-semibold text-text-secondary">
        {style.label}
      </span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-bg-hover">
        <div
          className="h-full rounded-full"
          style={{
            width: `${Math.min(100, probability.probability)}%`,
            background: `linear-gradient(90deg, ${style.accent}, #c8ff3d)`,
          }}
        />
      </div>
      <span className="w-11 text-right text-[10px] tabular-nums text-text-muted">
        {probability.probability}%
      </span>
    </div>
  );
}

interface PackCardProps {
  pack: Pack;
  balance?: number;
  onOpen: () => void;
  className?: string;
}

export function PackCard({ pack, balance, onOpen, className }: PackCardProps) {
  const enough = balance === undefined || balance >= pack.price;

  return (
    <div
      className={cn(
        'premium-panel group flex flex-col rounded-3xl p-4 transition-transform duration-300 hover:-translate-y-1',
        className,
      )}
    >
      <PackArt pack={pack} />

      <div className="mt-4 flex items-start justify-between gap-2">
        <div>
          <h2 className="font-display text-lg font-bold text-text-primary">{pack.name}</h2>
          <p className="mt-1 text-xs text-text-secondary">
            {pack.description ?? 'Случайный набор карточек'}
          </p>
        </div>
        <Badge variant="info">{pack.cards_count} карт</Badge>
      </div>

      <div className="mt-3 flex flex-wrap gap-1.5">
        <Badge variant="default">
          {CATEGORY_LABELS[pack.category] ?? pack.category}
        </Badge>
        {pack.min_rarity && (
          <Badge className={rarityStyle(pack.min_rarity).chip}>
            Мин. {rarityStyle(pack.min_rarity).label}
          </Badge>
        )}
        {pack.purchase_limit_per_user && (
          <Badge variant="warning">
            {pack.purchase_limit_per_user}{' '}
            {PERIOD_LABELS[pack.purchase_limit_period ?? 'lifetime'] ?? ''}
          </Badge>
        )}
      </div>

      {pack.special_names.length > 0 && (
        <p className="mt-2 text-[10px] text-text-muted">
          Спецверсии: {pack.special_names.join(', ')}
        </p>
      )}

      {pack.probabilities.length > 0 && (
        <div className="mt-4 space-y-1.5 rounded-xl border border-border bg-bg-secondary p-3">
          <p className="mb-2 flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
            <Sparkles className="h-3 w-3" />
            Вероятности
          </p>
          {pack.probabilities.map((probability) => (
            <ProbabilityRow key={probability.rarity} probability={probability} />
          ))}
        </div>
      )}

      {(pack.walkout_min_rarity || pack.walkout_min_overall) && (
        <p className="mt-2 text-[10px] text-text-muted">
          Walkout: {pack.walkout_min_rarity
            ? rarityStyle(pack.walkout_min_rarity).label
            : `${pack.walkout_min_overall}+ OVR`}
        </p>
      )}

      <div className="mt-auto flex items-center justify-between gap-2 border-t border-border pt-4">
        <span className="flex flex-col gap-0.5">
          <CurrencyDisplay amount={pack.price} size="md" />
          {!enough && balance !== undefined && (
            <span className="flex items-center gap-1 text-[10px] font-semibold text-text-muted">
              <Lock className="h-2.5 w-2.5" />
              Не хватает {Math.max(0, pack.price - balance).toLocaleString('ru-RU')}
            </span>
          )}
        </span>
        <Button
          size="sm"
          disabled={!enough}
          sound={enough}
          onClick={onOpen}
          rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
        >
          {enough ? 'Открыть' : 'Не хватает'}
        </Button>
      </div>
    </div>
  );
}

export { PackArt as PackCardArt };
export { ProbabilityRow as PackProbabilityRow };
