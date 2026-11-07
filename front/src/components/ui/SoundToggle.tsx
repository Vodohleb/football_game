import { AnimatePresence, motion } from 'framer-motion';
import { Volume1, Volume2, VolumeX, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import { playSfx } from '@/services/soundService';
import { useSoundStore } from '@/stores/soundStore';
import { cn } from '@/utils/cn';

export function SoundSettings({
  className,
  onClose,
}: {
  className?: string;
  onClose?: () => void;
}) {
  const enabled = useSoundStore((state) => state.enabled);
  const volume = useSoundStore((state) => state.volume);
  const toggle = useSoundStore((state) => state.toggle);
  const setVolume = useSoundStore((state) => state.setVolume);
  const percent = Math.round(volume * 100);

  return (
    <div
      className={cn(
        'rounded-xl border border-border bg-bg-card p-3 text-left',
        className,
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-text-muted">
          Звук
        </p>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-text-muted hover:bg-bg-hover hover:text-text-primary"
            aria-label="Закрыть настройки звука"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={enabled}
        onClick={() => {
          toggle();
          if (!enabled) {
            playSfx('click');
          }
        }}
        className="mt-3 flex w-full items-center justify-between gap-3 rounded-lg border border-border/70 bg-bg-secondary px-3 py-2 text-xs font-semibold text-text-primary transition-colors hover:border-border"
      >
        Звуковые эффекты
        <span
          className={cn(
            'relative h-5 w-9 rounded-full transition-colors',
            enabled ? 'bg-accent-primary/80' : 'bg-bg-hover',
          )}
        >
          <span
            className={cn(
              'absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-[left]',
              enabled ? 'left-[18px]' : 'left-0.5',
            )}
          />
        </span>
      </button>
      <label className="mt-3 block text-[11px] font-semibold text-text-secondary">
        Громкость
        <span className="float-right font-score text-text-primary">{percent}%</span>
      </label>
      <input
        type="range"
        min={0}
        max={100}
        step={5}
        value={percent}
        disabled={!enabled}
        onChange={(event) => {
          const next = Number(event.target.value) / 100;
          setVolume(next);
          if (next > 0 && !enabled) {
            useSoundStore.getState().setEnabled(true);
          }
        }}
        onPointerUp={() => playSfx('click')}
        className="mt-2 h-1.5 w-full cursor-pointer appearance-none rounded-full bg-bg-hover accent-[#48d597] disabled:cursor-not-allowed disabled:opacity-40"
        aria-label="Громкость звуковых эффектов"
      />
      <p className="mt-2 text-[10px] leading-relaxed text-text-muted">
        Настройки сохраняются на этом устройстве. Звук включается только после
        действия пользователя.
      </p>
    </div>
  );
}

interface SoundToggleProps {
  className?: string;
}

export function SoundToggle({ className }: SoundToggleProps) {
  const enabled = useSoundStore((state) => state.enabled);
  const volume = useSoundStore((state) => state.volume);
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const handlePointer = (event: PointerEvent) => {
      if (
        rootRef.current &&
        !rootRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    };
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false);
      }
    };
    window.addEventListener('pointerdown', handlePointer);
    window.addEventListener('keydown', handleKey);
    return () => {
      window.removeEventListener('pointerdown', handlePointer);
      window.removeEventListener('keydown', handleKey);
    };
  }, [open]);

  const Icon = !enabled || volume === 0 ? VolumeX : volume < 0.5 ? Volume1 : Volume2;

  return (
    <div ref={rootRef} className={cn('relative', className)}>
      <button
        type="button"
        onClick={() => {
          setOpen((value) => !value);
          playSfx('click');
        }}
        className="flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-bg-card text-text-secondary transition-colors hover:border-border hover:text-text-primary"
        aria-label={enabled ? 'Настройки звука' : 'Звук выключен, открыть настройки'}
        aria-expanded={open}
        title="Настройки звука"
      >
        <Icon className={cn('h-4 w-4', !enabled && 'text-text-muted')} />
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, scale: 0.98 }}
            transition={{ duration: 0.18 }}
            className="absolute right-0 top-12 z-50 w-64 rounded-2xl border border-border bg-bg-secondary p-2 shadow-2xl"
          >
            <SoundSettings onClose={() => setOpen(false)} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
