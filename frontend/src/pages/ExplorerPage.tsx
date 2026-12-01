import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Clock, Eye, Link2, Shield, Sparkles } from 'lucide-react';
import { apiClient } from '../lib/api';
import { useFilters } from '../context/FilterContext';
import { formatDateTime } from '../lib/utils';
import type { GrievanceItem } from '../types';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ModalDialog,
  ProvenanceBadge,
  SectionHeader,
  StatusBadge,
} from '../components/ui/Primitives';

export const ExplorerPage: React.FC = () => {
  const { departmentId, districtId, dateParams, globalSearch, setGlobalSearch } = useFilters();
  const [statusFilter, setStatusFilter] = useState('');
  const [languageFilter, setLanguageFilter] = useState('');
  const [repeatFilter, setRepeatFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [page, setPage] = useState(1);
  const [selectedGrievance, setSelectedGrievance] = useState<GrievanceItem | null>(null);

  const { data: refData } = useQuery({
    queryKey: ['reference-data'],
    queryFn: () => apiClient.referenceData(),
  });

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: [
      'grievances',
      globalSearch,
      departmentId,
      districtId,
      categoryFilter,
      statusFilter,
      languageFilter,
      repeatFilter,
      dateParams,
      page,
    ],
    queryFn: () =>
      apiClient.grievances({
        search: globalSearch || undefined,
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
        category_id: categoryFilter || undefined,
        status: statusFilter || undefined,
        language: languageFilter || undefined,
        is_repeat: repeatFilter || undefined,
        ...dateParams,
        page,
        page_size: 15,
      }),
  });

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Grievance Intelligence Explorer"
        subtitle="Search and inspect PII-redacted Hindi, Hinglish, and English CM Helpline 181 records, semantic grouping explanations, and near-duplicate links."
        actions={<ProvenanceBadge kind="demo" />}
      />

      {/* Local Filter Controls */}
      <Card>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <input
            type="search"
            value={globalSearch}
            onChange={(e) => {
              setGlobalSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Complaint ID, village, scheme, or text..."
            aria-label="Search grievances"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
          />
          <select
            aria-label="Filter by Grievance Category"
            value={categoryFilter}
            onChange={(e) => {
              setCategoryFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Categories</option>
            {(refData?.categories || []).map((c) => (
              <option key={c.id} value={c.id}>
                {c.category_name} — {c.subcategory_name}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by Complaint Status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="reopened">Reopened</option>
            <option value="closed">Closed</option>
          </select>
          <select
            aria-label="Filter by Language"
            value={languageFilter}
            onChange={(e) => {
              setLanguageFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Languages (HI/EN)</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="hinglish">Hinglish</option>
            <option value="en">English</option>
          </select>
          <select
            aria-label="Filter by Repeat Indicator"
            value={repeatFilter}
            onChange={(e) => {
              setRepeatFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">Repeat & First-Time</option>
            <option value="true">Repeat / Linked Only</option>
            <option value="false">First-Time Only</option>
          </select>
        </div>
      </Card>

      {isLoading && <LoadingSkeleton rows={5} />}
      {error && (
        <ErrorState
          message={error instanceof Error ? error.message : 'Failed to load grievances'}
          onRetry={() => refetch()}
        />
      )}

      {data && data.items.length === 0 && (
        <EmptyState
          title="No matching grievances"
          description="Try widening the search text, language, or department/district scope filters."
        />
      )}

      {data && data.items.length > 0 && (
        <Card className="overflow-hidden p-0">
          <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-2.5 text-xs text-slate-600">
            <span>
              Showing <strong>{data.items.length}</strong> of <strong>{data.total}</strong>{' '}
              anonymised records (PII automatically redacted)
            </span>
            <span>
              Page {data.page} of {data.total_pages}
            </span>
          </div>
          <div className="divide-y divide-slate-200">
            {data.items.map((g) => (
              <article key={g.id} className="p-4 hover:bg-slate-50/70">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-navy-900">
                        {g.complaint_code}
                      </span>
                      <StatusBadge status={g.status} />
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {g.language.toUpperCase()}
                      </span>
                      <span className="rounded bg-navy-50 px-2 py-0.5 text-xs font-medium text-navy-800">
                        {g.repeat_type.replace(/_/g, ' ')}
                      </span>
                      {g.pii_redacted_count > 0 && (
                        <span className="inline-flex items-center gap-1 rounded bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-800">
                          <Shield className="h-3 w-3" aria-hidden="true" />
                          {g.pii_redacted_count} PII scrubbed
                        </span>
                      )}
                    </div>

                    <p className="text-sm leading-relaxed text-slate-900">
                      {g.redacted_description}
                    </p>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600">
                      <span>
                        <strong>Dept:</strong> {g.department_name}
                      </span>
                      <span>
                        <strong>Location:</strong> {g.district_name} / {g.block_name} ({g.village_or_ward})
                      </span>
                      <span>
                        <strong>Category:</strong> {g.category_name} ({g.subcategory_name})
                      </span>
                      {g.scheme_code && (
                        <span>
                          <strong>Scheme:</strong> <code>{g.scheme_code}</code>
                        </span>
                      )}
                    </div>

                    {g.grouping_explanation && (
                      <div className="mt-2 flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50/70 px-3 py-2 text-xs text-sky-950">
                        <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-700" aria-hidden="true" />
                        <span>
                          <strong>Grouping rationale ({g.cluster_code}):</strong>{' '}
                          {g.grouping_explanation} (Similarity: {(g.similarity_score * 100).toFixed(0)}%)
                        </span>
                      </div>
                    )}
                  </div>

                  <div className="flex shrink-0 flex-row items-center gap-2 sm:flex-col sm:items-end">
                    <span className="text-xs text-slate-500">
                      {formatDateTime(g.registered_at)}
                    </span>
                    <button
                      type="button"
                      onClick={() => setSelectedGrievance(g)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                    >
                      <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Timeline & Grouping</span>
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>

          <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-4 py-3">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 disabled:opacity-50"
            >
              Previous
            </button>
            <span className="text-xs text-slate-600">
              Page {data.page} of {data.total_pages}
            </span>
            <button
              type="button"
              disabled={page >= data.total_pages}
              onClick={() => setPage((p) => p + 1)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </Card>
      )}

      {/* Timeline & Semantic Grouping Modal */}
      <ModalDialog
        open={Boolean(selectedGrievance)}
        title={`Complaint Intelligence — ${selectedGrievance?.complaint_code || ''}`}
        onClose={() => setSelectedGrievance(null)}
      >
        {selectedGrievance && (
          <div className="space-y-4 text-sm">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-xs font-semibold uppercase text-slate-500">
                Anonymised Citizen Description ({selectedGrievance.language.toUpperCase()})
              </p>
              <p className="mt-1 text-slate-900">{selectedGrievance.redacted_description}</p>
              {selectedGrievance.redacted_remarks && (
                <p className="mt-2 border-t border-slate-200 pt-2 text-xs text-slate-700">
                  <strong>Redacted Disposal Remarks:</strong> {selectedGrievance.redacted_remarks}
                </p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg border border-slate-200 p-3">
                <p className="font-semibold text-navy-900">Non-Reversible Citizen Token</p>
                <code className="mt-1 block text-slate-700">{selectedGrievance.citizen_hash}</code>
              </div>
              <div className="rounded-lg border border-slate-200 p-3">
                <p className="font-semibold text-navy-900">Semantic Similarity & Near-Dup</p>
                <p className="mt-1 flex items-center gap-1 text-slate-700">
                  <Link2 className="h-3.5 w-3.5 text-tealaccent-700" />
                  Score {(selectedGrievance.similarity_score * 100).toFixed(0)}%
                  {selectedGrievance.near_duplicate_of_id ? ' (Near-duplicate linked)' : ''}
                </p>
              </div>
            </div>

            <div>
              <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase text-navy-900">
                <Clock className="h-3.5 w-3.5 text-tealaccent-700" />
                Complaint Lifecycle Timeline
              </h3>
              <ol className="space-y-2 border-l-2 border-navy-200 pl-4 text-xs">
                <li>
                  <p className="font-semibold text-navy-900">Registered in CM Helpline 181</p>
                  <p className="text-slate-600">{formatDateTime(selectedGrievance.registered_at)}</p>
                </li>
                <li>
                  <p className="font-semibold text-navy-900">
                    PII Redacted & Mapped to {selectedGrievance.category_name}
                  </p>
                  <p className="text-slate-600">
                    Cluster: {selectedGrievance.cluster_code || 'Unclustered'}
                  </p>
                </li>
                {selectedGrievance.resolved_at && (
                  <li>
                    <p className="font-semibold text-navy-900">Disposal Timestamp Recorded</p>
                    <p className="text-slate-600">{formatDateTime(selectedGrievance.resolved_at)}</p>
                  </li>
                )}
              </ol>
            </div>
          </div>
        )}
      </ModalDialog>
    </div>
  );
};
