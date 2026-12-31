import { test, expect } from '@playwright/test';
import { deployed, requireService } from '../support/deployed-endpoints.js';

/**
 * E2E test for the EngineSwitcher UI component.
 *
 * Requires the Visualizer to be running and at least two engine instances
 * registered.  Skipped when RE_REGISTRY_URL is not set or only one instance
 * is available.
 */

const REGISTRY_URL = process.env.RE_REGISTRY_URL ?? '';

interface EngineInstance { id: string; re_url: string; pe_url: string; }

test.describe('EngineSwitcher UI', () => {
  test.skip(() => !REGISTRY_URL, 'RE_REGISTRY_URL not set — skipping engine-switcher UI tests');

  test.beforeEach(async ({ page, request }) => {
    await page.goto(requireService((await deployed(request)).managerFrontend, 'Manager frontend'), { waitUntil: 'networkidle' });
  });

  test('switcher button is visible when multiple instances exist', async ({ page, request }) => {
    // Check instance count first
    const resp = await request.get(REGISTRY_URL);
    const body = await resp.json() as { instances?: EngineInstance[] };
    const count = body.instances?.length ?? 0;
    test.skip(count < 2, `Only ${count} instance(s) — switcher requires 2+`);

    const switcher = page.locator('[title="Switch active engine instance"]');
    await expect(switcher).toBeVisible({ timeout: 10_000 });
  });

  test('dropdown opens and lists instances', async ({ page, request }) => {
    const resp = await request.get(REGISTRY_URL);
    const body = await resp.json() as { instances?: EngineInstance[] };
    const instances = body.instances ?? [];
    test.skip(instances.length < 2, `Only ${instances.length} instance(s)`);

    // Open the switcher
    const switcher = page.locator('[title="Switch active engine instance"]');
    await switcher.click();

    // Scope to the open dropdown, not the page.
    //
    // `page.getByText(inst.id)` matched twice for the active instance: the
    // collapsed switcher button renders its id alongside the dropdown's list
    // item, and Playwright's strict mode rejects a locator resolving to two
    // elements. The CI workflow excluded this spec by name to get past it.
    //
    // Asserting inside the dropdown is also the stronger claim — "listed in the
    // dropdown" rather than "appears somewhere on the page", which the
    // collapsed button alone would have satisfied even if the dropdown were
    // empty.
    const dropdown = page.getByTestId('engine-switcher-dropdown');
    await expect(dropdown).toBeVisible({ timeout: 5_000 });
    for (const inst of instances) {
      await expect(dropdown.getByText(inst.id, { exact: true })).toBeVisible({ timeout: 5_000 });
    }
  });

  // Manager #494 (docs/PER_WINDOW_ENGINE_BINDING.md): switching binds THIS window
  // to the instance (`?instance=<id>`, sent as X-RE-Instance on every
  // engine-facing request) and never POSTs the legacy global selection. Before
  // #494 this test asserted that /api/engines activeId moved, which is now the
  // isolation property inverted.
  test('selecting an instance binds this window to it and leaves the global selection alone', async ({ page, request }) => {
    const resp = await request.get(REGISTRY_URL);
    const body = await resp.json() as { instances?: EngineInstance[] };
    const instances = body.instances ?? [];
    test.skip(instances.length < 2, `Only ${instances.length} instance(s)`);

    const manager = requireService((await deployed(request)).managerBackend, 'Manager backend');
    const beforeEngines = await (await request.get(`${manager}/api/engines`, { ignoreHTTPSErrors: true })).json() as { activeId: string | null };
    const firstActiveId = beforeEngines.activeId;

    // Pick an instance other than the one this window shows now.
    const shown = new URL(page.url()).searchParams.get('instance') ?? firstActiveId;
    const target = instances.find(i => i.id !== shown) ?? instances[1];

    // The bound window's next engine-facing request names the target.
    const boundRequest = page.waitForRequest(r => r.headers()['x-re-instance'] === target.id, { timeout: 15_000 });

    const switcher = page.locator('[title="Switch active engine instance"]');
    await switcher.click();
    await page.getByText(target.id, { exact: true }).first().click();

    await expect(page.locator('[title="Switch active engine instance"]')).toContainText(target.id, { timeout: 8_000 });
    await expect.poll(() => new URL(page.url()).searchParams.get('instance'), { timeout: 8_000 }).toBe(target.id);
    await boundRequest;

    // The switch is window-local: the legacy global selection is unchanged.
    const afterEngines = await (await request.get(`${manager}/api/engines`, { ignoreHTTPSErrors: true })).json() as { activeId: string | null };
    expect(afterEngines.activeId).toBe(firstActiveId);
  });
});
