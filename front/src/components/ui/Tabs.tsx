import { motion } from 'framer-motion';
import { useId } from 'react';

import { cn } from '@/utils/cn';

interface TabItem<T extends string> {
  value: T;
  label: string;
  count?: number;
}

interface TabsProps<T extends string> {
  items: TabItem<T>[];
  value: T;
  onChange: (value: T) => void;
  className?: string;
  scrollable?: boolean;
}

export function Tabs<T extends string>({
  items,
  value,
  onChange,
  className,
  scrollable = false,
}: TabsProps<T>) {
  const indicatorId = useId();
  return (
    <div
      role="tablist"
      className={cn(
        'flex gap-1 rounded-xl border border-border-strong bg-bg-card/90 p-1 shadow-card',
        scrollable && 'no-scrollbar overflow-x-auto',
        className,
      )}
    >
      {items.map((item) => {
        const active = value === item.value;
        return (
          <motion.button
            key={item.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.value)}
            whileTap={{ scale: 0.97 }}
            className={cn(
              'relative flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
              active
                ? 'text-accent-primary'
                : 'text-text-secondary hover:bg-bg-hover hover:text-text-primary',
            )}
          >
            {active && (
              <motion.span
                layoutId={`tab-indicator-${indicatorId}`}
                className="absolute inset-0 rounded-lg bg-accent-primary/15 ring-1 ring-inset ring-accent-primary/20"
                transition={{ type: 'spring', stiffness: 420, damping: 34 }}
              />
            )}
            <span className="relative">{item.label}</span>
            {item.count !== undefined && (
              <span className="relative rounded-full bg-bg-hover px-1.5 text-[10px] font-semibold">
                {item.count}
              </span>
            )}
          </motion.button>
        );
      })}
    </div>
  );
}
