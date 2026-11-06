import type { Transition, Variants } from 'framer-motion';

export const DURATION = {
  fast: 0.16,
  base: 0.26,
  slow: 0.52,
  cinematic: 0.9,
} as const;

type Cubic = [number, number, number, number];

export const EASING = {
  out: [0.16, 1, 0.3, 1] as Cubic,
  inOut: [0.65, 0, 0.35, 1] as Cubic,
};

export const SPRING: Transition = { type: 'spring', stiffness: 260, damping: 26 };
export const SOFT_SPRING: Transition = { type: 'spring', stiffness: 170, damping: 22 };

export const fadeIn: Variants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { duration: DURATION.base, ease: EASING.out } },
};

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 18 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: DURATION.slow, ease: EASING.out },
  },
};

export const fadeDown: Variants = {
  hidden: { opacity: 0, y: -14 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: DURATION.slow, ease: EASING.out },
  },
};

export const scaleIn: Variants = {
  hidden: { opacity: 0, scale: 0.92 },
  show: {
    opacity: 1,
    scale: 1,
    transition: { duration: DURATION.slow, ease: EASING.out },
  },
};

export const cinematicReveal: Variants = {
  hidden: { opacity: 0, y: 26, scale: 1.02, filter: 'blur(10px)' },
  show: {
    opacity: 1,
    y: 0,
    scale: 1,
    filter: 'blur(0px)',
    transition: { duration: DURATION.cinematic, ease: EASING.out },
  },
};

export const staggerContainer = (stagger = 0.06, delay = 0): Variants => ({
  hidden: {},
  show: {
    transition: { staggerChildren: stagger, delayChildren: delay },
  },
});

export const cardHover: Variants = {
  rest: { y: 0, scale: 1 },
  hover: { y: -6, scale: 1.015, transition: SPRING },
};

export const cardReveal: Variants = {
  hidden: { opacity: 0, y: 34, rotateY: 70, scale: 0.9 },
  show: {
    opacity: 1,
    y: 0,
    rotateY: 0,
    scale: 1,
    transition: { type: 'spring', stiffness: 190, damping: 20 },
  },
};

export const packBurst: Variants = {
  hidden: { opacity: 0, scale: 0.4 },
  show: {
    opacity: 1,
    scale: 1,
    transition: { duration: 0.5, ease: EASING.out },
  },
  exit: { opacity: 0, scale: 1.35, transition: { duration: 0.4 } },
};

export function reduced(variants: Variants, reduceMotion: boolean | null): Variants {
  if (!reduceMotion) {
    return variants;
  }
  return {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { duration: 0.01 } },
    exit: { opacity: 0, transition: { duration: 0.01 } },
  };
}
