import { useSoundStore } from '@/stores/soundStore';

export type SfxKind =
  | 'click'
  | 'pick'
  | 'correct'
  | 'wrong'
  | 'hint'
  | 'goal'
  | 'save'
  | 'kick'
  | 'net'
  | 'win'
  | 'lose'
  | 'start'
  | 'reward'
  | 'achievement'
  | 'levelUp'
  | 'record'
  | 'packOpen'
  | 'packRise'
  | 'cardReveal'
  | 'rareReveal'
  | 'legendaryReveal';

type Tone = {
  frequency: number;
  duration: number;
  delay?: number;
  type?: OscillatorType;
  gain?: number;
  slideTo?: number;
};

const TONES: Record<SfxKind, Tone[]> = {
  click: [{ frequency: 760, duration: 0.045, type: 'sine', gain: 0.018 }],
  pick: [
    { frequency: 520, duration: 0.08, type: 'triangle', gain: 0.04 },
    { frequency: 780, duration: 0.08, delay: 0.05, type: 'triangle', gain: 0.03 },
  ],
  hint: [
    { frequency: 660, duration: 0.12, type: 'sine', gain: 0.035 },
    { frequency: 880, duration: 0.14, delay: 0.07, type: 'sine', gain: 0.03 },
  ],
  correct: [
    { frequency: 660, duration: 0.12, type: 'triangle', gain: 0.05 },
    { frequency: 990, duration: 0.2, delay: 0.08, type: 'triangle', gain: 0.045 },
  ],
  wrong: [
    { frequency: 240, duration: 0.2, type: 'sawtooth', gain: 0.035, slideTo: 150 },
  ],
  goal: [
    { frequency: 523, duration: 0.14, type: 'triangle', gain: 0.05 },
    { frequency: 659, duration: 0.14, delay: 0.09, type: 'triangle', gain: 0.05 },
    { frequency: 784, duration: 0.22, delay: 0.18, type: 'triangle', gain: 0.055 },
    { frequency: 1046, duration: 0.26, delay: 0.27, type: 'sine', gain: 0.045 },
  ],
  save: [
    { frequency: 320, duration: 0.14, type: 'square', gain: 0.025, slideTo: 210 },
    { frequency: 190, duration: 0.18, delay: 0.1, type: 'sine', gain: 0.03 },
  ],
  kick: [
    { frequency: 128, duration: 0.09, type: 'sine', gain: 0.06, slideTo: 64 },
    { frequency: 210, duration: 0.05, type: 'triangle', gain: 0.025 },
  ],
  net: [
    { frequency: 1180, duration: 0.16, type: 'triangle', gain: 0.025, slideTo: 420 },
    { frequency: 760, duration: 0.22, delay: 0.03, type: 'sawtooth', gain: 0.018, slideTo: 240 },
  ],
  win: [
    { frequency: 523, duration: 0.12, type: 'triangle', gain: 0.05 },
    { frequency: 659, duration: 0.12, delay: 0.1, type: 'triangle', gain: 0.05 },
    { frequency: 784, duration: 0.12, delay: 0.2, type: 'triangle', gain: 0.05 },
    { frequency: 1046, duration: 0.34, delay: 0.3, type: 'sine', gain: 0.05 },
  ],
  lose: [
    { frequency: 330, duration: 0.18, type: 'sine', gain: 0.04, slideTo: 262 },
    { frequency: 220, duration: 0.3, delay: 0.14, type: 'sine', gain: 0.04, slideTo: 165 },
  ],
  start: [
    { frequency: 392, duration: 0.12, type: 'triangle', gain: 0.035 },
    { frequency: 523, duration: 0.16, delay: 0.09, type: 'triangle', gain: 0.04 },
  ],
  reward: [
    { frequency: 784, duration: 0.12, type: 'triangle', gain: 0.045 },
    { frequency: 1046, duration: 0.16, delay: 0.09, type: 'triangle', gain: 0.045 },
    { frequency: 1318, duration: 0.22, delay: 0.18, type: 'sine', gain: 0.035 },
  ],
  achievement: [
    { frequency: 660, duration: 0.12, type: 'triangle', gain: 0.045 },
    { frequency: 880, duration: 0.12, delay: 0.1, type: 'triangle', gain: 0.045 },
    { frequency: 1320, duration: 0.26, delay: 0.2, type: 'sine', gain: 0.04 },
  ],
  levelUp: [
    { frequency: 523, duration: 0.12, type: 'triangle', gain: 0.045 },
    { frequency: 659, duration: 0.12, delay: 0.09, type: 'triangle', gain: 0.045 },
    { frequency: 784, duration: 0.12, delay: 0.18, type: 'triangle', gain: 0.045 },
    { frequency: 1046, duration: 0.2, delay: 0.27, type: 'triangle', gain: 0.05 },
    { frequency: 1318, duration: 0.34, delay: 0.42, type: 'sine', gain: 0.04 },
  ],
  record: [
    { frequency: 1046, duration: 0.1, type: 'triangle', gain: 0.04 },
    { frequency: 1318, duration: 0.1, delay: 0.08, type: 'triangle', gain: 0.04 },
    { frequency: 1568, duration: 0.28, delay: 0.16, type: 'sine', gain: 0.04 },
  ],
  packOpen: [
    { frequency: 140, duration: 0.5, type: 'sawtooth', gain: 0.02, slideTo: 420 },
    { frequency: 260, duration: 0.3, delay: 0.1, type: 'sine', gain: 0.025, slideTo: 520 },
  ],
  packRise: [
    { frequency: 196, duration: 1.2, type: 'sine', gain: 0.018, slideTo: 392 },
    { frequency: 294, duration: 1.1, delay: 0.15, type: 'triangle', gain: 0.014, slideTo: 587 },
    { frequency: 392, duration: 0.9, delay: 0.3, type: 'sine', gain: 0.016, slideTo: 784 },
  ],
  cardReveal: [
    { frequency: 523, duration: 0.12, type: 'triangle', gain: 0.045 },
    { frequency: 784, duration: 0.18, delay: 0.08, type: 'triangle', gain: 0.045 },
    { frequency: 1046, duration: 0.26, delay: 0.16, type: 'sine', gain: 0.04 },
  ],
  rareReveal: [
    { frequency: 392, duration: 0.16, type: 'triangle', gain: 0.045 },
    { frequency: 523, duration: 0.16, delay: 0.1, type: 'triangle', gain: 0.045 },
    { frequency: 659, duration: 0.16, delay: 0.2, type: 'triangle', gain: 0.045 },
    { frequency: 784, duration: 0.2, delay: 0.3, type: 'triangle', gain: 0.05 },
    { frequency: 1046, duration: 0.28, delay: 0.42, type: 'sine', gain: 0.05 },
    { frequency: 1318, duration: 0.4, delay: 0.56, type: 'sine', gain: 0.045 },
  ],
  legendaryReveal: [
    { frequency: 130, duration: 0.6, type: 'sawtooth', gain: 0.025, slideTo: 520 },
    { frequency: 392, duration: 0.18, delay: 0.14, type: 'triangle', gain: 0.05 },
    { frequency: 523, duration: 0.18, delay: 0.26, type: 'triangle', gain: 0.05 },
    { frequency: 659, duration: 0.18, delay: 0.38, type: 'triangle', gain: 0.05 },
    { frequency: 784, duration: 0.22, delay: 0.5, type: 'triangle', gain: 0.055 },
    { frequency: 1046, duration: 0.34, delay: 0.64, type: 'sine', gain: 0.055 },
    { frequency: 1318, duration: 0.5, delay: 0.8, type: 'sine', gain: 0.05 },
    { frequency: 1568, duration: 0.6, delay: 1, type: 'sine', gain: 0.04 },
  ],
};

const THROTTLE_MS = 45;
const MAX_ACTIVE_VOICES = 18;

let context: AudioContext | null = null;
let masterGain: GainNode | null = null;
let activeVoices = 0;
const lastPlayed = new Map<SfxKind, number>();

function getContext(): AudioContext | null {
  if (typeof window === 'undefined') {
    return null;
  }
  const Ctor =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext })
      .webkitAudioContext;
  if (!Ctor) {
    return null;
  }
  if (!context) {
    context = new Ctor();
    masterGain = context.createGain();
    masterGain.gain.value = useSoundStore.getState().volume;
    masterGain.connect(context.destination);
  }
  return context;
}

function scheduleTone(ctx: AudioContext, tone: Tone, startAt: number) {
  const oscillator = ctx.createOscillator();
  const gain = ctx.createGain();
  const volume = tone.gain ?? 0.04;
  const begin = startAt + (tone.delay ?? 0);

  oscillator.type = tone.type ?? 'sine';
  oscillator.frequency.setValueAtTime(tone.frequency, begin);
  if (tone.slideTo) {
    oscillator.frequency.exponentialRampToValueAtTime(
      Math.max(40, tone.slideTo),
      begin + tone.duration,
    );
  }

  gain.gain.setValueAtTime(0.0001, begin);
  gain.gain.exponentialRampToValueAtTime(volume, begin + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, begin + tone.duration);

  oscillator.connect(gain).connect(masterGain ?? ctx.destination);
  activeVoices += 1;
  oscillator.onended = () => {
    activeVoices = Math.max(0, activeVoices - 1);
    oscillator.disconnect();
    gain.disconnect();
  };
  oscillator.start(begin);
  oscillator.stop(begin + tone.duration + 0.02);
}

/**
 * Tiny generated SFX layer (no audio assets, no network, no extra
 * dependencies). Every call is a no-op when the user disabled sound, so
 * gameplay never depends on audio availability.
 */
export function playSfx(kind: SfxKind) {
  const { enabled, volume } = useSoundStore.getState();
  if (!enabled || volume <= 0) {
    return;
  }
  const nowMs = Date.now();
  const previous = lastPlayed.get(kind) ?? 0;
  if (nowMs - previous < THROTTLE_MS) {
    return;
  }
  if (activeVoices >= MAX_ACTIVE_VOICES) {
    return;
  }
  const ctx = getContext();
  if (!ctx || !masterGain) {
    return;
  }
  try {
    if (ctx.state === 'suspended') {
      void ctx.resume();
    }
    masterGain.gain.setTargetAtTime(volume, ctx.currentTime, 0.01);
    lastPlayed.set(kind, nowMs);
    const now = ctx.currentTime + 0.01;
    TONES[kind].forEach((tone) => scheduleTone(ctx, tone, now));
  } catch {
    // Autoplay restrictions or closed audio contexts must never break a game.
  }
}

/* ------------------------------------------------------------------ */
/* Stadium ambience: a quiet generated crowd rumble for live matches.  */
/* ------------------------------------------------------------------ */

let ambienceSource: AudioBufferSourceNode | null = null;
let ambienceGain: GainNode | null = null;
let ambienceWanted = false;

function haltAmbience() {
  if (ambienceSource) {
    try {
      ambienceSource.stop();
    } catch {
      // Source may already be stopped.
    }
    ambienceSource.disconnect();
    ambienceSource = null;
  }
  if (ambienceGain) {
    ambienceGain.disconnect();
    ambienceGain = null;
  }
}

function ensureAmbience() {
  const { enabled, volume } = useSoundStore.getState();
  if (!ambienceWanted || !enabled || volume <= 0 || ambienceSource) {
    return;
  }
  const ctx = getContext();
  if (!ctx || !masterGain) {
    return;
  }
  try {
    if (ctx.state === 'suspended') {
      void ctx.resume();
    }
    const seconds = 2;
    const buffer = ctx.createBuffer(
      1,
      Math.floor(ctx.sampleRate * seconds),
      ctx.sampleRate,
    );
    const data = buffer.getChannelData(0);
    let last = 0;
    for (let index = 0; index < data.length; index += 1) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.02 * white) / 1.02;
      data[index] = last * 0.4;
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = 820;
    const gain = ctx.createGain();
    gain.gain.value = 0.05;
    source.connect(filter).connect(gain).connect(masterGain);
    source.start();
    ambienceSource = source;
    ambienceGain = gain;
  } catch {
    // Ambience is decorative; never break gameplay if audio fails.
  }
}

/** Starts the stadium crowd layer after a user has already interacted. */
export function startAmbience(): void {
  ambienceWanted = true;
  ensureAmbience();
}

export function stopAmbience(): void {
  ambienceWanted = false;
  haltAmbience();
}

// Keep the ambience in sync with the persisted sound settings.
useSoundStore.subscribe((state) => {
  if (masterGain) {
    masterGain.gain.value = state.enabled ? state.volume : 0;
  }
  if (!state.enabled || state.volume <= 0) {
    haltAmbience();
  } else {
    ensureAmbience();
  }
});
