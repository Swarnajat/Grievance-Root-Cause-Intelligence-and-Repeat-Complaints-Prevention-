import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Calendar, CheckSquare, Plus, ShieldCheck, UserCheck } from 'lucide-react';
import { apiClient, ApiError } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { useToast } from '../context/ToastContext';
import { formatDateShort, formatDateTime } from '../lib/utils';
import type { InterventionPriority, InterventionResponse, InterventionStatus } from '../types';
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

const updateSchema = z.object({
  status: z.enum(['recommended', 'accepted', 'in_progress', 'completed', 'rejected']),
  assigned_to_name: z.string().optional(),
  assigned_to_role: z.string().optional(),
  due_date: z.string().optional(),
  post_repeat_count: z.string().optional(),
  evidence_reference: z.string().optional(),
  notes: z.string().min(5, 'Action notes must be at least 5 characters.'),
});

type UpdateValues = z.infer<typeof updateSchema>;

const createSchema = z.object({
  hypothesis_id: z.string().min(1, 'Select a linked root-cause hypothesis'),
  title: z.string().min(5, 'Title must be at least 5 characters'),
  problem_summary: z.string().min(10, 'Problem summary must be at least 10 characters'),
  recommended_action: z.string().min(10, 'Recommended action must be at least 10 characters'),
  priority: z.enum(['critical', 'high', 'medium', 'low']),
  verification_process: z.string().min(10, 'Verification process is required'),
  expected_outcome: z.string().min(10, 'Expected outcome is required'),
  monitoring_period_days: z.coerce.number().int().min(7).max(180),
});

type CreateValues = z.infer<typeof createSchema>;

export const InterventionsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { departmentId, districtId } = useFilters();
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const canWrite = hasPermission('interventions:write');
  const [editTarget, setEditTarget] = useState<InterventionResponse | null>(null);
  const [createOpen, setCreateOpen] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['interventions', departmentId, districtId],
    queryFn: () =>
      apiClient.interventions({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
      }),
  });

  const { data: hypotheses } = useQuery({
    queryKey: ['root-causes', departmentId, districtId],
    queryFn: () =>
      apiClient.rootCauses({
        department_id: departmentId || undefined,
        district_id: districtId || undefined,
      }),
  });

  const updateForm = useForm<UpdateValues>({
    resolver: zodResolver(updateSchema),
  });

  const createForm = useForm<CreateValues>({
    resolver: zodResolver(createSchema),
    defaultValues: {
      priority: 'high',
      monitoring_period_days: 30,
    },
  });

  const patchMutation = useMutation({
    mutationFn: ({ id, values }: { id: string; values: UpdateValues }) =>
      apiClient.updateIntervention(id, {
        status: values.status as InterventionStatus,
        notes: values.notes,
        evidence_reference: values.evidence_reference || undefined,
        assigned_to_name: values.assigned_to_name || undefined,
        assigned_to_role: values.assigned_to_role || undefined,
        due_date: values.due_date ? new Date(values.due_date).toISOString() : undefined,
        post_repeat_count:
          values.post_repeat_count && values.post_repeat_count !== ''
            ? Number(values.post_repeat_count)
            : undefined,
      }),
    onSuccess: () => {
      notify('Intervention action & audit record updated.', 'success');
      setEditTarget(null);
      queryClient.invalidateQueries({ queryKey: ['interventions'] });
      queryClient.invalidateQueries({ queryKey: ['impact-tracker'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
    onError: (err) => {
      notify(err instanceof ApiError ? err.message : 'Update failed', 'error');
    },
  });

  const createMutation = useMutation({
    mutationFn: (values: CreateValues) =>
      apiClient.createIntervention({
        ...values,
        priority: values.priority as InterventionPriority,
      }),
    onSuccess: () => {
      notify('Preventive intervention created.', 'success');
      setCreateOpen(false);
      createForm.reset({ priority: 'high', monitoring_period_days: 30 });
      queryClient.invalidateQueries({ queryKey: ['interventions'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
    onError: (err) => {
      notify(err instanceof ApiError ? err.message : 'Creation failed', 'error');
    },
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : 'Failed to load interventions'}
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Preventive Intervention Recommendation Engine"
        subtitle="Converts verified or candidate root-cause hypotheses into concrete departmental preventive actions with assigned owners, verification protocols, and monitoring windows."
        actions={
          <div className="flex items-center gap-2">
            <ProvenanceBadge kind="demo" />
            {canWrite && (
              <button
                type="button"
                onClick={() => setCreateOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-navy-800"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                <span>New Intervention</span>
              </button>
            )}
          </div>
        }
      />

      <Card className="border-emerald-200 bg-govgreen-50/60">
        <div className="flex items-start gap-2.5 text-xs text-govgreen-700">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <strong>Governance Safeguard:</strong> Recommended interventions guide technical
            inspections and service maintenance. No recommendation automatically triggers punitive
            or adverse action against citizens or officers.
          </span>
        </div>
      </Card>

      {data.length === 0 && (
        <EmptyState
          title="No interventions in current scope"
          description="Select another department or district, or create a preventive intervention from a root-cause hypothesis."
        />
      )}

      <div className="space-y-4">
        {data.map((iv) => (
          <Card key={iv.id} className="space-y-3">
            <div className="flex flex-col gap-3 border-b border-slate-200 pb-3 sm:flex-row sm:items-start sm:justify-between">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={iv.status} />
                  <StatusBadge status={iv.priority} />
                  <span className="text-xs font-medium text-slate-600">
                    {iv.department_name} • {iv.district_name}
                  </span>
                </div>
                <h2 className="text-base font-bold text-navy-900">{iv.title}</h2>
                <p className="text-xs text-slate-600">
                  Linked Hypothesis: {iv.hypothesis_title}
                </p>
              </div>
              {canWrite && (
                <button
                  type="button"
                  onClick={() => {
                    setEditTarget(iv);
                    updateForm.reset({
                      status: iv.status,
                      assigned_to_name: iv.assignments[0]?.assigned_to_name || '',
                      assigned_to_role: iv.assignments[0]?.assigned_to_role || '',
                      due_date: iv.assignments[0]?.due_date?.slice(0, 10) || '',
                      post_repeat_count:
                        iv.post_repeat_count !== null ? String(iv.post_repeat_count) : '',
                      evidence_reference: '',
                      notes: '',
                    });
                  }}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
                >
                  <CheckSquare className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Manage & Update</span>
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 gap-3 text-xs md:grid-cols-2">
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="font-bold text-navy-900">Problem Summary</p>
                <p className="mt-1 text-slate-700">{iv.problem_summary}</p>
                <p className="mt-2 font-bold text-navy-900">Recommended Preventive Action</p>
                <p className="mt-1 text-slate-700">{iv.recommended_action}</p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="font-bold text-navy-900">Verification Process</p>
                <p className="mt-1 text-slate-700">{iv.verification_process}</p>
                <p className="mt-2 font-bold text-navy-900">Expected Outcome & Window</p>
                <p className="mt-1 text-slate-700">
                  {iv.expected_outcome} ({iv.monitoring_period_days} days monitoring)
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
              <div className="flex flex-wrap items-center gap-4">
                <span className="inline-flex items-center gap-1">
                  <UserCheck className="h-3.5 w-3.5 text-tealaccent-700" aria-hidden="true" />
                  Owner: <strong>{iv.assignments[0]?.assigned_to_name || 'Unassigned'}</strong>
                </span>
                {iv.assignments[0]?.due_date && (
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                    Due: {formatDateShort(iv.assignments[0].due_date)}
                  </span>
                )}
              </div>
              <span>
                Baseline repeats: <strong>{iv.baseline_repeat_count}</strong>
                {iv.post_repeat_count !== null && ` → Post: ${iv.post_repeat_count}`}
              </span>
            </div>

            {iv.updates.length > 0 && (
              <div className="border-t border-slate-100 pt-2 text-xs text-slate-600">
                <p className="font-semibold text-navy-900">Latest Action Log:</p>
                <p className="mt-0.5">
                  {iv.updates[0].notes} — <em>{iv.updates[0].updated_by_name}</em> (
                  {formatDateTime(iv.updates[0].created_at)})
                </p>
              </div>
            )}
          </Card>
        ))}
      </div>

      {/* Update Intervention Modal */}
      <ModalDialog
        open={Boolean(editTarget)}
        title={`Update Intervention — ${editTarget?.title || ''}`}
        onClose={() => setEditTarget(null)}
      >
        {editTarget && (
          <form
            onSubmit={updateForm.handleSubmit((values) =>
              patchMutation.mutate({ id: editTarget.id, values })
            )}
            className="space-y-3.5 text-sm"
          >
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-bold">Status</label>
                <select
                  {...updateForm.register('status')}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="recommended">Recommended</option>
                  <option value="accepted">Accepted</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Completed</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold">
                  Post-Intervention Repeat Count (Optional)
                </label>
                <input
                  type="number"
                  min={0}
                  {...updateForm.register('post_repeat_count')}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-bold">Action Owner Name</label>
                <input
                  type="text"
                  {...updateForm.register('assigned_to_name')}
                  placeholder="Officer name"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold">Owner Designation</label>
                <input
                  type="text"
                  {...updateForm.register('assigned_to_role')}
                  placeholder="e.g. Executive Engineer"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold">Target Deadline</label>
                <input
                  type="date"
                  {...updateForm.register('due_date')}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-bold">
                Supporting Evidence Reference (Work Order / Inspection ID)
              </label>
              <input
                type="text"
                {...updateForm.register('evidence_reference')}
                placeholder="e.g. PHE-WO-2026-884"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-bold">Completion / Progress Notes</label>
              <textarea
                rows={3}
                {...updateForm.register('notes')}
                placeholder="Describe technical inspection findings or field action taken..."
                className="w-full rounded-lg border border-slate-300 p-2.5 text-sm"
              />
              {updateForm.formState.errors.notes && (
                <p role="alert" className="mt-1 text-xs text-rose-700">
                  {updateForm.formState.errors.notes.message}
                </p>
              )}
            </div>

            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setEditTarget(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={patchMutation.isPending}
                className="rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white"
              >
                {patchMutation.isPending ? 'Saving...' : 'Save Update'}
              </button>
            </div>
          </form>
        )}
      </ModalDialog>

      {/* Create Intervention Modal */}
      <ModalDialog
        open={createOpen}
        title="Create Preventive Intervention Recommendation"
        onClose={() => setCreateOpen(false)}
      >
        <form
          onSubmit={createForm.handleSubmit((values) => createMutation.mutate(values))}
          className="space-y-3 text-sm"
        >
          <div>
            <label className="mb-1 block text-xs font-bold">Linked Root-Cause Hypothesis</label>
            <select
              {...createForm.register('hypothesis_id')}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select hypothesis...</option>
              {(hypotheses || []).map((h) => (
                <option key={h.id} value={h.id}>
                  {h.cluster_code} — {h.hypothesis_title}
                </option>
              ))}
            </select>
            {createForm.formState.errors.hypothesis_id && (
              <p role="alert" className="mt-1 text-xs text-rose-700">
                {createForm.formState.errors.hypothesis_id.message}
              </p>
            )}
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold">Intervention Title</label>
            <input
              type="text"
              {...createForm.register('title')}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold">Problem Summary</label>
            <textarea
              rows={2}
              {...createForm.register('problem_summary')}
              className="w-full rounded-lg border border-slate-300 p-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold">Recommended Action</label>
            <textarea
              rows={2}
              {...createForm.register('recommended_action')}
              className="w-full rounded-lg border border-slate-300 p-2 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-bold">Priority</label>
              <select
                {...createForm.register('priority')}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-bold">Monitoring Period (Days)</label>
              <input
                type="number"
                {...createForm.register('monitoring_period_days')}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold">Verification Process</label>
            <input
              type="text"
              {...createForm.register('verification_process')}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-bold">Expected Outcome</label>
            <input
              type="text"
              {...createForm.register('expected_outcome')}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white"
            >
              {createMutation.isPending ? 'Creating...' : 'Create Intervention'}
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  );
};
