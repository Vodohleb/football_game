import { motion } from 'framer-motion';
import { Coins } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { useWalletStore } from '@/stores/walletStore';
import { cn } from '@/utils/cn';

interface CoinBalanceProps {
  className?: string;
  showLabel?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

const SIZES = {
  sm: 'h-8 px-2.5 text-xs gap-1.5',
  md: 'h-10 px-3 text-sm gap-2',
  lg: 'h-12 px-4 text-base gap-2.5',
};

export function CoinBalance({
  className,
  showLabel = false,
  size = 'md',
}: CoinBalanceProps) {
  const balance = useWalletStore((state) => state.balance);
  const known = useWalletStore((state) => state.known);
  const previousRef = useRef(balance);
  const mountedRef = useRef(false);
  const [flash, setFlash] = useState<'up' | 'down' | null>(null);

  useEffect(() => {
    if (!known) {
      return;
    }
    if (!mountedRef.current) {
      mountedRef.current = true;
      previousRef.current = balance;
      return;
    }
    const previous = previousRef.current;
    previousRef.current = balance;
    if (balance === previous) {
      return;
    }
    setFlash(balance > previous ? 'up' : 'down');
    const timer = window.setTimeout(() => setFlash(null), 1100);
    return () => window.clearTimeout(timer);
  }, [balance, known]);

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border font-bold transition-colors duration-300',
        flash === 'up'
          ? 'border-accent-primary/50 bg-accent-primary/15 text-accent-primary'
          : flash === 'down'
            ? 'border-red/45 bg-red/10 text-red'
            : 'border-gold/25 bg-gold/10 text-gold',
        SIZES[size],
        className,
      )}
      title="Монеты"
    >
      <motion.span
        animate={
          flash
            ? { scale: [1, 1.22, 1], rotate: [0, -10, 0] }
            : { scale: 1, rotate: 0 }
        }
        transition={{ duration: 0.55, ease: 'easeOut' }}
        className="inline-flex"
      >
        <Coins className={size === 'lg' ? 'h-5 w-5' : 'h-4 w-4'} />
      </motion.span>
      {showLabel && <span className="font-medium text-gold/70">Монеты</span>}
      {known ? (
        <AnimatedNumber value={balance} className="tabular-nums" />
      ) : (
        <span className="tabular-nums">—</span>
      )}
    </span>
  );
}
