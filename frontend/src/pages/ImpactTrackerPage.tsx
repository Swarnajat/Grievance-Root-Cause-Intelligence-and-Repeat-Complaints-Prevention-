import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, TrendingDown } from 'lucide-react';
import { apiClient } from '../lib/api';
import { useFilters } from '../context/FilterContext';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  ProvenanceBadge,
  SectionHeader,
  StatusBadge,
} from '../components/ui/Primitives';

export const ImpactTrackerPage: React.FC = () => {
  const { departmentId, districtId } = useFilters();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['impact-tracker', departmentId, districtId],
    queryFn: () =>
      apiClient.impactTracker({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
      }),
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : 'Failed to load impact tracker'}
        onRetry={() => refetch()}
      />
    );
  }

  const chartData = data.records
    .filter((r) => r.post_repeat_count !== null)
    .map((r) => ({
      name: r.district_name,
      before: r.baseline_repeat_count,
      after: r.post_repeat_count,
    }));

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Intervention Impact Tracker (Before & After Analysis)"
        subtitle="Measures repeat-complaint trajectories before and after departmental interventions against control/historical baselines."
        actions={<ProvenanceBadge kind="demo" />}
      />

      <Card className="border-amber-200 bg-amber-50/70">
        <div className="flex items-start gap-2.5 text-xs text-amber-950">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-saffron-700" aria-hidden="true" />
          <p>{data.causation_disclaimer}</p>
        </div>
      </Card>

      {chartData.length > 0 && (
        <Card>
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-navy-900">
            <TrendingDown className="h-4 w-4 text-tealaccent-700" aria-hidden="true" />
            Before vs. After Repeat Complaints (Monitored Interventions)
          </h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#475569' }} />
                <YAxis tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Bar dataKey="before" name="Baseline Repeats (Before)" fill="#D97706" radius={[4, 4, 0, 0]} />
                <Bar dataKey="after" name="Observed Repeats (After)" fill="#0F766E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      <div className="space-y-4">
        {data.records.map((rec) => (
          <Card key={rec.intervention_id} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-xs font-semibold text-tealaccent-700">
                  {rec.department_name} • {rec.district_name}
                </p>
                <h3 className="text-base font-bold text-navy-900">{rec.title}</h3>
              </div>
              <StatusBadge status={rec.status} />
            </div>

            <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-5">
              <div>
                <span className="text-slate-500">Before (Baseline)</span>
                <p className="mt-0.5 text-base font-bold text-navy-900">
                  {rec.baseline_repeat_count}
                </p>
              </div>
              <div>
                <span className="text-slate-500">After Intervention</span>
                <p className="mt-0.5 text-base font-bold text-tealaccent-700">
                  {rec.post_repeat_count ?? 'Pending'}
                </p>
              </div>
              <div>
                <span className="text-slate-500">Observed Change</span>
                <p className="mt-0.5 text-base font-bold text-govgreen-700">
                  {rec.change_pct !== null ? `${rec.change_pct}%` : 'Awaiting'}
                </p>
              </div>
              <div>
                <span className="text-slate-500">Control Baseline Delta</span>
                <p className="mt-0.5 text-base font-semibold text-slate-800">
                  {rec.control_baseline_change_pct !== null
                    ? `${rec.control_baseline_change_pct}%`
                    : '—'}
                </p>
              </div>
              <div>
                <span className="text-slate-500">Time Elapsed / Window</span>
                <p className="mt-0.5 text-base font-semibold text-slate-800">
                  {rec.days_elapsed} / {rec.monitoring_period_days} days
                </p>
              </div>
            </div>

            <p className="text-xs text-slate-700">
              <strong>Evidence Summary:</strong> {rec.evidence_summary}
            </p>
            <p className="text-[11px] text-slate-500">{rec.analytical_caveat}</p>
          </Card>
        ))}
      </div>
    </div>
  );
};
