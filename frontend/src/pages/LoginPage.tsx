import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Compass, Globe, Lock, ShieldCheck, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { ApiError } from '../lib/api';

const loginSchema = z.object({
  username: z.string().min(3, 'Username must be at least 3 characters'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { locale, setLocale, t } = useFilters();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { username: '', password: '' },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await login(values.username, values.password);
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.message);
      } else {
        setServerError('Unable to reach JAN-DRISHTI AI backend service.');
      }
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <div className="border-b border-saffron-500/30 bg-saffron-50 px-4 py-2 text-center text-xs font-medium text-saffron-700">
        <span className="mr-2 rounded bg-saffron-600 px-1.5 py-0.5 text-[11px] font-bold text-white">
          DEMO ENVIRONMENT
        </span>
        {t('demoBanner')}
      </div>

      <div className="flex flex-1 items-center justify-center px-4 py-10">
        <div className="grid w-full max-w-4xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-lg md:grid-cols-5">
          {/* Left Identity Panel */}
          <div className="flex flex-col justify-between bg-navy-900 p-8 text-white md:col-span-2">
            <div>
              <div className="flex items-center gap-2.5">
                <Compass className="h-7 w-7 text-saffron-500" aria-hidden="true" />
                <span className="text-lg font-bold tracking-wide">{t('appName')}</span>
              </div>
              <p className="mt-2 text-xs font-medium text-slate-300">
                {t('appSubtitle')}
              </p>
              <div className="my-5 h-0.5 w-12 bg-saffron-500" />
              <h1 className="text-xl font-bold leading-snug">{t('appTagline')}</h1>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">
                An analytical intelligence layer over CM Helpline 181 enabling departments
                to detect recurring grievance clusters, verify root causes, and track
                preventive governance impact.
              </p>
            </div>

            <div className="mt-8 rounded-xl border border-navy-700 bg-navy-950/60 p-3.5 text-xs text-slate-200">
              <div className="flex items-start gap-2">
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-tealaccent-600" aria-hidden="true" />
                <span>{t('guardrailNotice')}</span>
              </div>
            </div>
          </div>

          {/* Right Form Panel */}
          <div className="p-8 md:col-span-3">
            <div className="mb-6 flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-navy-900">{t('loginHeading')}</h2>
                <p className="mt-1 text-xs text-slate-600">{t('loginSubheading')}</p>
              </div>
              <button
                type="button"
                onClick={() => setLocale(locale === 'en' ? 'hi' : 'en')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
              >
                <Globe className="h-3.5 w-3.5 text-tealaccent-700" aria-hidden="true" />
                <span>{locale === 'en' ? 'हिन्दी' : 'English'}</span>
              </button>
            </div>

            {serverError && (
              <div
                role="alert"
                className="mb-4 rounded-lg border border-rose-300 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-900"
              >
                {serverError}
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <div>
                <label
                  htmlFor="username"
                  className="mb-1.5 block text-sm font-semibold text-slate-800"
                >
                  {t('usernameLabel')}
                </label>
                <div className="relative">
                  <User
                    className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                    aria-hidden="true"
                  />
                  <input
                    id="username"
                    type="text"
                    autoComplete="username"
                    {...register('username')}
                    placeholder="e.g. state.admin, phe.officer, sehore.collector"
                    className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-navy-800"
                  />
                </div>
                {errors.username && (
                  <p role="alert" className="mt-1 text-xs text-rose-700">
                    {errors.username.message}
                  </p>
                )}
              </div>

              <div>
                <label
                  htmlFor="password"
                  className="mb-1.5 block text-sm font-semibold text-slate-800"
                >
                  {t('passwordLabel')}
                </label>
                <div className="relative">
                  <Lock
                    className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                    aria-hidden="true"
                  />
                  <input
                    id="password"
                    type="password"
                    autoComplete="current-password"
                    {...register('password')}
                    placeholder="Enter assigned credential"
                    className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-navy-800"
                  />
                </div>
                {errors.password && (
                  <p role="alert" className="mt-1 text-xs text-rose-700">
                    {errors.password.message}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full rounded-lg bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-navy-800 disabled:opacity-60"
              >
                {isSubmitting ? 'Authenticating...' : t('signInButton')}
              </button>
            </form>

            <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
              <p className="font-semibold text-navy-900">Seeded RBAC Demo Accounts</p>
              <p className="mt-1">
                Available usernames: <code>state.admin</code>, <code>phe.officer</code>,{' '}
                <code>sehore.collector</code>, <code>data.analyst</code>,{' '}
                <code>state.auditor</code>. Refer to <code>README.md</code> or your local
                administrator for the configured demonstration passphrase.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
