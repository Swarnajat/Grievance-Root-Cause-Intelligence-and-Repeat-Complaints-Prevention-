import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Cpu, Download, FileSpreadsheet, Lock, ShieldCheck, Upload } from 'lucide-react';
import { apiClient, ApiError } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { formatDateTime } from '../lib/utils';
import {
  Card,
  LoadingSkeleton,
  ProvenanceBadge,
  SectionHeader,
} from '../components/ui/Primitives';

const SAMPLE_CSV = `grievance_id,grievance_description,department,district,block,village_or_ward,scheme_code,status,reopen_indicator,repeat_indicator,resolution_remarks
MP181-CSV-9001,"ग्राम बिलकिसगंज में नल जल योजना से 4 दिन से पानी नहीं आ रहा, मेरा नाम रमेश वर्मा फोन 9876543210",PHE,SEHORE,Sehore Rural,Bilquisganj,NAL-JAL-SEHORE-04,open,false,true,"Pending pump check"
MP181-CSV-9002,"Evening voltage fluctuation tripping transformer repeatedly in Teonthar Aadhaar 1234 5678 9012",ENERGY,REWA,Teonthar,Teonthar,FEEDER-REWA-11KV-09,reopened,true,true,"Temporary fuse replaced"`;

export const DataGovernancePage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { notify } = useToast();
  const queryClient = useQueryClient();
  const canImport = hasPermission('data:import');

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const { data: importJobs, isLoading: jobsLoading } = useQuery({
    queryKey: ['import-jobs'],
    queryFn: () => apiClient.importJobs(),
  });

  const { data: models, isLoading: modelsLoading } = useQuery({
    queryKey: ['model-versions'],
    queryFn: () => apiClient.modelVersions(),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => apiClient.uploadCsv(file),
    onSuccess: (job) => {
      notify(
        `Imported ${job.valid_rows} valid records; ${job.pii_fields_redacted} PII tokens scrubbed.`,
        'success'
      );
      setSelectedFile(null);
      queryClient.invalidateQueries({ queryKey: ['import-jobs'] });
      queryClient.invalidateQueries({ queryKey: ['grievances'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
    onError: (err) => {
      notify(err instanceof ApiError ? err.message : 'CSV import failed', 'error');
    },
  });

  const downloadSampleCsv = () => {
    const blob = new Blob([SAMPLE_CSV], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'jan-drishti-sample-import.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Data Management & Model Governance"
        subtitle="Schema-validated CSV ingestion, automated PII redaction workflow, data quality reporting, and NLP model version evaluation."
        actions={<ProvenanceBadge kind="demo" />}
      />

      {/* CSV Upload & PII Guardrail */}
      <Card className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-navy-900">
              <FileSpreadsheet className="h-4 w-4 text-tealaccent-700" aria-hidden="true" />
              Secure Grievance CSV Ingestion & PII Redaction
            </h2>
            <p className="mt-1 text-xs text-slate-600">
              Personal names, phone numbers, Aadhaar numbers, and house addresses are never required
              and are scrubbed prior to database storage.
            </p>
          </div>
          <button
            type="button"
            onClick={downloadSampleCsv}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Download Sample CSV</span>
          </button>
        </div>

        {!canImport ? (
          <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
            <Lock className="h-4 w-4 text-slate-500" aria-hidden="true" />
            <span>
              CSV upload is restricted to State Administrators and Data Analysts.
            </span>
          </div>
        ) : (
          <div className="flex flex-col gap-3 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 sm:flex-row sm:items-center sm:justify-between">
            <input
              type="file"
              accept=".csv"
              aria-label="Select grievance CSV file for import"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="text-xs text-slate-700 file:mr-3 file:rounded-lg file:border-0 file:bg-navy-900 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
            />
            <button
              type="button"
              disabled={!selectedFile || uploadMutation.isPending}
              onClick={() => selectedFile && uploadMutation.mutate(selectedFile)}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 disabled:opacity-50"
            >
              <Upload className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{uploadMutation.isPending ? 'Validating & Redacting...' : 'Upload & Process CSV'}</span>
            </button>
          </div>
        )}

        <div className="rounded-lg border border-emerald-200 bg-govgreen-50/70 p-3 text-xs text-govgreen-700">
          <div className="flex items-start gap-2">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              <strong>Required CSV Columns:</strong> <code>grievance_id</code>,{' '}
              <code>grievance_description</code>, <code>department</code>, <code>district</code>.
              Optional: <code>block</code>, <code>village_or_ward</code>, <code>scheme_code</code>,{' '}
              <code>status</code>, <code>reopen_indicator</code>, <code>repeat_indicator</code>,{' '}
              <code>resolution_remarks</code>.
            </span>
          </div>
        </div>
      </Card>

      {/* Import Jobs History */}
      <Card>
        <h2 className="mb-3 text-base font-bold text-navy-900">
          Data Import History & Quality Reports
        </h2>
        {jobsLoading ? (
          <LoadingSkeleton rows={2} />
        ) : !importJobs || importJobs.length === 0 ? (
          <p className="text-xs text-slate-600">
            No manual CSV uploads yet in this session. Seeded demonstration records are active; use the sample CSV above to test live ingestion and PII redaction.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 uppercase text-slate-500">
                  <th className="py-2 pr-3">Filename</th>
                  <th className="py-2 pr-3">Total Rows</th>
                  <th className="py-2 pr-3">Valid</th>
                  <th className="py-2 pr-3">Rejected</th>
                  <th className="py-2 pr-3">Duplicates</th>
                  <th className="py-2 pr-3">PII Scrubbed</th>
                  <th className="py-2">Imported At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {importJobs.map((j) => (
                  <tr key={j.id}>
                    <td className="py-2 pr-3 font-semibold text-navy-900">{j.filename}</td>
                    <td className="py-2 pr-3">{j.total_rows}</td>
                    <td className="py-2 pr-3 font-semibold text-govgreen-700">{j.valid_rows}</td>
                    <td className="py-2 pr-3 text-rose-700">{j.rejected_rows}</td>
                    <td className="py-2 pr-3">{j.duplicate_rows}</td>
                    <td className="py-2 pr-3 font-semibold text-tealaccent-700">
                      {j.pii_fields_redacted}
                    </td>
                    <td className="py-2 text-slate-600">{formatDateTime(j.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Model Version & Evaluation Metrics */}
      <Card>
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-navy-900">
          <Cpu className="h-4 w-4 text-tealaccent-700" aria-hidden="true" />
          AI Model Registry & Evaluation Metrics
        </h2>
        {modelsLoading ? (
          <LoadingSkeleton rows={2} />
        ) : (
          <div className="space-y-3">
            {(models || []).map((m) => (
              <div
                key={m.id}
                className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-sm font-bold text-navy-900">
                      {m.version_tag}
                    </span>
                    <span className="ml-2 rounded bg-tealaccent-100 px-2 py-0.5 text-[11px] font-semibold text-tealaccent-700">
                      Provider: {m.provider_name}
                    </span>
                  </div>
                  <span className="text-slate-500">Evaluated: {formatDateTime(m.evaluated_at)}</span>
                </div>
                <p className="mt-2 text-slate-700">
                  <strong>Embedding:</strong> {m.embedding_method} •{' '}
                  <strong>Clustering:</strong> {m.clustering_method}
                </p>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-lg bg-white p-2.5">
                    <span className="text-slate-500">Classification F1</span>
                    <p className="text-base font-bold text-navy-900">
                      {(m.classification_f1 * 100).toFixed(0)}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-white p-2.5">
                    <span className="text-slate-500">Duplicate Precision</span>
                    <p className="text-base font-bold text-navy-900">
                      {(m.duplicate_precision * 100).toFixed(0)}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-white p-2.5">
                    <span className="text-slate-500">Cluster Silhouette</span>
                    <p className="text-base font-bold text-tealaccent-700">
                      {m.cluster_silhouette.toFixed(2)}
                    </p>
                  </div>
                  <div className="rounded-lg bg-white p-2.5">
                    <span className="text-slate-500">Root-Cause Acceptance</span>
                    <p className="text-base font-bold text-govgreen-700">
                      {(m.root_cause_acceptance_rate * 100).toFixed(0)}%
                    </p>
                  </div>
                </div>
                <p className="mt-2 text-slate-600">{m.notes}</p>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
