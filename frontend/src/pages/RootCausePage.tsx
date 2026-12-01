import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Download,
  FileWarning,
  Printer,
  SearchCheck,
  Sparkles,
} from 'lucide-react';
import { apiClient, ApiError } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { useToast } from '../context/ToastContext';
import { formatDateTime } from '../lib/utils';
import type { ReviewDecision, RootCauseHypothesisResponse, VerificationStatus } from '../types';
import {
  Card,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  ModalDialog,
  ProvenanceBadge,
  SectionHeader,
} from '../components/ui/Primitives';

const reviewSchema = z.object({
  decision: z.enum(['accept', 'reject', 'amend']),
  justification: z
    .string()
    .min(10, 'Justification must be at least 10 characters for audit traceability.'),
  amended_description: z.string().optional(),
});

type ReviewFormValues = z.infer<typeof reviewSchema>;

function provenanceKind(status: VerificationStatus): 'ai' | 'pending' | 'verified' | 'rejected' {
  if (status === 'verified_by_officer' || status === 'amended_by_officer') return 'verified';
  if (status === 'rejected_after_review') return 'rejected';
  if (status === 'pending_verification') return 'pending';
  return 'ai';
}

export const RootCausePage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { departmentId, districtId } = useFilters();
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [statusFilter, setStatusFilter] = useState<string>('');
  const [reviewTarget, setReviewTarget] = useState<RootCauseHypothesisResponse | null>(null);

  const canReview = hasPermission('root_cause:review');

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['root-causes', departmentId, districtId, statusFilter],
    queryFn: () =>
      apiClient.rootCauses({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
        verification_status: statusFilter || undefined,
      }),
  });

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ReviewFormValues>({
    resolver: zodResolver(reviewSchema),
    defaultValues: { decision: 'accept', justification: '', amended_description: '' },
  });

  const selectedDecision = watch('decision');

  const reviewMutation = useMutation({
    mutationFn: ({ id, values }: { id: string; values: ReviewFormValues }) =>
      apiClient.reviewHypothesis(id, {
        decision: values.decision as ReviewDecision,
        justification: values.justification,
        amended_description:
          values.decision === 'amend' ? values.amended_description : undefined,
      }),
    onSuccess: () => {
      notify('Officer review recorded in immutable audit trail.', 'success');
      setReviewTarget(null);
      reset();
      queryClient.invalidateQueries({ queryKey: ['root-causes'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      queryClient.invalidateQueries({ queryKey: ['audit-logs'] });
    },
    onError: (err) => {
      notify(err instanceof ApiError ? err.message : 'Failed to record review', 'error');
    },
  });

  const handleDownloadReport = async (hyp: RootCauseHypothesisResponse) => {
    try {
      const md = await apiClient.exportHypothesisReport(hyp.id);
      const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `jan-drishti-root-cause-${hyp.cluster_code}.md`;
      a.click();
      URL.revokeObjectURL(url);
      notify('Analytical report downloaded.', 'success');
    } catch {
      notify('Failed to export report.', 'error');
    }
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        title="AI Root-Cause Analysis Engine"
        subtitle="Explainable root-cause hypotheses with supporting, contradictory, and missing evidence. AI outputs are hypotheses—never presented as established facts without officer verification."
        actions={
          <div className="flex items-center gap-2">
            <ProvenanceBadge kind="demo" />
            <button
              type="button"
              onClick={() => window.print()}
              className="no-print inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
            >
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Print Brief</span>
            </button>
          </div>
        }
      />

      {/* Epistemic Guardrail + Filter Bar */}
      <Card className="border-sky-200 bg-sky-50/60">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2.5 text-xs text-sky-950">
            <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
            <div>
              <p className="font-bold">Explainability & Verification Rule</p>
              <p className="mt-0.5">
                Every hypothesis separates <strong>Supporting Evidence</strong>,{' '}
                <strong>Contradictory Signals</strong>, and <strong>Missing Telemetry</strong>.
                Authorised officers must accept, amend, or reject before formal field action.
              </p>
            </div>
          </div>
          <select
            aria-label="Filter by verification status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-900"
          >
            <option value="">All Verification States</option>
            <option value="ai_generated">AI-Generated Hypothesis</option>
            <option value="pending_verification">Pending Departmental Verification</option>
            <option value="verified_by_officer">Verified by Authorised Officer</option>
            <option value="rejected_after_review">Rejected After Review</option>
          </select>
        </div>
      </Card>

      {isLoading && <LoadingSkeleton rows={4} />}
      {error && (
        <ErrorState
          message={error instanceof Error ? error.message : 'Failed to load root causes'}
          onRetry={() => refetch()}
        />
      )}

      {data && data.length === 0 && (
        <EmptyState
          title="No hypotheses match active filters"
          description="Clear the verification status or department/district filters to view available hypotheses."
        />
      )}

      <div className="space-y-5">
        {(data || []).map((hyp) => {
          const supporting = hyp.evidence_items.filter((e) => e.evidence_type === 'supporting');
          const contradictory = hyp.evidence_items.filter(
            (e) => e.evidence_type === 'contradictory'
          );
          const missing = hyp.evidence_items.filter((e) => e.evidence_type === 'missing');

          return (
            <Card key={hyp.id} className="space-y-4">
              {/* Header */}
              <div className="flex flex-col gap-3 border-b border-slate-200 pb-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <ProvenanceBadge
                      kind={provenanceKind(hyp.verification_status)}
                      label={hyp.provenance_label}
                    />
                    <span className="rounded-md bg-navy-50 px-2 py-0.5 font-mono text-xs font-semibold text-navy-900">
                      {hyp.cluster_code}
                    </span>
                    <span className="text-xs font-medium text-slate-600">
                      {hyp.department_name} • {hyp.district_name}
                    </span>
                  </div>
                  <h2 className="text-lg font-bold text-navy-900">{hyp.hypothesis_title}</h2>
                  <p className="text-xs text-slate-600">
                    Cluster: {hyp.cluster_title}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDownloadReport(hyp)}
                    className="no-print inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Download Report</span>
                  </button>
                  {canReview && (
                    <button
                      type="button"
                      onClick={() => {
                        setReviewTarget(hyp);
                        reset({
                          decision: 'accept',
                          justification: '',
                          amended_description: hyp.hypothesis_description,
                        });
                      }}
                      className="no-print inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-navy-800"
                    >
                      <ClipboardCheck className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Officer Review</span>
                    </button>
                  )}
                </div>
              </div>

              {/* Analytical Metrics Strip */}
              <div className="grid grid-cols-1 gap-3 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-4">
                <div>
                  <span className="text-slate-500">Related Complaints</span>
                  <p className="mt-0.5 font-bold text-navy-900">
                    {hyp.related_complaint_count} records
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Geographic Concentration</span>
                  <p className="mt-0.5 font-semibold text-slate-900">
                    {hyp.geographic_concentration}
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Time Period</span>
                  <p className="mt-0.5 font-semibold text-slate-900">{hyp.time_period_label}</p>
                </div>
                <div>
                  <span className="text-slate-500">Confidence Level</span>
                  <p className="mt-0.5 font-bold text-tealaccent-700">
                    {hyp.confidence_label} ({Math.round(hyp.confidence_score * 100)}%)
                  </p>
                </div>
              </div>

              <div>
                <p className="text-sm leading-relaxed text-slate-800">
                  {hyp.hypothesis_description}
                </p>
                <p className="mt-1.5 text-xs text-slate-600">
                  <strong>Confidence Interpretation:</strong> {hyp.confidence_interpretation}
                </p>
              </div>

              {/* 3-Column Evidence Ledger */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3">
                  <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase text-govgreen-700">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Supporting Evidence ({supporting.length})
                  </h3>
                  <ul className="space-y-2 text-xs text-slate-800">
                    {supporting.map((e) => (
                      <li key={e.id} className="rounded bg-white/80 p-2">
                        <p>{e.summary}</p>
                        <p className="mt-1 text-[11px] text-slate-500">
                          Source: {e.source_reference}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-3">
                  <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase text-saffron-700">
                    <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                    Contradictory / Nuance ({contradictory.length})
                  </h3>
                  <ul className="space-y-2 text-xs text-slate-800">
                    {contradictory.map((e) => (
                      <li key={e.id} className="rounded bg-white/80 p-2">
                        <p>{e.summary}</p>
                        <p className="mt-1 text-[11px] text-slate-500">
                          Source: {e.source_reference}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase text-slate-700">
                    <FileWarning className="h-3.5 w-3.5" aria-hidden="true" />
                    Missing Evidence ({missing.length})
                  </h3>
                  <ul className="space-y-2 text-xs text-slate-800">
                    {missing.map((e) => (
                      <li key={e.id} className="rounded bg-white p-2">
                        <p>{e.summary}</p>
                        <p className="mt-1 text-[11px] text-slate-500">
                          Gap: {e.source_reference}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Suggested Verification Steps */}
              <div className="rounded-lg border border-slate-200 bg-white p-3.5">
                <h3 className="mb-1.5 flex items-center gap-1.5 text-xs font-bold uppercase text-navy-900">
                  <SearchCheck className="h-3.5 w-3.5 text-tealaccent-700" aria-hidden="true" />
                  Suggested Officer Verification Steps
                </h3>
                <ol className="list-inside list-decimal space-y-1 text-xs text-slate-700">
                  {hyp.suggested_verification_steps.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              </div>

              {/* Officer Audit Trail for this hypothesis */}
              {hyp.reviews.length > 0 && (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                  <p className="font-bold text-navy-900">Officer Verification Audit Trail</p>
                  <ul className="mt-1.5 space-y-1.5">
                    {hyp.reviews.map((rev) => (
                      <li key={rev.id} className="flex flex-wrap justify-between gap-2">
                        <span>
                          <strong className="uppercase">{rev.decision}</strong> by{' '}
                          {rev.reviewer_name} ({rev.reviewer_role}): “{rev.justification}”
                        </span>
                        <span className="text-slate-500">{formatDateTime(rev.reviewed_at)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </Card>
          );
        })}
      </div>

      {/* Officer Review Modal */}
      <ModalDialog
        open={Boolean(reviewTarget)}
        title="Record Departmental Verification Decision"
        onClose={() => setReviewTarget(null)}
      >
        {reviewTarget && (
          <form
            onSubmit={handleSubmit((values) =>
              reviewMutation.mutate({ id: reviewTarget.id, values })
            )}
            className="space-y-4"
          >
            <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
              <p className="font-bold text-navy-900">{reviewTarget.hypothesis_title}</p>
              <p className="mt-1">
                Cluster: {reviewTarget.cluster_code} • {reviewTarget.department_name}
              </p>
            </div>

            <div>
              <label htmlFor="decision" className="mb-1 block text-xs font-bold text-slate-800">
                Verification Decision
              </label>
              <select
                id="decision"
                {...register('decision')}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="accept">Accept & Verify Hypothesis</option>
                <option value="amend">Amend Description & Verify</option>
                <option value="reject">Reject After Review</option>
              </select>
            </div>

            {selectedDecision === 'amend' && (
              <div>
                <label
                  htmlFor="amended_description"
                  className="mb-1 block text-xs font-bold text-slate-800"
                >
                  Amended Root-Cause Description
                </label>
                <textarea
                  id="amended_description"
                  rows={3}
                  {...register('amended_description')}
                  className="w-full rounded-lg border border-slate-300 p-2.5 text-sm"
                />
              </div>
            )}

            <div>
              <label
                htmlFor="justification"
                className="mb-1 block text-xs font-bold text-slate-800"
              >
                Field / Administrative Justification (Recorded in Audit Log)
              </label>
              <textarea
                id="justification"
                rows={3}
                placeholder="e.g., Sub-divisional engineer verified intake motor bearing fault during site visit on..."
                {...register('justification')}
                className="w-full rounded-lg border border-slate-300 p-2.5 text-sm"
              />
              {errors.justification && (
                <p role="alert" className="mt-1 text-xs text-rose-700">
                  {errors.justification.message}
                </p>
              )}
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setReviewTarget(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting || reviewMutation.isPending}
                className="rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800"
              >
                {reviewMutation.isPending ? 'Saving...' : 'Submit Verification'}
              </button>
            </div>
          </form>
        )}
      </ModalDialog>
    </div>
  );
};
