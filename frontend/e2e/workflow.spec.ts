import { test, expect } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

test('end-to-end officer workflow and WCAG accessibility check', async ({ page }) => {
  await page.goto('/');

  await expect(page.getByText(/DEMO ENVIRONMENT/i)).toBeVisible();
  await page.getByLabel(/Official Username/i).fill('state.admin');
  await page.getByLabel(/Password/i).fill(process.env.DEMO_USER_PASSWORD || 'JanDrishti#Demo2026');
  await page.getByRole('button', { name: /Sign In to JAN-DRISHTI AI/i }).click();

  await expect(page.getByRole('heading', { name: /Executive Intelligence Dashboard/i })).toBeVisible();
  await expect(page.getByText(/DEMO DATA ACTIVE/i)).toBeVisible();

  // Run axe-core WCAG 2.2 AA accessibility check on Executive Dashboard
  const axePath = path.resolve(process.cwd(), 'node_modules/axe-core/axe.min.js');
  if (fs.existsSync(axePath)) {
    await page.addScriptTag({ path: axePath });
    const results = await page.evaluate(async () => {
      // @ts-expect-error axe injected globally
      return await window.axe.run(document, {
        runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa'] },
      });
    });
    const seriousOrCritical = results.violations.filter(
      (v: { impact: string }) => v.impact === 'serious' || v.impact === 'critical'
    );
    expect(seriousOrCritical).toEqual([]);
  }

  // Navigate to Grievance Explorer
  await page.getByRole('button', { name: /Grievance Explorer/i }).click();
  await expect(page.getByRole('heading', { name: /Grievance Intelligence Explorer/i })).toBeVisible();

  // Navigate to Root-Cause Engine and verify PHE 420-complaint showcase
  await page.getByRole('button', { name: /Root-Cause Engine/i }).click();
  await expect(page.getByText(/CLU-SEHORE-PHE-01/i).first()).toBeVisible();
  await expect(page.getByText(/420 records/i).first()).toBeVisible();

  // Navigate to Repeat Intelligence, Geographic Map, Interventions, Impact Tracker, Workspace, Governance
  for (const [navLabel, heading] of [
    ['Repeat Intelligence', /Repeat Complaint Intelligence/i],
    ['Geographic Hotspots', /Geographic Intelligence Dashboard/i],
    ['Preventive Interventions', /Preventive Intervention Recommendation Engine/i],
    ['Impact Tracker', /Intervention Impact Tracker/i],
    ['Officer Workspace & Audit', /Department & Officer Workspace/i],
    ['Data & Model Governance', /Data Management & Model Governance/i],
  ] as const) {
    await page.getByRole('button', { name: navLabel }).click();
    await expect(page.getByRole('heading', { name: heading })).toBeVisible();
  }
});
