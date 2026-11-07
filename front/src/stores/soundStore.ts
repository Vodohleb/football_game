import { create } from 'zustand';

const ENABLED_KEY = 'football-arena-sound-enabled';
const VOLUME_KEY = 'football-arena-sound-volume';

function clampVolume(value: number): number {
  return Math.min(1, Math.max(0, value));
}

function readEnabled(): boolean {
  if (typeof window === 'undefined') {
    return true;
  }
  try {
    const raw = window.localStorage.getItem(ENABLED_KEY);
    return raw === null ? true : raw === 'true';
  } catch {
    return true;
  }
}

function readVolume(): number {
  if (typeof window === 'undefined') {
    return 0.7;
  }
  try {
    const raw = window.localStorage.getItem(VOLUME_KEY);
    if (raw === null) {
      return 0.7;
    }
    const parsed = Number(raw);
    return Number.isFinite(parsed) ? clampVolume(parsed) : 0.7;
  } catch {
    return 0.7;
  }
}

interface SoundState {
  enabled: boolean;
  volume: number;
  toggle: () => void;
  setEnabled: (enabled: boolean) => void;
  setVolume: (volume: number) => void;
}

function persist(enabled: boolean, volume: number) {
  if (typeof window === 'undefined') {
    return;
  }
  try {
    window.localStorage.setItem(ENABLED_KEY, String(enabled));
    window.localStorage.setItem(VOLUME_KEY, String(volume));
  } catch {
    // Storage can be unavailable in private mode; sound still works.
  }
}

export const useSoundStore = create<SoundState>((set, get) => ({
  enabled: readEnabled(),
  volume: readVolume(),
  toggle: () => {
    const next = !get().enabled;
    persist(next, get().volume);
    set({ enabled: next });
  },
  setEnabled: (enabled) => {
    persist(enabled, get().volume);
    set({ enabled });
  },
  setVolume: (volume) => {
    const next = clampVolume(volume);
    persist(get().enabled, next);
    set({ volume: next });
  },
}));
