import { describe, expect, it } from 'vitest';
import { html, raw } from './components/ui/html';
import { SYNTHETIC_STATE, createInitialUiState } from './data/fixtures';
import { applyRouteToUi, buildHash, parseHash, routeFromUi } from './router';
import { renderProductCatalog } from './screens/catalog';
import { renderCommandCenter } from './screens/command';
import { renderDecisions } from './screens/decisions';
import { renderFinancials } from './screens/financials';
import { renderMemory } from './screens/memory';
import { renderPersonas } from './screens/personas';
import { renderProductPipeline } from './screens/pipeline';
import { renderStorefrontAeo } from './screens/storefront';
import { renderAgentWorkforce } from './screens/workforce';
import { createActions } from './state/actions';
import { parseImportedJson, serializeOsState } from './state/persistence';
import { createStore } from './state/store';

describe('html safe escaping', () => {
  it('escapes interpolated script tags and quotes', () => {
    const payload = `<script>alert("xss")</script>'`;
    const rendered = html`<p>${payload}</p>`.value;
    expect(rendered).toBe(
      '<p>&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;&#39;</p>',
    );
  });

  it('allows explicit raw() trusted markup', () => {
    expect(html`<div>${raw('<span>ok</span>')}</div>`.value).toBe(
      '<div><span>ok</span></div>',
    );
  });
});

describe('synthetic fixtures guardrail', () => {
  it('marks fixture state as synthetic and contains no 10-digit Etsy listing IDs', () => {
    expect(SYNTHETIC_STATE.meta.synthetic).toBe(true);
    const json = JSON.stringify(SYNTHETIC_STATE);
    const tenDigitIds = json.match(/\b\d{10}\b/g);
    expect(tenDigitIds).toBeNull();
  });
});

describe('router', () => {
  it('parses deep links for agents and responsibilities', () => {
    const route = parseHash('#/workforce/agent-seo-marketplace/RESP-SEO-1');
    expect(route).toEqual({
      screen: 'workforce',
      param1: 'agent-seo-marketplace',
      param2: 'RESP-SEO-1',
    });
    const ui = createInitialUiState();
    applyRouteToUi(route, ui);
    expect(ui.activeScreen).toBe('workforce');
    expect(ui.selectedAgentId).toBe('agent-seo-marketplace');
    expect(ui.selectedRespId).toBe('RESP-SEO-1');
    expect(buildHash(routeFromUi(ui))).toBe(
      '#/workforce/agent-seo-marketplace/RESP-SEO-1',
    );
  });

  it('maps hidden legacy routes onto their parent screens', () => {
    const ui = createInitialUiState();
    applyRouteToUi(parseHash('#/loop'), ui);
    expect(ui.activeScreen).toBe('decisions');
    expect(ui.decisionsSubTab).toBe('log');

    applyRouteToUi(parseHash('#/curriculum'), ui);
    expect(ui.activeScreen).toBe('pipeline');
    expect(ui.pipelineSubTab).toBe('studio');

    applyRouteToUi(parseHash('#/listing/SKU-DEMO-001'), ui);
    expect(ui.activeScreen).toBe('catalog');
    expect(ui.catalogDetailTab).toBe('diff');
    expect(ui.selectedCatalogSkuId).toBe('SKU-DEMO-001');

    const ui2 = createInitialUiState();
    applyRouteToUi(parseHash('#/listing'), ui2, 'SKU-DEMO-001');
    expect(ui2.activeScreen).toBe('catalog');
    expect(ui2.catalogDetailTab).toBe('diff');
    expect(ui2.selectedCatalogSkuId).toBe('SKU-DEMO-001');
  });
});

describe('persistence', () => {
  it('round-trips serialized OS state', () => {
    const text = serializeOsState(SYNTHETIC_STATE);
    const parsed = parseImportedJson(text);
    expect(parsed.ok).toBe(true);
    if (parsed.ok) {
      expect(parsed.state.agents.length).toBe(SYNTHETIC_STATE.agents.length);
      expect(parsed.state.meta.synthetic).toBe(true);
    }
  });

  it('accepts legacy v13 snapshots including loopStage and skuTriageFilter', () => {
    const legacy = {
      activeScreen: 'workforce',
      loopStage: 'measure',
      skuTriageFilter: 'ALL',
      monthlyRevenue: 310,
      agents: SYNTHETIC_STATE.agents,
    };
    const parsed = parseImportedJson(JSON.stringify(legacy));
    expect(parsed.ok).toBe(true);
    if (parsed.ok) {
      expect(parsed.state.monthlyRevenue).toBe(310);
      expect(parsed.state.meta.synthetic).toBe(false);
    }
  });

  it('rejects malformed JSON and unknown top-level keys', () => {
    expect(parseImportedJson('{bad json').ok).toBe(false);
    expect(parseImportedJson(JSON.stringify({ unknownKey: 123 })).ok).toBe(false);
    expect(parseImportedJson(JSON.stringify({ agents: 'not-an-array' })).ok).toBe(false);
  });
});

describe('actions', () => {
  it('promotes a discovery candidate into Stage 1 pipeline', () => {
    const store = createStore(SYNTHETIC_STATE, createInitialUiState());
    const actions = createActions(store);
    const before = store.getData().pipelineItems.length;
    const title = actions.promoteDiscovery('DISC-01');
    expect(title).toBeTruthy();
    expect(store.getData().pipelineItems.length).toBe(before + 1);
    expect(store.getData().pipelineItems[0]?.stage).toBe(1);
    expect(store.getData().discoveryCandidates.find((c) => c.id === 'DISC-01')?.promoted).toBe(true);
  });

  it('approves a pending gate and logs it in decisionLog', () => {
    const store = createStore(SYNTHETIC_STATE, createInitialUiState());
    const actions = createActions(store);
    const gateId = store.getData().decisions[0]!.id;
    const pendingBefore = store.getData().decisions.filter((d) => d.status === 'Pending').length;
    actions.decideGate(gateId, 'Approved');
    expect(store.getData().decisions.filter((d) => d.status === 'Pending').length).toBe(
      pendingBefore - 1,
    );
    expect(store.getData().decisionLog.some((l) => l.id === gateId && l.status === 'Approved')).toBe(
      true,
    );
  });

  it('enforces Queue 1 WIP cap of 2', () => {
    const store = createStore(SYNTHETIC_STATE, createInitialUiState());
    const actions = createActions(store);
    const res = actions.moveQueueItem('INIT-000003', -1);
    expect(res.ok).toBe(false);
  });

  it('resets state back to synthetic baseline', () => {
    const store = createStore(SYNTHETIC_STATE, createInitialUiState());
    const actions = createActions(store);
    actions.advancePillar('P1');
    actions.resetAll();
    expect(store.getData().strategyPillars[0]?.pct).toBe(SYNTHETIC_STATE.strategyPillars[0]?.pct);
  });
});

describe('screen render smoke tests', () => {
  it('renders all 9 screens and sub-views without throwing', () => {
    const data = SYNTHETIC_STATE;
    const ui = createInitialUiState();
    const cmdHtml = renderCommandCenter(data, ui).value;
    expect(cmdHtml).toContain('CEO Command Center');
    expect(cmdHtml).toContain('Overall Conversion Performance');
    expect(renderCommandCenter(data, { ...ui, selectedPillarId: 'P1' }).value).toContain('Why This Priority Matters');
    expect(renderDecisions(data, ui).value).toContain('Pending Approvals');
    expect(renderDecisions(data, { ...ui, decisionsSubTab: 'log' }).value).toContain('Decision Log');
    expect(renderProductCatalog(data, ui).value).toContain('Product Catalog');
    expect(renderProductCatalog(data, { ...ui, selectedCatalogSkuId: 'SKU-DEMO-001' }).value).toContain('Visual &amp; Mockup Improvements');
    expect(renderProductCatalog(data, { ...ui, selectedCatalogSkuId: 'SKU-DEMO-001', catalogDetailTab: 'diff' }).value).toContain('10-Slot Crop');
    expect(renderProductPipeline(data, ui).value).toContain('Product Pipeline');
    expect(renderProductPipeline(data, { ...ui, selectedDiscoveryId: 'DISC-01' }).value).toContain('4. Keyword &amp; Hard-Filter Check');
    expect(renderProductPipeline(data, { ...ui, selectedPipelineStage: 2, selectedPipelineItemId: 'PIP-02' }).value).toContain('Launch Readiness Gate Checklist');
    expect(renderProductPipeline(data, { ...ui, pipelineSubTab: 'studio' }).value).toContain('100-Point Opportunity Rubric');
    expect(renderAgentWorkforce(data, ui).value).toContain('Workforce &amp; System');
    expect(renderAgentWorkforce(data, { ...ui, workforceSubTab: 'queues' }).value).toContain('Queue 1');
    expect(renderAgentWorkforce(data, { ...ui, workforceSubTab: 'automations' }).value).toContain('Automations');
    expect(renderAgentWorkforce(data, { ...ui, workforceSubTab: 'memory' }).value).toContain('Memory &amp; GitHub Sync');
    expect(renderAgentWorkforce(data, { ...ui, selectedAgentId: 'agent-chief-of-staff' }).value).toContain('Complete List of Responsibilities');
    expect(renderAgentWorkforce(data, { ...ui, selectedAgentId: 'agent-chief-of-staff', selectedRespId: 'RESP-COS-1' }).value).toContain('Executable Query / System Prompt');
    expect(renderPersonas(data, ui).value).toContain('Customer Personas');
    expect(renderStorefrontAeo(data, ui).value).toContain('AEO &amp; Customer Research Hub');
    expect(renderStorefrontAeo(data, { ...ui, aeoSubTab: 'qa' }).value).toContain('Buyer-Question');
    expect(renderStorefrontAeo(data, { ...ui, aeoSubTab: 'entity' }).value).toContain('Product Claim Boundary Matrix');
    expect(renderStorefrontAeo(data, { ...ui, aeoSubTab: 'personas' }).value).toContain('Customer Personas');
    expect(renderStorefrontAeo(data, { ...ui, aeoSubTab: 'gate' }).value).toContain('AI Provenance Gate');
    expect(renderFinancials(data).value).toContain('Financials &amp; Unit Economics');
    expect(renderMemory(data, ui).value).toContain('Memory &amp; GitHub Sync');
  });

  it('redirects legacy standalone routes and tracks Faceless Marketing as Shelved', () => {
    const ui = createInitialUiState();
    applyRouteToUi(parseHash('#/financials'), ui);
    expect(ui.activeScreen).toBe('command');
    expect(ui.commandSubTab).toBe('financials');

    applyRouteToUi(parseHash('#/memory'), ui);
    expect(ui.activeScreen).toBe('workforce');
    expect(ui.workforceSubTab).toBe('memory');

    applyRouteToUi(parseHash('#/personas'), ui);
    expect(ui.activeScreen).toBe('storefront');
    expect(ui.aeoSubTab).toBe('personas');

    const fm = cloneData(SYNTHETIC_STATE).agents.find((a) => a.id === 'agent-faceless-marketing');
    expect(fm?.status).toBe('Shelved');
  });

  it('logs AEO observations and cycles claim statuses cleanly', () => {
    const { store, actions } = createTestSetup();
    const before = store.getState().aeoObservations.length;
    actions.logAeoObservation({
      engine: 'ChatGPT',
      surfaceMode: 'General Web Search',
      runType: 'Independent Discovery',
      audience: 'Parent',
      market: 'US',
      skuId: 'SKU-DEMO-001',
      prompt: 'Test unbranded query',
      outcome: 'Target Item Link',
      returnedUrlOrId: 'DEMO-TEST-001',
      factualErrors: 'None',
      checkoutEligible: 'Unknown',
    });
    expect(store.getState().aeoObservations.length).toBe(before + 1);
    actions.setClaimStatus('CLM-04', 'Supported');
    expect(store.getState().aeoClaimEvidence.find((c) => c.id === 'CLM-04')?.status).toBe('Supported');
  });

  it('tracks Financials spend freeze triggers, sprint hours, and Etsy unit economics', () => {
    const { store, actions } = createTestSetup();
    const ui = createInitialUiState();
    expect(renderFinancials(store.getState(), { ...ui, financialsSubTab: 'sprints' }).value).toContain('90-Day Sprint Timeline');
    expect(renderFinancials(store.getState(), { ...ui, financialsSubTab: 'economics' }).value).toContain('Etsy Fee Waterfall');
    expect(renderFinancials(store.getState(), { ...ui, financialsSubTab: 'budget' }).value).toContain('Spend &amp; Tooling Ledger');

    actions.adjustSprintHours('sp1', 2);
    expect(store.getState().sprints.find((s) => s.id === 'sp1')?.hoursLogged).toBe(12);

    actions.addSpendEntry({
      category: 'VA',
      description: 'Extra audit batch',
      amount: 70,
      status: 'Approved',
    });
    expect(store.getState().vaSpendActual).toBe(90);
  });

  it('enforces pipeline gates, pushes AEO diffs to catalog, and tracks dirtyCount', () => {
    const { store, actions } = createTestSetup();
    expect(store.getDirtyCount()).toBe(0);
    // PIP-02 starts in Stage 2 or 3; ensure unchecked item blocks forward advance
    const item = store.getData().pipelineItems[0];
    item.stage = 4;
    item.checks.qa = false;
    expect(actions.getMissingPipelineChecks(item.id)).toContain('Educational QA (>=95%)');
    expect(actions.movePipelineStage(item.id, 1)).toBeNull();
    expect(actions.movePipelineStage(item.id, 1, true)).toBe(5);
    expect(store.getDirtyCount()).toBeGreaterThan(0);

    const push = actions.pushAeoToCatalog('AEO-02');
    expect(push.ok).toBe(true);
    expect(store.getData().listingDiffs.some((d) => d.id === 'LD-AEO-AEO-02')).toBe(true);

    store.markClean();
    expect(store.getDirtyCount()).toBe(0);
  });
});
