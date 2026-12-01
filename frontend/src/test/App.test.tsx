import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';

describe('JAN-DRISHTI AI Frontend Core Flows', () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  it('renders login page with permanent DEMO ENVIRONMENT banner and governance guardrail', () => {
    render(<App />);
    expect(screen.getByText(/DEMO ENVIRONMENT/i)).toBeInTheDocument();
    expect(screen.getByText(/^JAN-DRISHTI AI$/i)).toBeInTheDocument();
    expect(
      screen.getByText(/No automated adverse action against citizens or officers/i)
    ).toBeInTheDocument();
  });

  it('validates login form fields with accessible error messages', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: /Sign In to JAN-DRISHTI AI/i }));
    expect(
      await screen.findByText(/Username must be at least 3 characters/i)
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/Password must be at least 6 characters/i)
    ).toBeInTheDocument();
  });

  it('displays server error alert when login fails with invalid credentials', async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        new Response(JSON.stringify({ detail: 'Invalid username or password.' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        })
      )
    );
    render(<App />);

    await user.type(screen.getByLabelText(/Official Username/i), 'state.admin');
    await user.type(screen.getByLabelText(/Password/i), 'WrongPassword');
    await user.click(screen.getByRole('button', { name: /Sign In to JAN-DRISHTI AI/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Invalid username or password/i);
  });

  it('switches interface text between English and Hindi', async () => {
    const user = userEvent.setup();
    render(<App />);

    const langButton = screen.getByRole('button', { name: /हिन्दी/i });
    await user.click(langButton);
    expect(await screen.findByText(/^जन-दृष्टि AI$/i)).toBeInTheDocument();
    expect(
      screen.getByText(/अधिकारी एवं विश्लेषक लॉगिन/i)
    ).toBeInTheDocument();
  });

  it('logs in via mocked API, navigates to Root-Cause Engine, and renders provenance labels', async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/auth/login')) {
        return new Response(
          JSON.stringify({
            access_token: 'mock-jwt',
            token_type: 'bearer',
            csrf_token: 'mock-csrf',
            demo_mode: true,
            user: {
              id: 'u1',
              username: 'state.admin',
              full_name: 'Ananya Deshmukh (IAS)',
              email: 'admin@mp.demo.gov.in',
              role: 'state_admin',
              role_display_name: 'State Administrator',
              department_id: null,
              department_name: null,
              district_id: null,
              district_name: null,
              permissions: ['dashboard:read', 'root_cause:read', 'root_cause:review'],
            },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/reference-data')) {
        return new Response(
          JSON.stringify({ departments: [], districts: [], categories: [], demo_mode: true }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/clusters')) {
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/dashboard/overview')) {
        return new Response(
          JSON.stringify({
            provenance_notice: 'DEMONSTRATION DATA',
            is_demo_data: true,
            kpis: [
              {
                key: 'total_grievances',
                label: 'Total Grievances Analysed',
                value: 977,
                unit: 'records',
                delta_label: null,
                definition: 'Total records',
                calculation_method: 'COUNT(*)',
                provenance: 'DEMO DATA',
              },
            ],
            trends: [],
            department_distribution: [],
            district_concentration: [],
            top_recurring_problems: [],
            emerging_alerts: [],
            intervention_performance: {
              initiated: 3,
              in_progress: 1,
              completed: 2,
              completion_rate_pct: 66.7,
              avg_repeat_change_pct: -68.0,
            },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/root-causes')) {
        return new Response(
          JSON.stringify([
            {
              id: 'h1',
              cluster_id: 'c1',
              cluster_code: 'CLU-SEHORE-PHE-01',
              cluster_title: 'Irregular Drinking-Water Supply',
              department_id: 'd1',
              department_name: 'Public Health Engineering',
              district_id: 'dist1',
              district_name: 'Sehore (Demo Focus)',
              hypothesis_title: 'Pumping infrastructure malfunction',
              hypothesis_description: '420 complaints over 60 days across 12 villages.',
              root_cause_category: 'Pumping Infrastructure Malfunction',
              related_complaint_count: 420,
              geographic_concentration: 'Sehore — 12 villages',
              time_period_label: 'Last 60 days',
              confidence_score: 0.83,
              confidence_label: 'High',
              confidence_interpretation: 'Requires field verification.',
              verification_status: 'pending_verification',
              provenance_label: 'AI-generated hypothesis',
              suggested_verification_steps: ['Inspect intake pump'],
              evidence_items: [],
              reviews: [],
              is_demo_data: true,
              updated_at: new Date().toISOString(),
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(JSON.stringify({ detail: 'Not found' }), {
        status: 404,
        headers: { 'Content-Type': 'application/json' },
      });
    });

    vi.stubGlobal('fetch', fetchMock);
    render(<App />);

    await user.type(screen.getByLabelText(/Official Username/i), 'state.admin');
    await user.type(screen.getByLabelText(/Password/i), 'JanDrishti#Demo2026');
    await user.click(screen.getByRole('button', { name: /Sign In to JAN-DRISHTI AI/i }));

    expect(
      await screen.findByRole('heading', { name: /Executive Intelligence Dashboard/i })
    ).toBeInTheDocument();
    expect(screen.getByText('977')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Root-Cause Engine/i }));
    await waitFor(() => {
      expect(screen.getByText(/Pumping infrastructure malfunction/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText(/AI-generated hypothesis/i).length).toBeGreaterThanOrEqual(1);
  });
});
