import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { History, Lock, ShieldCheck, UserCog } from 'lucide-react';
import { apiClient } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { formatDateTime } from '../lib/utils';
import {
  Card,
  ErrorState,
  LoadingSkeleton,
  ProvenanceBadge,
  SectionHeader,
} from '../components/ui/Primitives';

export const WorkspacePage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const { setActivePage } = useFilters();
  const canReadAudit = hasPermission('audit:read');

  const { data: hypotheses } = useQuery({
    queryKey: ['workspace-hypotheses'],
    queryFn: () => apiClient.rootCauses({}),
  });

  const {
    data: auditLogs,
    isLoading: auditLoading,
    error: auditError,
  } = useQuery({
    queryKey: ['audit-logs'],
    queryFn: () => apiClient.auditLogs(50),
    enabled: canReadAudit,
  });

  const pendingHypotheses = (hypotheses || []).filter(
    (h) => h.verification_status === 'pending_verification' || h.verification_status === 'ai_generated'
  );

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Department & Officer Workspace"
        subtitle="Role-scoped operational queue, server-enforced permissions, and immutable governance audit trail."
        actions={<ProvenanceBadge kind="demo" />}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="space-y-3">
          <div className="flex items-center gap-2">
            <UserCog className="h-5 w-5 text-navy-900" aria-hidden="true" />
            <h2 className="text-base font-bold text-navy-900">Active Role & Scope</h2>
          </div>
          <dl className="space-y-2 text-xs">
            <div className="flex justify-between rounded bg-slate-50 px-3 py-2">
              <dt className="text-slate-500">Officer</dt>
              <dd className="font-semibold text-navy-900">{user?.full_name}</dd>
            </div>
            <div className="flex justify-between rounded bg-slate-50 px-3 py-2">
              <dt className="text-slate-500">Role</dt>
              <dd className="font-semibold text-tealaccent-700">{user?.role_display_name}</dd>
            </div>
            <div className="flex justify-between rounded bg-slate-50 px-3 py-2">
              <dt className="text-slate-500">Department Scope</dt>
              <dd className="font-semibold">{user?.department_name || 'All Departments'}</dd>
            </div>
            <div className="flex justify-between rounded bg-slate-50 px-3 py-2">
              <dt className="text-slate-500">District Scope</dt>
              <dd className="font-semibold">{user?.district_name || 'All Districts'}</dd>
            </div>
          </dl>
          <div>
            <p className="mb-1.5 text-xs font-bold uppercase text-slate-600">
              Granted Permissions
            </p>
            <div className="flex flex-wrap gap-1.5">
              {user?.permissions.map((p) => (
                <span
                  key={p}
                  className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-[11px] text-slate-700"
                >
                  {p}
                </span>
              ))}
            </div>
          </div>
        </Card>

        <Card className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold text-navy-900">
              <ShieldCheck className="h-4 w-4 text-saffron-700" aria-hidden="true" />
              Hypotheses Awaiting Review in Your Scope ({pendingHypotheses.length})
            </h2>
            <button
              type="button"
              onClick={() => setActivePage('root-cause')}
              className="text-xs font-semibold text-tealaccent-700 hover:underline"
            >
              Open Review Engine
            </button>
          </div>
          <ul className="space-y-2.5 text-xs">
            {pendingHypotheses.slice(0, 5).map((h) => (
              <li key={h.id} className="rounded-lg border border-slate-200 p-3">
                <div className="flex flex-wrap justify-between gap-2">
                  <span className="font-bold text-navy-900">{h.hypothesis_title}</span>
                  <span className="font-semibold text-saffron-700">
                    {h.related_complaint_count} complaints
                  </span>
                </div>
                <p className="mt-1 text-slate-600">
                  {h.department_name} • {h.district_name} • Confidence: {h.confidence_label}
                </p>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {/* Audit History Timeline */}
      <Card>
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-navy-900">
          <History className="h-4 w-4 text-tealaccent-700" aria-hidden="true" />
          Governance Audit Log Timeline
        </h2>

        {!canReadAudit ? (
          <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
            <Lock className="h-4 w-4 text-slate-500" aria-hidden="true" />
            <span>
              Global audit logs are restricted to State Administrators and Read-only Auditors.
            </span>
          </div>
        ) : auditLoading ? (
          <LoadingSkeleton rows={4} />
        ) : auditError ? (
          <ErrorState message="Unable to load audit logs." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 uppercase text-slate-500">
                  <th className="py-2 pr-3">Timestamp (UTC)</th>
                  <th className="py-2 pr-3">Actor</th>
                  <th className="py-2 pr-3">Role</th>
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2 pr-3">Entity</th>
                  <th className="py-2">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(auditLogs || []).map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="py-2 pr-3 whitespace-nowrap text-slate-600">
                      {formatDateTime(log.created_at)}
                    </td>
                    <td className="py-2 pr-3 font-semibold text-navy-900">
                      {log.actor_username}
                    </td>
                    <td className="py-2 pr-3 text-slate-600">{log.actor_role}</td>
                    <td className="py-2 pr-3 font-mono text-[11px] font-semibold text-tealaccent-700">
                      {log.action}
                    </td>
                    <td className="py-2 pr-3">{log.entity_type}</td>
                    <td className="py-2 font-mono text-[11px] text-slate-600">
                      {JSON.stringify(log.details_json)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
