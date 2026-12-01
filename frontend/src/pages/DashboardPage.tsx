import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, ArrowRight, HelpCircle, ShieldCheck } from 'lucide-react';
import { apiClient } from '../lib/api';
import { useFilters } from '../context/FilterContext';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  ProvenanceBadge,
  SectionHeader,
} from '../components/ui/Primitives';

export const DashboardPage: React.FC = () => {
  const { departmentId, districtId, dateParams, setActivePage } = useFilters();
  const [openDefKey, setOpenDefKey] = useState<string | null>(null);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['dashboard-overview', departmentId, districtId, dateParams],
    queryFn: () =>
      apiClient.dashboardOverview({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
        ...dateParams,
      }),
  });

  if (isLoading) return <LoadingSkeleton rows={6} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : 'Failed to load executive overview'}
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Executive Intelligence Dashboard"
        subtitle="Systemic repeat-complaint signals, root-cause clusters, and preventive action performance across Madhya Pradesh (CM Helpline 181 analytical overlay)."
        actions={<ProvenanceBadge kind="demo" />}
      />

      {/* Explicit Provenance Banner */}
      <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-700 shadow-sm">
        <strong className="text-navy-900">Analytical Provenance:</strong>{' '}
        {data.provenance_notice}
      </div>

      {/* 8 Meaningful KPIs with explicit definitions */}
      <section aria-label="Key Performance Indicators">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {data.kpis.map((kpi) => {
            const expanded = openDefKey === kpi.key;
            return (
              <Card key={kpi.key} className="flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                      {kpi.label}
                    </p>
                    <button
                      type="button"
                      onClick={() => setOpenDefKey(expanded ? null : kpi.key)}
                      aria-expanded={expanded}
                      aria-label={`Calculation definition for ${kpi.label}`}
                      className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-navy-900"
                    >
                      <HelpCircle className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="mt-2 flex items-baseline gap-1.5">
                    <span className="text-2xl font-bold text-navy-900">
                      {kpi.value}
                      {kpi.unit === '%' ? '%' : ''}
                    </span>
                    {kpi.unit !== '%' && (
                      <span className="text-xs font-medium text-slate-500">{kpi.unit}</span>
                    )}
                  </div>
                </div>
                {expanded ? (
                  <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs text-slate-700">
                    <p className="font-semibold text-navy-900">Definition:</p>
                    <p>{kpi.definition}</p>
                    <p className="mt-1 font-semibold text-navy-900">Formula:</p>
                    <code className="block break-words text-[11px] text-tealaccent-700">
                      {kpi.calculation_method}
                    </code>
                  </div>
                ) : (
                  <p className="mt-2 truncate text-[11px] text-slate-500">{kpi.definition}</p>
                )}
              </Card>
            );
          })}
        </div>
      </section>

      {/* Grievance Trend + Department Distribution */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-navy-900">
                Weekly Grievance & Repeat Recurrence Trend
              </h2>
              <p className="text-xs text-slate-600">
                Total analysed tickets vs repeat/duplicate submissions by ISO week
              </p>
            </div>
            <ProvenanceBadge kind="demo" />
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11, fill: '#475569' }} />
                <YAxis tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="total_grievances"
                  name="Total Grievances"
                  stroke="#0F2942"
                  fill="#E8EFF6"
                  strokeWidth={2}
                />
                <Area
                  type="monotone"
                  dataKey="repeat_grievances"
                  name="Repeat / Reopened"
                  stroke="#D97706"
                  fill="#FEF3C7"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <p className="sr-only">
            Screen-reader summary: {data.trends.length} weekly intervals plotted showing total and repeat grievances.
          </p>
        </Card>

        <Card>
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-navy-900">
                Department-Wise Grievance & Repeat Volume
              </h2>
              <p className="text-xs text-slate-600">
                Comparing total volume against repeat recurrence across line departments
              </p>
            </div>
            <ProvenanceBadge kind="demo" />
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.department_distribution} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#475569' }} />
                <YAxis
                  type="category"
                  dataKey="department_code"
                  width={75}
                  tick={{ fontSize: 11, fill: '#0F2942' }}
                />
                <Tooltip />
                <Bar dataKey="total_count" name="Total" fill="#0F2942" radius={[0, 4, 4, 0]} />
                <Bar dataKey="repeat_count" name="Repeat" fill="#D97706" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* District Concentration + Preventive Action Performance */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">
              District-Wise Issue Concentration
            </h2>
            <button
              type="button"
              onClick={() => setActivePage('geo')}
              className="inline-flex items-center gap-1 text-xs font-semibold text-tealaccent-700 hover:underline"
            >
              <span>Open Geospatial Map</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs sm:text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="py-2 pr-3">District</th>
                  <th className="py-2 pr-3">Division</th>
                  <th className="py-2 pr-3">Total</th>
                  <th className="py-2 pr-3">Repeats</th>
                  <th className="py-2 pr-3">Repeat Rate</th>
                  <th className="py-2">Active Clusters</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.district_concentration.map((d) => (
                  <tr key={d.district_id} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-3 font-semibold text-navy-900">{d.district_name}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{d.division}</td>
                    <td className="py-2.5 pr-3">{d.total_count}</td>
                    <td className="py-2.5 pr-3 font-medium text-saffron-700">{d.repeat_count}</td>
                    <td className="py-2.5 pr-3">{d.repeat_rate_pct}%</td>
                    <td className="py-2.5 font-semibold text-tealaccent-700">{d.open_clusters}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="flex flex-col justify-between">
          <div>
            <h2 className="text-base font-bold text-navy-900">
              Preventive Action Performance
            </h2>
            <p className="mt-1 text-xs text-slate-600">
              Execution status of verified preventive interventions
            </p>
            <dl className="mt-4 space-y-3 text-sm">
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <dt className="text-slate-600">Initiated Actions</dt>
                <dd className="font-bold text-navy-900">
                  {data.intervention_performance.initiated}
                </dd>
              </div>
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <dt className="text-slate-600">In Progress</dt>
                <dd className="font-bold text-sky-800">
                  {data.intervention_performance.in_progress}
                </dd>
              </div>
              <div className="flex items-center justify-between rounded-lg bg-govgreen-50 px-3 py-2">
                <dt className="text-govgreen-700">Completed & Verified</dt>
                <dd className="font-bold text-govgreen-700">
                  {data.intervention_performance.completed} (
                  {data.intervention_performance.completion_rate_pct}%)
                </dd>
              </div>
              <div className="flex items-center justify-between rounded-lg bg-tealaccent-50 px-3 py-2">
                <dt className="text-tealaccent-700">Avg. Repeat Change</dt>
                <dd className="font-bold text-tealaccent-700">
                  {data.intervention_performance.avg_repeat_change_pct ?? 0}%
                </dd>
              </div>
            </dl>
          </div>
          <button
            type="button"
            onClick={() => setActivePage('impact')}
            className="mt-4 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-navy-900/20 bg-navy-50 px-3 py-2 text-xs font-semibold text-navy-900 hover:bg-navy-100"
          >
            <ShieldCheck className="h-4 w-4 text-tealaccent-700" />
            <span>Inspect Before/After Impact Tracker</span>
          </button>
        </Card>
      </div>

      {/* Top Recurring Problems + Emerging Issue Alerts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-bold text-navy-900">
              Top Recurring Service-Delivery Clusters
            </h2>
            <button
              type="button"
              onClick={() => setActivePage('root-cause')}
              className="text-xs font-semibold text-tealaccent-700 hover:underline"
            >
              Inspect Root Causes
            </button>
          </div>
          <ul className="space-y-2.5">
            {data.top_recurring_problems.map((p) => (
              <li
                key={p.cluster_id}
                className="rounded-lg border border-slate-200 p-3 hover:border-navy-700/40"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-tealaccent-700">
                      {p.cluster_code} • {p.department_name} ({p.district_name})
                    </p>
                    <p className="mt-0.5 text-sm font-semibold text-navy-900">{p.title_en}</p>
                    <p className="mt-0.5 text-xs text-slate-600">{p.title_hi}</p>
                  </div>
                  <div className="text-right text-xs">
                    <span className="block font-bold text-navy-900">{p.grievance_count} total</span>
                    <span className="text-saffron-700">{p.repeat_count} repeat</span>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-bold text-navy-900">
            Recent Emerging Issue Alerts
          </h2>
          <ul className="space-y-3">
            {data.emerging_alerts.map((alert) => (
              <li
                key={alert.cluster_id}
                className="rounded-lg border border-amber-200 bg-amber-50/70 p-3.5"
              >
                <div className="flex items-start gap-2.5">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-saffron-700" aria-hidden="true" />
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-bold text-saffron-700">
                        {alert.cluster_code} • {alert.district_name}
                      </span>
                      <span className="text-xs font-semibold text-navy-900">
                        {alert.grievance_count} complaints / {alert.time_window_days}d
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-semibold text-navy-900">{alert.title_en}</p>
                    <p className="mt-1 text-xs text-slate-700">{alert.reason}</p>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
};
