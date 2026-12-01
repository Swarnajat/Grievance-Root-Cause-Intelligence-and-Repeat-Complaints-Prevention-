import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertCircle, Repeat } from 'lucide-react';
import { apiClient } from '../lib/api';
import { useFilters } from '../context/FilterContext';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  ProvenanceBadge,
  SectionHeader,
} from '../components/ui/Primitives';

export const RepeatIntelligencePage: React.FC = () => {
  const { departmentId, districtId } = useFilters();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['repeat-analytics', departmentId, districtId],
    queryFn: () =>
      apiClient.repeatAnalytics({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
      }),
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : 'Failed to load repeat intelligence'}
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Repeat Complaint Intelligence"
        subtitle="Separates duplicate submissions, reopened grievances after disposal, legitimate repeat complaints, and multi-citizen reports of the same underlying service failure."
        actions={<ProvenanceBadge kind="demo" />}
      />

      <Card className="border-amber-200 bg-amber-50/70">
        <div className="flex items-start gap-2.5 text-xs text-amber-950">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-saffron-700" aria-hidden="true" />
          <p>
            <strong>Analytical Methodological Note:</strong> {data.caveat_notice}
          </p>
        </div>
      </Card>

      {/* Post-Disposal vs Post-Intervention Summary + Breakdown */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Card>
          <p className="text-xs font-semibold uppercase text-slate-500">
            Recurrence After Complaint Disposal (Reopened)
          </p>
          <p className="mt-2 text-3xl font-bold text-rose-800">
            {data.post_disposal_recurrence_count}
          </p>
          <p className="mt-1 text-xs text-slate-600">
            Tickets closed/resolved on portal that citizens subsequently reopened due to persisting service issues.
          </p>
        </Card>
        <Card>
          <p className="text-xs font-semibold uppercase text-slate-500">
            Post-Intervention Monitored Repeat Count
          </p>
          <p className="mt-2 text-3xl font-bold text-tealaccent-700">
            {data.post_intervention_recurrence_count}
          </p>
          <p className="mt-1 text-xs text-slate-600">
            Cumulative repeat complaints logged after verified corrective actions across monitored clusters.
          </p>
        </Card>
      </div>

      {/* Breakdown Chart & Definitions */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-base font-bold text-navy-900">
            Recurrence Taxonomy Breakdown
          </h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 10, fill: '#475569' }} />
                <YAxis tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Bar dataKey="count" name="Grievances" fill="#0F2942" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ul className="mt-4 space-y-2 text-xs">
            {data.breakdown.map((b) => (
              <li
                key={b.repeat_type}
                className="flex items-start justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2"
              >
                <div>
                  <span className="font-semibold text-navy-900">{b.label}</span>
                  <p className="text-slate-600">{b.description}</p>
                </div>
                <span className="shrink-0 font-bold text-navy-900">
                  {b.count} ({b.share_pct}%)
                </span>
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-bold text-navy-900">
            Weekly Repeat & Duplicate Rate Trend (%)
          </h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11, fill: '#475569' }} />
                <YAxis tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="repeat_grievances"
                  name="Repeat & Reopened"
                  stroke="#D97706"
                  strokeWidth={2.5}
                />
                <Line
                  type="monotone"
                  dataKey="duplicate_grievances"
                  name="Near-Duplicates"
                  stroke="#0F766E"
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-3 text-xs text-slate-600">
            Separating near-duplicate submissions prevents over-counting ticket spikes when evaluating genuine service-delivery recurrence.
          </p>
        </Card>
      </div>

      {/* Recurrence Hotspots Table */}
      <Card>
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-navy-900">
          <Repeat className="h-4 w-4 text-saffron-700" aria-hidden="true" />
          Recurrence Hotspots by Block, Department & Scheme
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">District</th>
                <th className="py-2 pr-3">Block</th>
                <th className="py-2 pr-3">Department</th>
                <th className="py-2 pr-3">Scheme ID</th>
                <th className="py-2 pr-3">Total</th>
                <th className="py-2 pr-3">Repeats</th>
                <th className="py-2 pr-3">Reopened</th>
                <th className="py-2">Repeat Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.hotspots.map((h, idx) => (
                <tr key={`${h.district_name}-${h.block_name}-${idx}`} className="hover:bg-slate-50">
                  <td className="py-2.5 pr-3 font-semibold text-navy-900">{h.district_name}</td>
                  <td className="py-2.5 pr-3">{h.block_name}</td>
                  <td className="py-2.5 pr-3 text-slate-600">{h.department_name}</td>
                  <td className="py-2.5 pr-3 font-mono text-xs">{h.scheme_code || '—'}</td>
                  <td className="py-2.5 pr-3">{h.total_count}</td>
                  <td className="py-2.5 pr-3 font-semibold text-saffron-700">{h.repeat_count}</td>
                  <td className="py-2.5 pr-3 text-rose-700">{h.reopened_count}</td>
                  <td className="py-2.5 font-semibold">{h.repeat_rate_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
