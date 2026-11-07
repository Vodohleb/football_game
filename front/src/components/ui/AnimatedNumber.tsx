import { useEffect, useRef, useState } from 'react';

import { cn } from '@/utils/cn';
import { formatNumber } from '@/utils/format';

function easeOutExpo(progress: number): number {
  return progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
}

interface UseAnimatedNumberOptions {
  duration?: number;
  disabled?: boolean;
  from?: number;
}

export function useAnimatedNumber(
  value: number,
  { duration = 720, disabled = false, from }: UseAnimatedNumberOptions = {},
): number {
  const [display, setDisplay] = useState(() =>
    from === undefined ? value : from,
  );
  const displayRef = useRef(from === undefined ? value : from);
  const frameRef = useRef<number | null>(null);

  useEffect(() => {
    if (disabled) {
      if (frameRef.current !== null) {
        cancelAnimationFrame(frameRef.current);
        frameRef.current = null;
      }
      displayRef.current = value;
      setDisplay(value);
      return;
    }

    const start = performance.now();
    const startValue = displayRef.current;
    const delta = value - startValue;
    if (delta === 0) {
      return;
    }

    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = easeOutExpo(progress);
      const next =
        progress === 1 ? value : Math.round(startValue + delta * eased);
      displayRef.current = next;
      setDisplay(next);
      if (progress < 1) {
        frameRef.current = requestAnimationFrame(tick);
      } else {
        frameRef.current = null;
      }
    };

    frameRef.current = requestAnimationFrame(tick);
    return () => {
      if (frameRef.current !== null) {
        cancelAnimationFrame(frameRef.current);
        frameRef.current = null;
      }
    };
  }, [value, duration, disabled]);

  return disabled ? value : display;
}

interface AnimatedNumberProps {
  value: number;
  from?: number;
  duration?: number;
  format?: (value: number) => string;
  className?: string;
}

export function AnimatedNumber({
  value,
  from,
  duration = 720,
  format = formatNumber,
  className,
}: AnimatedNumberProps) {
  const display = useAnimatedNumber(value, { from, duration });
  return <span className={cn('tabular-nums', className)}>{format(display)}</span>;
}
