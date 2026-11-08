import { AlertCircle, CheckCircle2, Info, TriangleAlert, X } from 'lucide-react';
import type { ReactNode } from 'react';

import { cn } from '@/utils/cn';

export type NotificationKind = 'info' | 'success' | 'warning' | 'error';

const ICONS = {
  info: Info,
  success: CheckCircle2,
  warning: TriangleAlert,
  error: AlertCircle,
} as const;

const STYLES: Record<NotificationKind, string> = {
  info: 'border-blue/35 bg-blue/10 text-blue',
  success: 'border-accent-primary/35 bg-accent-primary/10 text-accent-primary',
  warning: 'border-gold/35 bg-gold/10 text-gold',
  error: 'border-red/35 bg-red/10 text-red',
};

interface NotificationProps {
  kind?: NotificationKind;
  title: string;
  children?: ReactNode;
  onClose?: () => void;
  className?: string;
}

export function Notification({
  kind = 'info',
  title,
  children,
  onClose,
  className,
}: NotificationProps) {
  const Icon = ICONS[kind];

  return (
    <div
      role="status"
      className={cn(
        'flex items-start gap-3 rounded-2xl border px-4 py-3 text-sm',
        STYLES[kind],
        className,
      )}
    >
      <Icon className="mt-0.5 h-4.5 w-4.5 shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="font-semibold text-text-primary">{title}</p>
        {children && (
          <div className="mt-0.5 text-xs text-text-secondary">{children}</div>
        )}
      </div>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          aria-label="Закрыть уведомление"
          className="rounded-md p-1 text-text-muted transition-colors hover:bg-white/5 hover:text-text-primary"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
