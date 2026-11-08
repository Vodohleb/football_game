import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { Loader2 } from 'lucide-react';

import { playSfx } from '@/services/soundService';
import { cn } from '@/utils/cn';

export type ButtonVariant =
  | 'primary'
  | 'secondary'
  | 'ghost'
  | 'danger'
  | 'gold'
  | 'outline';
export type ButtonSize = 'sm' | 'md' | 'lg' | 'icon';

const VARIANTS: Record<ButtonVariant, string> = {
  primary:
    'bg-accent-primary text-text-inverse hover:bg-[#d9ff6b] active:bg-accent-secondary shadow-lg shadow-accent-primary/25',
  secondary:
    'bg-bg-elevated text-text-primary border border-border-strong hover:border-[#5a718c] hover:bg-bg-hover',
  ghost:
    'bg-transparent text-text-secondary hover:bg-white/[0.06] hover:text-white',
  danger:
    'bg-red text-[#2a0508] hover:bg-[#ff8b95] shadow-lg shadow-red/25',
  gold: 'bg-gold text-[#241a00] hover:bg-[#ffdd8a] shadow-lg shadow-gold/25',
  outline:
    'bg-transparent border border-accent-primary/60 text-accent-primary hover:bg-accent-primary/10 hover:border-accent-primary',
};

const SIZES: Record<ButtonSize, string> = {
  sm: 'h-9 px-3 text-sm gap-1.5',
  md: 'h-11 px-4 text-sm gap-2',
  lg: 'h-12 px-6 text-base gap-2.5',
  icon: 'h-10 w-10 justify-center',
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  fullWidth?: boolean;
  sound?: boolean;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  leftIcon,
  rightIcon,
  fullWidth = false,
  sound = true,
  className,
  children,
  disabled,
  type = 'button',
  onClick,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        'inline-flex items-center rounded-xl font-semibold transition-all duration-200',
        'transform-gpu active:scale-[0.97] active:duration-100',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-primary/60 focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary',
        'disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100',
        VARIANTS[variant],
        SIZES[size],
        fullWidth && 'w-full',
        className,
      )}
      disabled={disabled || loading}
      onClick={(event) => {
        if (sound && !disabled && !loading) {
          playSfx('click');
        }
        onClick?.(event);
      }}
      {...rest}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : leftIcon}
      {children}
      {!loading && rightIcon}
    </button>
  );
}
