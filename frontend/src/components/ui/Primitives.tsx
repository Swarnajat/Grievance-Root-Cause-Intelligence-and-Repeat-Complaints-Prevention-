import React, { useEffect } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  HelpCircle,
  Info,
  ShieldAlert,
  Sparkles,
  X,
  XCircle,
} from 'lucide-react';
import { cn } from '../../lib/utils';

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className }) => (
  <div
    className={cn(
      'rounded-xl border border-slate-200 bg-white p-5 shadow-sm',
      className
    )}
  >
    {children}
  </div>
);

export const SectionHeader: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
    <div>
      <h1 className="text-xl font-bold tracking-tight text-navy-900 sm:text-2xl">
        {title}
      </h1>
      {subtitle && <p className="mt-1 text-sm text-slate-600">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const ProvenanceBadge: React.FC<{
  kind: 'demo' | 'ai' | 'verified' | 'pending' | 'rejected';
  label?: string;
}> = ({ kind, label }) => {
  const config = {
    demo: {
      text: label || 'DEMO DATA',
      cls: 'border-amber-300 bg-amber-50 text-amber-900',
      Icon: Info,
    },
    ai: {
      text: label || 'AI-generated hypothesis',
      cls: 'border-sky-300 bg-sky-50 text-sky-900',
      Icon: Sparkles,
    },
    pending: {
      text: label || 'Pending departmental verification',
      cls: 'border-saffron-500/40 bg-saffron-50 text-saffron-700',
      Icon: Clock,
    },
    verified: {
      text: label || 'Verified by authorised officer',
      cls: 'border-emerald-300 bg-govgreen-50 text-govgreen-700',
      Icon: CheckCircle2,
    },
    rejected: {
      text: label || 'Rejected after review',
      cls: 'border-rose-300 bg-rose-50 text-rose-900',
      Icon: XCircle,
    },
  }[kind];

  const Icon = config.Icon;
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        config.cls
      )}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{config.text}</span>
    </span>
  );
};

export const StatusBadge: React.FC<{
  status: string;
}> = ({ status }) => {
  const normalized = status.toLowerCase();
  const styles: Record<string, { cls: string; Icon: React.ComponentType<{ className?: string }> }> = {
    open: { cls: 'border-amber-300 bg-amber-50 text-amber-900', Icon: AlertCircle },
    in_progress: { cls: 'border-sky-300 bg-sky-50 text-sky-900', Icon: Clock },
    resolved: { cls: 'border-emerald-300 bg-emerald-50 text-emerald-900', Icon: CheckCircle2 },
    completed: { cls: 'border-emerald-300 bg-emerald-50 text-emerald-900', Icon: CheckCircle2 },
    closed: { cls: 'border-slate-300 bg-slate-100 text-slate-800', Icon: CheckCircle2 },
    reopened: { cls: 'border-rose-300 bg-rose-50 text-rose-900', Icon: ShieldAlert },
    recommended: { cls: 'border-indigo-300 bg-indigo-50 text-indigo-900', Icon: Sparkles },
    accepted: { cls: 'border-teal-300 bg-tealaccent-50 text-tealaccent-700', Icon: CheckCircle2 },
    rejected: { cls: 'border-rose-300 bg-rose-50 text-rose-900', Icon: XCircle },
    critical: { cls: 'border-rose-400 bg-rose-100 text-rose-950', Icon: ShieldAlert },
    high: { cls: 'border-saffron-500/40 bg-saffron-100 text-saffron-700', Icon: AlertCircle },
    medium: { cls: 'border-sky-300 bg-sky-50 text-sky-900', Icon: Info },
    low: { cls: 'border-slate-300 bg-slate-100 text-slate-800', Icon: HelpCircle },
  };
  const match = styles[normalized] || {
    cls: 'border-slate-300 bg-slate-100 text-slate-800',
    Icon: Info,
  };
  const Icon = match.Icon;
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium capitalize',
        match.cls
      )}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{status.replace(/_/g, ' ')}</span>
    </span>
  );
};

export const LoadingSkeleton: React.FC<{ rows?: number }> = ({ rows = 4 }) => (
  <div className="space-y-3" aria-busy="true" aria-label="Loading analytical data">
    {Array.from({ length: rows }).map((_, i) => (
      <div
        key={i}
        className="h-16 animate-pulse rounded-xl border border-slate-200 bg-slate-100"
      />
    ))}
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string }> = ({
  title,
  description,
}) => (
  <Card className="py-10 text-center">
    <Info className="mx-auto h-8 w-8 text-slate-400" aria-hidden="true" />
    <h2 className="mt-3 text-base font-semibold text-navy-900">{title}</h2>
    <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">{description}</p>
  </Card>
);

export const ErrorState: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => (
  <Card className="border-rose-200 bg-rose-50/70">
    <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
        <div>
          <h2 className="text-sm font-semibold text-rose-950">Unable to load analytical view</h2>
          <p className="text-sm text-rose-800">{message}</p>
        </div>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-lg border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold text-rose-900 hover:bg-rose-100"
        >
          Retry
        </button>
      )}
    </div>
  </Card>
);

export const ModalDialog: React.FC<{
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}> = ({ open, title, onClose, children }) => {
  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
    >
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between border-b border-slate-200 pb-3">
          <h2 id="modal-title" className="text-lg font-bold text-navy-900">
            {title}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
};
