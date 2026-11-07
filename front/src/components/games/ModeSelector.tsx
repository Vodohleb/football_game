import { motion } from 'framer-motion';
import { useId } from 'react';

import { cn } from '@/utils/cn';

interface ModeSelectorProps {
  modes: { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
  label?: string;
}

export function ModeSelector({
  modes,
  value,
  onChange,
  label = 'Режим',
}: ModeSelectorProps) {
  const indicatorId = useId();
  return (
    <div>
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-muted">
        {label}
      </p>
      <div className="flex flex-wrap gap-2">
        {modes.map((mode) => {
          const active = value === mode.value;
          return (
            <motion.button
              key={mode.value}
              type="button"
              whileTap={{ scale: 0.96 }}
              onClick={() => onChange(mode.value)}
              className={cn(
                'relative rounded-xl border px-4 py-2 text-sm font-semibold transition-colors',
                active
                  ? 'border-accent-primary/60 text-accent-primary'
                  : 'border-border bg-bg-card text-text-secondary hover:border-[#3a4b5e] hover:text-text-primary',
              )}
            >
              {active && (
                <motion.span
                  layoutId={`mode-indicator-${indicatorId}`}
                  className="absolute inset-0 rounded-xl bg-accent-primary/15"
                  transition={{ type: 'spring', stiffness: 420, damping: 34 }}
                />
              )}
              <span className="relative">{mode.label}</span>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}
