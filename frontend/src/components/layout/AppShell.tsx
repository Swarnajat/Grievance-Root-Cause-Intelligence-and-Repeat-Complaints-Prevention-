import React, { useState } from 'react';
import {
  Activity,
  BarChart3,
  Bell,
  ChevronRight,
  Compass,
  Database,
  FileSearch,
  Globe,
  Layers,
  LogOut,
  MapPin,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Repeat,
  Search,
  ShieldCheck,
  TrendingDown,
  Wrench,
  X,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { useFilters, type PageKey } from '../../context/FilterContext';
import { cn } from '../../lib/utils';

interface NavItem {
  key: PageKey;
  labelKey: string;
  Icon: React.ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { key: 'dashboard', labelKey: 'navDashboard', Icon: BarChart3 },
  { key: 'explorer', labelKey: 'navExplorer', Icon: FileSearch },
  { key: 'root-cause', labelKey: 'navRootCause', Icon: Layers },
  { key: 'repeat', labelKey: 'navRepeat', Icon: Repeat },
  { key: 'geo', labelKey: 'navGeo', Icon: MapPin },
  { key: 'interventions', labelKey: 'navInterventions', Icon: Wrench },
  { key: 'impact', labelKey: 'navImpact', Icon: TrendingDown },
  { key: 'workspace', labelKey: 'navWorkspace', Icon: ShieldCheck },
  { key: 'governance', labelKey: 'navGovernance', Icon: Database },
];

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const {
    activePage,
    setActivePage,
    departmentId,
    setDepartmentId,
    districtId,
    setDistrictId,
    dateRangeDays,
    setDateRangeDays,
    globalSearch,
    setGlobalSearch,
    locale,
    setLocale,
    t,
  } = useFilters();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);

  const { data: refData } = useQuery({
    queryKey: ['reference-data'],
    queryFn: () => apiClient.referenceData(),
    staleTime: 5 * 60 * 1000,
  });

  const { data: clusters } = useQuery({
    queryKey: ['clusters-alerts', departmentId, districtId],
    queryFn: () =>
      apiClient.clusters({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
      }),
  });

  const emergingAlerts = (clusters || []).filter((c) => c.is_emerging_alert);
  const activeNav = NAV_ITEMS.find((n) => n.key === activePage) || NAV_ITEMS[0];

  const handleGlobalSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setActivePage('explorer');
  };

  const isDeptLocked = user?.role === 'department_officer' && Boolean(user.department_id);
  const isDistLocked = user?.role === 'district_officer' && Boolean(user.district_id);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-navy-900 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>

      {/* Permanent DEMO DATA Banner */}
      <div
        role="region"
        aria-label="Demonstration data disclosure"
        className="no-print border-b border-saffron-500/30 bg-saffron-50 px-4 py-1.5 text-center text-xs font-medium text-saffron-700"
      >
        <span className="mr-2 inline-block rounded bg-saffron-600 px-1.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-white">
          DEMO DATA
        </span>
        {t('demoBanner')}
      </div>

      <div className="flex min-h-[calc(100vh-34px)]">
        {/* Desktop Collapsible Sidebar */}
        <aside
          aria-label="Primary Navigation"
          className={cn(
            'no-print hidden border-r border-slate-200 bg-navy-900 text-slate-100 transition-all duration-200 lg:flex lg:flex-col',
            collapsed ? 'w-20' : 'w-64'
          )}
        >
          <div className="flex items-center justify-between border-b border-navy-800 px-4 py-4">
            {!collapsed && (
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <Compass className="h-5 w-5 shrink-0 text-saffron-500" aria-hidden="true" />
                  <span className="truncate text-sm font-bold tracking-wide text-white">
                    {t('appName')}
                  </span>
                </div>
                <p className="mt-0.5 truncate text-[11px] text-slate-300">
                  {t('appSubtitle')}
                </p>
              </div>
            )}
            <button
              type="button"
              onClick={() => setCollapsed((v) => !v)}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              className="rounded-lg p-1.5 text-slate-300 hover:bg-navy-800 hover:text-white"
            >
              {collapsed ? (
                <PanelLeftOpen className="h-4 w-4" />
              ) : (
                <PanelLeftClose className="h-4 w-4" />
              )}
            </button>
          </div>

          <nav className="flex-1 space-y-1 p-3">
            {NAV_ITEMS.map(({ key, labelKey, Icon }) => {
              const active = activePage === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setActivePage(key)}
                  aria-current={active ? 'page' : undefined}
                  title={collapsed ? t(labelKey) : undefined}
                  className={cn(
                    'flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-colors',
                    active
                      ? 'bg-navy-800 text-white shadow-sm ring-1 ring-saffron-500/40'
                      : 'text-slate-300 hover:bg-navy-800/60 hover:text-white'
                  )}
                >
                  <Icon
                    className={cn(
                      'h-4 w-4 shrink-0',
                      active ? 'text-saffron-500' : 'text-slate-400'
                    )}
                    aria-hidden="true"
                  />
                  {!collapsed && <span className="truncate">{t(labelKey)}</span>}
                </button>
              );
            })}
          </nav>

          <div className="border-t border-navy-800 p-3 text-xs text-slate-300">
            {!collapsed && (
              <div className="mb-2 rounded-lg bg-navy-950/60 p-2.5">
                <p className="font-semibold text-white">{user?.full_name}</p>
                <p className="text-[11px] text-saffron-100">{user?.role_display_name}</p>
                {(user?.department_name || user?.district_name) && (
                  <p className="mt-1 text-[11px] text-slate-400">
                    Scope: {user.department_name || user.district_name}
                  </p>
                )}
              </div>
            )}
            <button
              type="button"
              onClick={logout}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-navy-700 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-navy-800"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              {!collapsed && <span>{t('signOut')}</span>}
            </button>
          </div>
        </aside>

        {/* Mobile Slide-Over Navigation */}
        {mobileMenuOpen && (
          <div className="no-print fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
            <div
              className="fixed inset-0 bg-slate-900/50"
              onClick={() => setMobileMenuOpen(false)}
            />
            <aside className="relative z-10 flex w-72 flex-col bg-navy-900 p-4 text-white">
              <div className="mb-4 flex items-center justify-between border-b border-navy-800 pb-3">
                <span className="font-bold">{t('appName')}</span>
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  aria-label="Close navigation menu"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="flex-1 space-y-1">
                {NAV_ITEMS.map(({ key, labelKey, Icon }) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => {
                      setActivePage(key);
                      setMobileMenuOpen(false);
                    }}
                    className={cn(
                      'flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium',
                      activePage === key ? 'bg-navy-800 text-white' : 'text-slate-300'
                    )}
                  >
                    <Icon className="h-4 w-4" aria-hidden="true" />
                    <span>{t(labelKey)}</span>
                  </button>
                ))}
              </nav>
              <button
                type="button"
                onClick={logout}
                className="mt-4 flex items-center justify-center gap-2 rounded-lg border border-navy-700 px-3 py-2 text-xs font-semibold"
              >
                <LogOut className="h-4 w-4" />
                <span>{t('signOut')}</span>
              </button>
            </aside>
          </div>
        )}

        {/* Main Workspace */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Top Bar */}
          <header className="no-print sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(true)}
                  aria-label="Open navigation menu"
                  className="rounded-lg border border-slate-200 p-2 text-slate-700 lg:hidden"
                >
                  <Menu className="h-4 w-4" />
                </button>
                <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs sm:text-sm">
                  <span className="font-semibold text-navy-900">CM Helpline 181 Overlay</span>
                  <ChevronRight className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                  <span className="font-medium text-tealaccent-700">{t(activeNav.labelKey)}</span>
                </nav>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <form onSubmit={handleGlobalSearchSubmit} className="relative hidden md:block">
                  <Search
                    className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400"
                    aria-hidden="true"
                  />
                  <input
                    type="search"
                    value={globalSearch}
                    onChange={(e) => setGlobalSearch(e.target.value)}
                    placeholder={t('searchPlaceholder')}
                    aria-label="Global grievance search"
                    className="w-64 rounded-lg border border-slate-300 bg-slate-50 py-1.5 pl-8 pr-3 text-xs text-slate-900 placeholder:text-slate-500 focus:border-navy-800 focus:bg-white"
                  />
                </form>

                {/* Language Switcher */}
                <button
                  type="button"
                  onClick={() => setLocale(locale === 'en' ? 'hi' : 'en')}
                  aria-label="Switch interface language between English and Hindi"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                >
                  <Globe className="h-3.5 w-3.5 text-tealaccent-700" aria-hidden="true" />
                  <span>{locale === 'en' ? 'हिन्दी' : 'English'}</span>
                </button>

                {/* Notification Centre */}
                <div className="relative">
                  <button
                    type="button"
                    onClick={() => setAlertsOpen((o) => !o)}
                    aria-label="Emerging alerts notification centre"
                    aria-expanded={alertsOpen}
                    className="relative rounded-lg border border-slate-300 bg-white p-1.5 text-slate-700 hover:bg-slate-50"
                  >
                    <Bell className="h-4 w-4" />
                    {emergingAlerts.length > 0 && (
                      <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-saffron-600 text-[10px] font-bold text-white">
                        {emergingAlerts.length}
                      </span>
                    )}
                  </button>
                  {alertsOpen && (
                    <div
                      role="region"
                      aria-label="Emerging alerts list"
                      className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 bg-white p-3 shadow-xl"
                    >
                      <div className="mb-2 flex items-center justify-between">
                        <span className="text-xs font-bold uppercase tracking-wide text-navy-900">
                          {t('notifications')}
                        </span>
                        <button
                          type="button"
                          onClick={() => setAlertsOpen(false)}
                          className="text-xs text-slate-500 hover:text-slate-900"
                        >
                          Close
                        </button>
                      </div>
                      <ul className="space-y-2">
                        {emergingAlerts.map((a) => (
                          <li key={a.id}>
                            <button
                              type="button"
                              onClick={() => {
                                setActivePage('root-cause');
                                setAlertsOpen(false);
                              }}
                              className="w-full rounded-lg border border-amber-200 bg-amber-50/70 p-2 text-left text-xs hover:bg-amber-100/70"
                            >
                              <p className="font-semibold text-navy-900">{a.cluster_code}</p>
                              <p className="mt-0.5 line-clamp-2 text-slate-700">{a.title_en}</p>
                            </button>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Global Analytical Scope Filters */}
            <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 bg-slate-50/80 px-4 py-2 sm:px-6">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                <Activity className="h-3.5 w-3.5 text-tealaccent-700" aria-hidden="true" />
                <span>Scope Filters:</span>
              </div>
              <select
                aria-label="Filter by Department"
                disabled={isDeptLocked}
                value={isDeptLocked ? user?.department_id || '' : departmentId}
                onChange={(e) => setDepartmentId(e.target.value)}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-800 disabled:bg-slate-100"
              >
                <option value="">{t('allDepartments')}</option>
                {(refData?.departments || []).map((d) => (
                  <option key={d.id} value={d.id}>
                    {locale === 'hi' ? d.name_hi : d.name_en}
                  </option>
                ))}
              </select>

              <select
                aria-label="Filter by District"
                disabled={isDistLocked}
                value={isDistLocked ? user?.district_id || '' : districtId}
                onChange={(e) => setDistrictId(e.target.value)}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-800 disabled:bg-slate-100"
              >
                <option value="">{t('allDistricts')}</option>
                {(refData?.districts || []).map((d) => (
                  <option key={d.id} value={d.id}>
                    {locale === 'hi' ? d.name_hi : d.name_en}
                  </option>
                ))}
              </select>

              <select
                aria-label="Filter by Date Range"
                value={dateRangeDays}
                onChange={(e) => setDateRangeDays(e.target.value)}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-800"
              >
                <option value="30">Last 30 Days</option>
                <option value="60">Last 60 Days</option>
                <option value="90">Last 90 Days</option>
                <option value="all">All Seeded Periods</option>
              </select>
            </div>
          </header>

          <main id="main-content" className="flex-1 p-4 sm:p-6">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
};
