import { forwardRef, type InputHTMLAttributes, type ReactNode } from 'react';

import { cn } from '@/utils/cn';

type InputSize = 'md' | 'lg';

const INPUT_SIZES: Record<
  InputSize,
  { input: string; left: string; right: string; iconLeft: string; iconRight: string }
> = {
  md: {
    input: 'h-11 px-3.5 text-sm',
    left: 'pl-10',
    right: 'pr-11',
    iconLeft: 'left-3',
    iconRight: 'right-2',
  },
  lg: {
    input: 'h-12 px-4 text-base',
    left: 'pl-12',
    right: 'pr-12',
    iconLeft: 'left-4',
    iconRight: 'right-2.5',
  },
};

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
  fieldSize?: InputSize;
  leftIcon?: ReactNode;
  rightElement?: ReactNode;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  function Input(
    {
      label,
      error,
      hint,
      fieldSize = 'md',
      leftIcon,
      rightElement,
      className,
      id,
      ...rest
    },
    ref,
  ) {
    const inputId = id ?? rest.name ?? label;
    const sizing = INPUT_SIZES[fieldSize];
    return (
      <label className="block w-full" htmlFor={inputId}>
        {label && (
          <span className="mb-1.5 block text-sm font-medium text-text-secondary">
            {label}
          </span>
        )}
        <span className="relative block">
          {leftIcon && (
            <span
              className={cn(
                'pointer-events-none absolute top-1/2 -translate-y-1/2 text-text-muted',
                sizing.iconLeft,
              )}
            >
              {leftIcon}
            </span>
          )}
          <input
            id={inputId}
            ref={ref}
            className={cn(
              'w-full rounded-xl border border-border-strong bg-bg-secondary text-text-primary placeholder:text-text-muted',
              sizing.input,
              'transition-colors outline-none focus:border-accent-primary/70 focus:ring-2 focus:ring-accent-primary/15',
              'disabled:cursor-not-allowed disabled:opacity-60',
              Boolean(leftIcon) && sizing.left,
              Boolean(rightElement) && sizing.right,
              error && 'border-red/70 focus:border-red focus:ring-red/15',
              className,
            )}
            {...rest}
          />
          {rightElement && (
            <span
              className={cn(
                'absolute top-1/2 -translate-y-1/2',
                sizing.iconRight,
              )}
            >
              {rightElement}
            </span>
          )}
        </span>
        {error ? (
          <span className="mt-1.5 block text-xs text-red">{error}</span>
        ) : hint ? (
          <span className="mt-1.5 block text-xs text-text-muted">{hint}</span>
        ) : null}
      </label>
    );
  },
);

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  options: { value: string; label: string }[];
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  function Select({ label, error, options, className, id, ...rest }, ref) {
    const selectId = id ?? rest.name ?? label;
    return (
      <label className="block w-full" htmlFor={selectId}>
        {label && (
          <span className="mb-1.5 block text-sm font-medium text-text-secondary">
            {label}
          </span>
        )}
        <select
          id={selectId}
          ref={ref}
          className={cn(
            'h-11 w-full appearance-none rounded-xl border border-border-strong bg-bg-secondary px-3.5 text-sm text-text-primary',
            'outline-none transition-colors focus:border-accent-primary/70 focus:ring-2 focus:ring-accent-primary/15',
            error && 'border-red/70',
            className,
          )}
          {...rest}
        >
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {error && <span className="mt-1.5 block text-xs text-red">{error}</span>}
      </label>
    );
  },
);
