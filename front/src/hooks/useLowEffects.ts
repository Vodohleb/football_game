import { useEffect, useRef } from 'react';
type NavigatorWithHints = Navigator & {
  deviceMemory?: number;
  connection?: { saveData?: boolean };
};

export function detectLowEffects(): boolean {
  if (typeof window === 'undefined') {
    return false;
  }
  if (
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  ) {
    return true;
  }
  const navigatorWithHints = navigator as NavigatorWithHints;
  if (navigatorWithHints.connection?.saveData) {
    return true;
  }
  return (
    navigatorWithHints.deviceMemory !== undefined &&
    navigatorWithHints.deviceMemory <= 4
  );
}

/**
 * Marks the document for the lightweight effect profile on low-end devices
 * and for users who asked the browser to reduce motion.
 */
export function useLowEffects(): void {
  useEffect(() => {
    const root = document.documentElement;
    if (detectLowEffects()) {
      root.dataset.effects = 'low';
    } else {
      delete root.dataset.effects;
    }
    return () => {
      delete root.dataset.effects;
    };
  }, []);
}

export function useLowEffectsRef(): boolean {
  const ref = useRef<boolean | null>(null);
  if (ref.current === null) {
    ref.current = detectLowEffects();
  }
  return ref.current;
}
