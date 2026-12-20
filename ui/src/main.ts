import './styles/tokens.css';
import './styles/components.css';

import {
  createIcons,
  Database,
  Download,
  Kanban,
  LayoutDashboard,
  Menu,
  Network,
  Package,
  ShieldCheck,
  Store,
  TrendingUp,
  Upload,
  Users,
  X,
} from 'lucide';

import {
  closeMobileDrawer,
  openMobileDrawer,
  renderMobileTopBar,
  renderSidebar,
  renderSyntheticBanner,
} from './components/shell/Sidebar';
import { html } from './components/ui/html';
import { closeModal, copyText, openModal, showToast } from './components/ui/overlays';
import { Pill } from './components/ui/pill';
import { applyRouteToUi, buildHash, parseHash, routeFromUi } from './router';
import { renderProductCatalog } from './screens/catalog';
import { renderCommandCenter } from './screens/command';
import { renderDecisions } from './screens/decisions';
import { renderFinancials } from './screens/financials';
import { renderMemory } from './screens/memory';
import { renderPersonas } from './screens/personas';
import { renderProductPipeline } from './screens/pipeline';
import { buildJsonLdDraft, renderStorefrontAeo } from './screens/storefront';
import { renderAgentWorkforce } from './screens/workforce';
import { createActions } from './state/actions';
import { parseImportedJson, serializeOsState } from './state/persistence';
import { createStore } from './state/store';
import type {
  AeoClaimStatus,
  AeoEngine,
  AeoOutcome,
  AeoReadAloudChecks,
  AeoRunType,
  AutonomyTier,
  DecisionLogEntry,
  ListingDiff,
  PendingDecision,
  PipelineChecks,
  ScreenId,
  UiState,
} from './types/domain';

const LUCIDE_ICONS = {
  LayoutDashboard,
  ShieldCheck,
  Package,
  Kanban,
  Network,
  Users,
  Store,
  TrendingUp,
  Database,
  Menu,
  X,
  Download,
  Upload,
};

const store = createStore();
const actions = createActions(store);

let lastSyncedHash = '';

function syncHashFromUi(ui: UiState): void {
  const next = buildHash(routeFromUi(ui));
  if (window.location.hash !== next) {
    lastSyncedHash = next;
    window.history.replaceState(null, '', next);
  }
}

function renderActiveScreen(): string {
  const { data, ui } = store.getSnapshot();
  switch (ui.activeScreen) {
    case 'command':
      return renderCommandCenter(data, ui).value;
    case 'decisions':
      return renderDecisions(data, ui).value;
    case 'catalog':
      return renderProductCatalog(data, ui).value;
    case 'pipeline':
      return renderProductPipeline(data, ui).value;
    case 'workforce':
      return renderAgentWorkforce(data, ui).value;
    case 'personas':
      return renderPersonas(data, ui).value;
    case 'storefront':
      return renderStorefrontAeo(data, ui).value;
    case 'financials':
      return renderFinancials(data).value;
    case 'memory':
      return renderMemory(data, ui).value;
    default:
      return renderCommandCenter(data, ui).value;
  }
}

function render(): void {
  const { data, ui } = store.getSnapshot();
  const topBar = document.getElementById('mobileTopBar');
  const sidebar = document.getElementById('sidebar');
  const banner = document.getElementById('syntheticBanner');
  const app = document.getElementById('appContent');

  // Preserve active text input focus & caret across full re-renders.
  const activeEl = document.activeElement as HTMLInputElement | null;
  const activeInputKey = activeEl?.dataset?.input ?? null;
  const selStart = activeEl && typeof activeEl.selectionStart === 'number' ? activeEl.selectionStart : null;

  if (topBar) topBar.innerHTML = renderMobileTopBar().value;
  if (sidebar) sidebar.innerHTML = renderSidebar(data, ui, store.getDirtyCount()).value;
  if (banner) banner.innerHTML = renderSyntheticBanner(data).value;
  if (app) app.innerHTML = renderActiveScreen();

  createIcons({ icons: LUCIDE_ICONS });
  syncHashFromUi(ui);

  if (activeInputKey && app) {
    const restored = app.querySelector<HTMLInputElement>(`[data-input="${activeInputKey}"]`);
    if (restored) {
      restored.focus();
      if (selStart !== null && restored.type === 'text') {
        restored.setSelectionRange(selStart, selStart);
      }
    }
  }
}

function openExportModal(): void {
  const json = serializeOsState(store.getData());
  openModal({
    title: 'Export Phonics Planet OS State (JSON)',
    body: html`
      <p class="text-xs text-ink-2">Download or copy this JSON snapshot. Store real business datasets in Google Drive, never in GitHub.</p>
      <pre class="p-3 rounded-xl bg-paper border border-stone text-[11px] overflow-x-auto max-h-72">${json}</pre>
    `,
    footer: html`
      <button type="button" data-modal-action="download-json" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-outline">Download .json</button>
      <button type="button" data-modal-action="copy-json" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Copy JSON</button>
    `,
    onMount(root) {
      root.querySelector('[data-modal-action="copy-json"]')?.addEventListener('click', () => {
        copyText(json);
        closeModal();
      });
      root.querySelector('[data-modal-action="download-json"]')?.addEventListener('click', () => {
        const blob = new Blob([json], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'phonics_planet_os_state.json';
        a.click();
        URL.revokeObjectURL(url);
        showToast('Exported phonics_planet_os_state.json');
        closeModal();
      });
    },
  });
}

function triggerImportPicker(): void {
  const input = document.getElementById('importStateFileInput') as HTMLInputElement | null;
  if (input) {
    input.value = '';
    input.click();
  }
}

function openAddDiscoveryModal(): void {
  openModal({
    title: 'Score New Product Discovery Opportunity',
    body: html`
      <div class="space-y-2.5 text-xs">
        <input id="discTitleIn" type="text" placeholder="Product Idea (e.g. Vowel Teams Blending Pack)" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <input id="discPainIn" type="text" placeholder="1. Customer Pain (Persona + code)" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <input id="discPastIn" type="text" placeholder="2. Past Success Proof" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <input id="discCompIntelIn" type="text" placeholder="3. Competitor Gap" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
          <input id="discKwIn" type="text" placeholder="Keyword" class="px-2.5 py-2 rounded-lg border border-stone" />
          <input id="discSearchIn" type="number" value="320" placeholder="Searches/mo" class="px-2.5 py-2 rounded-lg border border-stone" />
          <input id="discClicksIn" type="number" value="240" placeholder="Clicks/mo" class="px-2.5 py-2 rounded-lg border border-stone" />
          <input id="discCompNumIn" type="number" value="3500" placeholder="Competition" class="px-2.5 py-2 rounded-lg border border-stone" />
        </div>
        <p class="text-[11px] text-ink-2">Hard-exclusion rule flags Competition &gt; 12,000 or Searches &lt; 40 &amp; Clicks &lt; 35.</p>
      </div>
    `,
    footer: html`<button type="button" id="saveDiscBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Validate &amp; Add Opportunity</button>`,
    onMount(root) {
      root.querySelector('#saveDiscBtn')?.addEventListener('click', () => {
        const val = (id: string) => (root.querySelector<HTMLInputElement>(`#${id}`)?.value ?? '').trim();
        const title = val('discTitleIn');
        if (!title) {
          showToast('Enter a product idea title', 'error');
          return;
        }
        const res = actions.addDiscovery({
          title,
          customerPain: val('discPainIn'),
          pastSuccess: val('discPastIn'),
          competitorIntel: val('discCompIntelIn'),
          keyword: val('discKwIn'),
          searches: parseInt(val('discSearchIn'), 10) || 0,
          clicks: parseInt(val('discClicksIn'), 10) || 0,
          competition: parseInt(val('discCompNumIn'), 10) || 0,
        });
        closeModal();
        showToast(res.passed ? `Added (${res.score}/100 — Passed filters)` : 'Added but excluded by hard filter');
      });
    },
  });
}

function openAddPipelineModal(): void {
  openModal({
    title: 'Add New Product to Pipeline',
    body: html`
      <div class="space-y-3 text-xs">
        <input id="pipTitleIn" type="text" placeholder="Product title" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <div class="grid grid-cols-2 gap-2">
          <select id="pipTierIn" class="px-3 py-2 rounded-lg border border-stone bg-surface">
            <option value="Tier 1 Entry">Tier 1 Entry</option>
            <option value="Tier 2 Toolkit" selected>Tier 2 Toolkit</option>
            <option value="Tier 3 Bundle">Tier 3 Bundle</option>
          </select>
          <input id="pipPriceIn" type="number" step="0.5" value="15" placeholder="Target Price ($)" class="px-3 py-2 rounded-lg border border-stone" />
        </div>
        <div class="grid grid-cols-2 gap-2">
          <input id="pipRubricIn" type="number" max="100" value="85" placeholder="Rubric Score (/100)" class="px-3 py-2 rounded-lg border border-stone" />
          <input id="pipLiftIn" type="text" value="+$800 Yr-1 (est.)" placeholder="Modeled Lift" class="px-3 py-2 rounded-lg border border-stone" />
        </div>
      </div>
    `,
    footer: html`<button type="button" id="savePipBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Add to Stage 1</button>`,
    onMount(root) {
      root.querySelector('#savePipBtn')?.addEventListener('click', () => {
        const val = (id: string) => (root.querySelector<HTMLInputElement | HTMLSelectElement>(`#${id}`)?.value ?? '').trim();
        const title = val('pipTitleIn');
        if (!title) {
          showToast('Enter a product title', 'error');
          return;
        }
        actions.addPipelineItem({
          title,
          tier: val('pipTierIn'),
          price: parseFloat(val('pipPriceIn')) || 15,
          rubricScore: parseInt(val('pipRubricIn'), 10) || 80,
          lift: val('pipLiftIn'),
        });
        closeModal();
        showToast('New product added to Stage 1 Pipeline');
      });
    },
  });
}

function openPipelineChecklistModal(itemId: string): void {
  const item = store.getData().pipelineItems.find((x) => x.id === itemId);
  if (!item) return;
  const labels: Array<[keyof PipelineChecks, string]> = [
    ['spec', 'Standards-Aligned Curriculum Spec + 0 Overlap'],
    ['pdfs', 'US Letter (8.5×11) + A4 Dual Print PDFs'],
    ['guide', 'Human-Authored Adult Quick-Start Guide'],
    ['qa', 'Educational QA (>=95% Decodability + Preflight)'],
    ['media', '10 Static Gallery Slots + Real Previews (Video Opt. / Shelved)'],
    ['legal', 'Non-Affiliation Disclaimer Embedded'],
  ];
  openModal({
    title: `Launch Readiness Checklist — ${item.title}`,
    body: html`
      <div class="space-y-2 text-xs">
        <p class="text-ink-2">Toggle gates as each deliverable is verified before manual publishing:</p>
        ${labels.map(
          ([key, label]) => html`
            <label class="flex items-center gap-3 p-3 rounded-xl border border-stone bg-cream cursor-pointer">
              <input type="checkbox" data-pip-check="${key}" ${item.checks[key] ? 'checked' : ''} class="accent-sage w-4 h-4" />
              <span class="font-medium">${label}</span>
            </label>
          `,
        )}
      </div>
    `,
    onMount(root) {
      root.querySelectorAll<HTMLInputElement>('[data-pip-check]').forEach((cb) => {
        cb.addEventListener('change', () => {
          const key = cb.dataset.pipCheck as keyof PipelineChecks;
          actions.togglePipelineCheck(item.id, key, cb.checked);
        });
      });
    },
  });
}

function openLogDecisionModal(): void {
  openModal({
    title: 'Log New Decision',
    body: html`
      <div class="space-y-3 text-xs">
        <input id="dlogTitleIn" type="text" placeholder="Decision title" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <div class="grid grid-cols-2 gap-2">
          <select id="dlogGateIn" class="px-3 py-2 rounded-lg border border-stone bg-surface">
            <option value="Publishing">Publishing Gate</option>
            <option value="Commercial">Commercial Gate</option>
            <option value="Product">Product Gate</option>
            <option value="Tech">Tech Gate</option>
            <option value="Risk">Risk Gate</option>
          </select>
          <select id="dlogStatusIn" class="px-3 py-2 rounded-lg border border-stone bg-surface">
            <option value="Approved">Approved</option>
            <option value="Deployed">Deployed</option>
            <option value="Pending">Pending</option>
            <option value="Deferred">Deferred</option>
          </select>
        </div>
        <textarea id="dlogRatIn" rows="2" placeholder="Owner rationale or change comments..." class="w-full px-3 py-2 rounded-lg border border-stone"></textarea>
        <input id="dlogOutIn" type="text" placeholder="Expected or measured outcome" class="w-full px-3 py-2 rounded-lg border border-stone" />
      </div>
    `,
    footer: html`<button type="button" id="saveDlogBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Save to Decision Log</button>`,
    onMount(root) {
      root.querySelector('#saveDlogBtn')?.addEventListener('click', () => {
        const val = (id: string) =>
          (root.querySelector<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>(`#${id}`)?.value ?? '').trim();
        const title = val('dlogTitleIn');
        if (!title) {
          showToast('Enter a decision title', 'error');
          return;
        }
        actions.logDecision({
          title,
          gate: val('dlogGateIn'),
          status: val('dlogStatusIn') as DecisionLogEntry['status'],
          rationale: val('dlogRatIn'),
          outcome: val('dlogOutIn'),
        });
        closeModal();
        showToast('Decision added to Decision Log');
      });
    },
  });
}

function openAddQueueModal(): void {
  const specialists = store.getData().agents.filter((a) => a.role !== 'Orchestrator');
  openModal({
    title: 'Add Controlled Queue Task',
    body: html`
      <div class="space-y-2.5 text-xs">
        <input id="qTitleIn" type="text" placeholder="Initiative title" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <div class="grid grid-cols-2 gap-2">
          <select id="qAgentIn" class="px-2.5 py-2 rounded-lg border border-stone bg-surface">
            ${specialists.map((a) => html`<option value="${a.name}">${a.name}</option>`)}
          </select>
          <select id="qPrioIn" class="px-2.5 py-2 rounded-lg border border-stone bg-surface">
            <option value="P1">P1 — Critical</option>
            <option value="P2" selected>P2 — High</option>
            <option value="P3">P3 — Normal</option>
          </select>
        </div>
        <p class="text-[11px] text-ink-2">New tasks enter Queue 2 to protect the Queue 1 2/2 WIP cap.</p>
      </div>
    `,
    footer: html`<button type="button" id="saveQueueBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Add to Queue 2</button>`,
    onMount(root) {
      root.querySelector('#saveQueueBtn')?.addEventListener('click', () => {
        const val = (id: string) =>
          (root.querySelector<HTMLInputElement | HTMLSelectElement>(`#${id}`)?.value ?? '').trim();
        const title = val('qTitleIn');
        if (!title) {
          showToast('Enter a task title', 'error');
          return;
        }
        actions.addQueueItem(title, val('qAgentIn'), val('qPrioIn'));
        closeModal();
        showToast('Task added to Queue 2');
      });
    },
  });
}

function openLogEvidenceModal(): void {
  const personaId = store.getUi().selectedPersonaId;
  if (!personaId) return;
  openModal({
    title: 'Log Field Evidence',
    body: html`
      <div class="space-y-3 text-xs">
        <p class="text-ink-2">Add an observation to persona <b>${personaId}</b>.</p>
        <input id="evCodeInput" type="text" placeholder="Pain Code (e.g. CP-10)" class="w-full px-3 py-2 rounded-lg border border-stone" />
        <input id="evLabelInput" type="text" placeholder="Observed pain or quote summary..." class="w-full px-3 py-2 rounded-lg border border-stone" />
      </div>
    `,
    footer: html`<button type="button" id="saveEvBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Save Record</button>`,
    onMount(root) {
      root.querySelector('#saveEvBtn')?.addEventListener('click', () => {
        const code = (root.querySelector<HTMLInputElement>('#evCodeInput')?.value ?? '').trim();
        const label = (root.querySelector<HTMLInputElement>('#evLabelInput')?.value ?? '').trim();
        actions.logEvidence(personaId, code, label);
        closeModal();
        showToast(`Logged ${code || 'CP-NEW'} to ${personaId}`);
      });
    },
  });
}

function handleAction(action: string, target: HTMLElement): void {
  const id = target.dataset.id ?? '';
  const value = target.dataset.value ?? '';

  switch (action) {
    case 'goto-screen': {
      const route = parseHash(`#/${value}`);
      const flagshipId = store.getData().catalogProducts[0]?.id ?? null;
      store.updateUi((ui) => applyRouteToUi(route, ui, flagshipId));
      return;
    }
    case 'set-touchpoint':
      store.updateUi((ui) => {
        ui.touchpoint = value as UiState['touchpoint'];
      });
      return;
    case 'filter-engine':
      store.updateUi((ui) => {
        ui.engineFilter = value;
      });
      return;
    case 'advance-pillar': {
      const pct = actions.advancePillar(id);
      if (pct !== null) showToast(`Pillar updated to ${pct}%`);
      return;
    }
    case 'adjust-pillar': {
      const delta = parseInt(value, 10) || 0;
      const pct = actions.advancePillar(id, delta);
      if (pct !== null) showToast(`Priority updated to ${pct}%`);
      return;
    }
    case 'open-pillar':
      store.updateUi((ui) => {
        ui.activeScreen = 'command';
        ui.selectedPillarId = id || null;
      });
      return;
    case 'back-command':
      store.updateUi((ui) => {
        ui.selectedPillarId = null;
      });
      return;
    case 'advance-sprint':
      actions.advanceSprint(id);
      return;
    case 'set-fin-tab':
      store.updateUi((ui) => {
        const valid = ['sprints', 'economics', 'budget'] as const;
        if ((valid as readonly string[]).includes(value)) {
          ui.financialsSubTab = value as UiState['financialsSubTab'];
        }
      });
      return;
    case 'adj-sprint-hrs':
      actions.adjustSprintHours(id, Number(value) || 0);
      return;
    case 'set-offsite-ads':
      store.updateUi((ui) => {
        const n = Number(value);
        ui.aovSim.offsiteAdsPct = n === 12 || n === 15 ? n : 0;
      });
      return;
    case 'open-add-sprint':
      openModal({
        title: 'Add 90-Day Sprint',
        body: html`
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label class="space-y-1 sm:col-span-2"><span class="font-semibold">Sprint Name</span><input id="spName" type="text" placeholder="Sprint 5: Vowel Teams Launch" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">Owner</span><input id="spOwner" type="text" value="Product Innovation" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">Hours Budget</span><input id="spHrs" type="number" value="15" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">Start Day (1–90)</span><input id="spStart" type="number" value="61" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">End Day (1–90)</span><input id="spEnd" type="number" value="80" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1 sm:col-span-2"><span class="font-semibold">Estimated Lift (USD)</span><input id="spLift" type="number" value="1800" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
          </div>
        `,
        footer: html`<button type="button" id="saveSprintBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Add Sprint</button>`,
      });
      document.getElementById('saveSprintBtn')?.addEventListener('click', () => {
        const g = (s: string) => (document.getElementById(s) as HTMLInputElement | null)?.value ?? '';
        actions.addSprint({
          name: g('spName') || 'New Sprint',
          owner: g('spOwner') || 'Chief of Staff',
          hoursBudget: Number(g('spHrs')) || 15,
          startDay: Number(g('spStart')) || 61,
          endDay: Number(g('spEnd')) || 80,
          estimatedLift: Number(g('spLift')) || 1000,
        });
        closeModal();
        showToast('Sprint added to 90-day roadmap');
      });
      return;
    case 'open-log-spend':
      openModal({
        title: 'Log Spend / Tooling Entry (USD)',
        body: html`
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label class="space-y-1"><span class="font-semibold">Category</span><select id="spnCat" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream"><option>VA</option><option>Tooling</option><option>Listing Fees</option><option>Other</option></select></label>
            <label class="space-y-1"><span class="font-semibold">Amount (USD)</span><input id="spnAmt" type="number" step="1" value="10" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">Status</span><select id="spnStat" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream"><option>Approved</option><option>Pending</option><option>Recurring ($0)</option></select></label>
            <label class="space-y-1"><span class="font-semibold">Approved By</span><input id="spnBy" type="text" value="Owner" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1 sm:col-span-2"><span class="font-semibold">Description</span><input id="spnDesc" type="text" placeholder="e.g. VA print-parity check batch" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
          </div>
        `,
        footer: html`<button type="button" id="saveSpendBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Save Entry</button>`,
      });
      document.getElementById('saveSpendBtn')?.addEventListener('click', () => {
        const g = (s: string) => (document.getElementById(s) as HTMLInputElement | HTMLSelectElement | null)?.value ?? '';
        actions.addSpendEntry({
          category: (g('spnCat') || 'VA') as 'VA' | 'Tooling' | 'Listing Fees' | 'Other',
          amount: Number(g('spnAmt')) || 0,
          status: (g('spnStat') || 'Approved') as 'Approved' | 'Pending' | 'Recurring ($0)',
          approvedBy: g('spnBy') || 'Owner',
          description: g('spnDesc') || 'Logged expense',
        });
        closeModal();
        showToast('Spend entry logged & VA spend recalculated');
      });
      return;
    case 'open-edit-caps': {
      const s = store.getState();
      openModal({
        title: 'Edit Phase 1 Capital & Owner Caps',
        body: html`
          <div class="grid grid-cols-1 gap-3 text-xs">
            <label class="space-y-1"><span class="font-semibold">VA &amp; Tooling Budget Cap (USD)</span><input id="capVa" type="number" value="${s.vaBudgetCap}" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">Monthly Revenue Target (USD)</span><input id="capRev" type="number" value="${s.monthlyRevenueTarget}" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
            <label class="space-y-1"><span class="font-semibold">Owner Weekly Hours Cap</span><input id="capHrs" type="number" value="${s.ownerHoursCap}" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" /></label>
          </div>
        `,
        footer: html`<button type="button" id="saveCapsBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Save Caps</button>`,
      });
      document.getElementById('saveCapsBtn')?.addEventListener('click', () => {
        const g = (str: string) => Number((document.getElementById(str) as HTMLInputElement | null)?.value) || 0;
        actions.updateBudgetCaps({
          vaBudgetCap: g('capVa'),
          monthlyRevenueTarget: g('capRev'),
          ownerHoursCap: g('capHrs'),
        });
        closeModal();
        showToast('Phase 1 caps updated');
      });
      return;
    }
    case 'open-flagship':
      store.updateUi((ui) => {
        ui.activeScreen = 'catalog';
        ui.selectedCatalogSkuId = value || null;
        ui.catalogDetailTab = 'diff';
      });
      return;
    case 'jump-decision':
      store.updateUi((ui) => {
        ui.selectedDecisionId = id;
        ui.decisionsSubTab = 'pending';
        ui.activeScreen = 'decisions';
      });
      return;
    case 'reset-demo':
      actions.resetAll();
      showToast('Demo state reset to synthetic baseline');
      return;

    // Decisions
    case 'set-dec-subtab':
      store.updateUi((ui) => {
        ui.decisionsSubTab = value === 'log' ? 'log' : 'pending';
      });
      return;
    case 'filter-decision':
      store.updateUi((ui) => {
        ui.decisionFilter = value;
      });
      return;
    case 'select-decision':
      store.updateUi((ui) => {
        ui.selectedDecisionId = id;
      });
      return;
    case 'toggle-decision-brief':
      store.updateUi((ui) => {
        ui.decisionFullBrief = !ui.decisionFullBrief;
      });
      return;
    case 'open-decision-target': {
      const [tType, tId] = id.split('|');
      store.updateUi((ui) => {
        if (tType === 'sku' && tId) {
          ui.activeScreen = 'catalog';
          ui.selectedCatalogSkuId = tId;
          ui.catalogDetailTab = 'diff';
        } else if (tType === 'financials') {
          ui.activeScreen = 'command';
          ui.commandSubTab = 'financials';
          ui.financialsSubTab = tId === 'economics' || tId === 'budget' ? tId : 'sprints';
        } else if (tType === 'memory') {
          ui.activeScreen = 'workforce';
          ui.workforceSubTab = 'memory';
        } else if (tType === 'pipeline') {
          ui.activeScreen = 'pipeline';
          ui.pipelineSubTab = 'board';
        } else if (tType === 'aeo') {
          ui.activeScreen = 'storefront';
          ui.aeoSubTab = 'qa';
        }
      });
      return;
    }
    case 'decide-gate':
      if (actions.decideGate(id, value as PendingDecision['status'])) {
        const nextPending = store.getData().decisions.find((d) => d.status === 'Pending');
        if (nextPending) {
          store.updateUi((ui) => {
            ui.selectedDecisionId = nextPending.id;
          });
        }
        showToast(`${id} marked as ${value}${nextPending ? ` • Next: ${nextPending.id}` : ' • Inbox clear!'}`);
      }
      return;
    case 'filter-dlog':
      store.updateUi((ui) => {
        ui.decisionLogFilter = value;
      });
      return;
    case 'cycle-dlog-status': {
      const next = actions.cycleDecisionLogStatus(id);
      if (next) showToast(`${id} status set to ${next}`);
      return;
    }
    case 'view-dlog': {
      const d = store.getData().decisionLog.find((x) => x.id === id);
      if (!d) return;
      openModal({
        title: `${d.id} — ${d.title}`,
        body: html`
          <div class="space-y-3 text-xs">
            <div class="flex flex-wrap gap-2">
              ${Pill(`${d.gate} Gate`, 'terra')}
              ${Pill(`${d.date} • ${d.owner}`, 'stone')}
              ${Pill(d.status)}
            </div>
            <div class="p-3.5 rounded-xl bg-cream border border-stone">
              <div class="font-bold mb-1">Owner Rationale</div>
              <p class="text-ink-2 leading-relaxed">${d.rationale}</p>
            </div>
            <div class="p-3.5 rounded-xl bg-sage-bg/50 border border-sage-border">
              <div class="font-bold text-sage mb-1">Outcome</div>
              <p class="font-semibold text-ink">${d.outcome}</p>
            </div>
          </div>
        `,
      });
      return;
    }
    case 'export-decision-csv': {
      const header = 'ID,Date,Decision,Gate,Owner,Status,Rationale,Outcome';
      const rows = store
        .getData()
        .decisionLog.map((d) =>
          [d.id, d.date, d.title, d.gate, d.owner, d.status, d.rationale, d.outcome]
            .map((v) => `"${String(v).replace(/"/g, '""')}"`)
            .join(','),
        );
      copyText([header, ...rows].join('\n'));
      showToast('Decision Log CSV copied to clipboard');
      return;
    }
    case 'open-log-decision-modal':
      openLogDecisionModal();
      return;

    // Pipeline & Curriculum
    case 'set-pip-subtab':
      store.updateUi((ui) => {
        ui.pipelineSubTab = value === 'studio' ? 'studio' : 'board';
        ui.selectedDiscoveryId = null;
        ui.selectedPipelineStage = null;
        ui.selectedPipelineItemId = null;
      });
      return;
    case 'open-discovery':
      store.updateUi((ui) => {
        ui.activeScreen = 'pipeline';
        ui.pipelineSubTab = 'board';
        ui.selectedDiscoveryId = id || null;
        ui.selectedPipelineStage = null;
        ui.selectedPipelineItemId = null;
      });
      return;
    case 'open-stage': {
      const stageNum = parseInt(id, 10);
      if (stageNum >= 1 && stageNum <= 6) {
        store.updateUi((ui) => {
          ui.activeScreen = 'pipeline';
          ui.pipelineSubTab = 'board';
          ui.selectedDiscoveryId = null;
          ui.selectedPipelineStage = stageNum;
          ui.selectedPipelineItemId = null;
        });
      }
      return;
    }
    case 'open-stage-task': {
      const [stageStr, itemId] = id.split('|');
      const stageNum = parseInt(stageStr ?? '', 10);
      if (stageNum >= 1 && stageNum <= 6) {
        store.updateUi((ui) => {
          ui.activeScreen = 'pipeline';
          ui.pipelineSubTab = 'board';
          ui.selectedDiscoveryId = null;
          ui.selectedPipelineStage = stageNum;
          ui.selectedPipelineItemId = itemId || null;
        });
      }
      return;
    }
    case 'back-pipeline':
      store.updateUi((ui) => {
        ui.selectedDiscoveryId = null;
        ui.selectedPipelineStage = null;
        ui.selectedPipelineItemId = null;
      });
      return;
    case 'open-agent-link':
      store.updateUi((ui) => {
        ui.activeScreen = 'workforce';
        ui.selectedAgentId = id || null;
        ui.selectedRespId = null;
      });
      return;
    case 'filter-pipeline':
      store.updateUi((ui) => {
        ui.pipelineTierFilter = value;
      });
      return;
    case 'filter-discovery':
      store.updateUi((ui) => {
        ui.discoveryFilter = value;
      });
      return;
    case 'promote-discovery': {
      const title = actions.promoteDiscovery(id);
      if (title) showToast(`${title} promoted to Stage 1 Pipeline`);
      return;
    }
    case 'move-pipeline': {
      const dir = parseInt(value, 10) || 0;
      if (dir > 0) {
        const missing = actions.getMissingPipelineChecks(id);
        if (missing.length > 0) {
          openModal({
            title: `Stage Exit Gate Blocked — ${id}`,
            body: html`
              <div class="space-y-3 text-xs">
                <p class="text-crimson-ink font-semibold">Required deliverable(s) are not verified yet:</p>
                <ul class="list-disc list-inside space-y-1 text-ink">
                  ${missing.map((m) => html`<li>${m}</li>`)}
                </ul>
                <p class="text-ink-2">Complete the checklist first, or use an explicit Owner Override (logged to Decision Log).</p>
              </div>
            `,
            footer: html`<button type="button" id="overrideStageBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Owner Override &amp; Advance →</button>`,
          });
          document.getElementById('overrideStageBtn')?.addEventListener('click', () => {
            const st = actions.movePipelineStage(id, dir, true);
            closeModal();
            if (st !== null) {
              store.updateUi((ui) => {
                ui.selectedPipelineStage = st;
                ui.selectedPipelineItemId = id;
              });
              showToast(`Override logged — moved to Stage ${st}`);
            }
          });
          return;
        }
      }
      const stage = actions.movePipelineStage(id, dir);
      if (stage !== null) {
        if (store.getUi().selectedPipelineStage !== null) {
          store.updateUi((ui) => {
            ui.selectedPipelineStage = stage;
            ui.selectedPipelineItemId = id;
          });
        }
        showToast(`Moved to Stage ${stage}`);
      }
      return;
    }
    case 'inspect-pipeline':
      openPipelineChecklistModal(id);
      return;
    case 'send-catalog': {
      const title = actions.sendPipelineToCatalog(id);
      if (title) {
        store.updateUi((ui) => {
          ui.activeScreen = 'catalog';
          ui.selectedCatalogSkuId = null;
          ui.selectedPipelineStage = null;
          ui.selectedPipelineItemId = null;
        });
        showToast(`${title} added to Product Catalog`);
      }
      return;
    }
    case 'open-add-discovery-modal':
      openAddDiscoveryModal();
      return;
    case 'open-add-pipeline-modal':
      openAddPipelineModal();
      return;
    case 'select-unit':
      store.updateUi((ui) => {
        ui.selectedUnitId = id;
      });
      return;
    case 'open-va-brief-modal': {
      const u =
        store.getData().curriculumUnits.find((x) => x.id === store.getUi().selectedUnitId) ??
        store.getData().curriculumUnits[0];
      if (!u) return;
      openModal({
        title: `VA Production Brief — ${u.title} (${u.lessons})`,
        body: html`
          <div class="space-y-2 text-xs leading-relaxed">
            <p><b>Formats Required:</b> US Letter (8.5×11") + A4 (210×297mm), Full Color + Ink-Saving B&amp;W.</p>
            <p><b>QA Criteria:</b> &ge;95% decodability verified, print preflight passed, human-authored adult quick-start guide attached.</p>
            <p><b>Compliance:</b> Original clean-room content only with clear non-affiliation disclaimer.</p>
          </div>
        `,
      });
      return;
    }

    // Catalog & Listing Review
    case 'filter-catalog':
      store.updateUi((ui) => {
        ui.catalogFilter = value;
      });
      return;
    case 'set-catalog-view':
      store.updateUi((ui) => {
        ui.catalogViewMode = value === 'full' ? 'full' : 'baseline';
      });
      return;
    case 'sort-catalog':
      store.updateUi((ui) => {
        const valid = ['leaks', 'views', 'opv', 'netRev', 'netLift'] as const;
        if ((valid as readonly string[]).includes(value)) {
          ui.catalogSort = value as UiState['catalogSort'];
        }
      });
      return;
    case 'push-aeo-to-catalog': {
      const res = actions.pushAeoToCatalog(id);
      if (res.ok) {
        showToast(`Pushed ${id} to ${res.skuId} Description Diff queue`);
      }
      return;
    }
    case 'open-sku':
      store.updateUi((ui) => {
        ui.activeScreen = 'catalog';
        ui.selectedCatalogSkuId = id;
        ui.catalogDetailTab = 'triage';
      });
      return;
    case 'back-catalog':
      store.updateUi((ui) => {
        ui.selectedCatalogSkuId = null;
      });
      return;
    case 'set-catalog-detail-tab':
      store.updateUi((ui) => {
        ui.catalogDetailTab = value === 'diff' ? 'diff' : 'triage';
      });
      return;
    case 'save-sku-comments': {
      const text = document.querySelector<HTMLTextAreaElement>('#ownerCommentBox')?.value ?? '';
      actions.saveCatalogComments(id, text);
      showToast('Owner comments saved');
      return;
    }
    case 'revise-sku': {
      const text = document.querySelector<HTMLTextAreaElement>('#ownerCommentBox')?.value ?? '';
      actions.requestCatalogRevision(id, text);
      showToast('Revision requested');
      return;
    }
    case 'approve-sku': {
      const text = document.querySelector<HTMLTextAreaElement>('#ownerCommentBox')?.value ?? '';
      actions.approveCatalogChange(id, text);
      showToast(`Approved ${id}`);
      return;
    }
    case 'deploy-sku': {
      const text = document.querySelector<HTMLTextAreaElement>('#ownerCommentBox')?.value ?? '';
      if (actions.markCatalogDeployed(id, text)) {
        showToast(`${id} marked Deployed — analysis unlocked`);
      }
      return;
    }
    case 'analyze-post-deploy': {
      const views = parseInt(document.querySelector<HTMLInputElement>('#postViewsIn')?.value ?? '1', 10) || 1;
      const orders = parseInt(document.querySelector<HTMLInputElement>('#postOrdersIn')?.value ?? '0', 10) || 0;
      actions.updatePostDeployMetrics(id, views, orders);
      showToast('Conversion lift recalculated');
      return;
    }
    case 'promote-to-loop':
      if (actions.logPostDeployOutcome(id)) {
        store.updateUi((ui) => {
          ui.selectedCatalogSkuId = null;
          ui.activeScreen = 'decisions';
          ui.decisionsSubTab = 'log';
        });
        showToast('Outcome logged to Decision Log');
      }
      return;
    case 'set-review-mode':
      store.updateUi((ui) => {
        ui.listingReviewMode = value === 'Deep Research' ? 'Deep Research' : 'Quick Review';
      });
      return;
    case 'set-listing-tab':
      store.updateUi((ui) => {
        ui.listingReviewTab = value as ListingDiff['tab'];
      });
      return;
    case 'ld-status':
      actions.setListingDiffStatus(id, value === 'Accepted' ? 'Accepted' : 'Rejected');
      showToast(`Diff marked ${value}`);
      return;
    case 'preview-draft': {
      const s = store.getData();
      const uiState = store.getUi();
      const sku = s.catalogProducts.find((p) => p.id === uiState.selectedCatalogSkuId) ?? s.catalogProducts[0];
      const titleDiff = s.listingDiffs.find((r) => r.tab === 'Title');
      const finalTitle = (titleDiff?.status === 'Accepted' ? titleDiff.proposed : sku?.title) ?? 'CVC Successive Blending Cards';
      const tagDiffs = s.listingDiffs.filter((r) => r.tab === '13 Tags');
      const proposedTag = tagDiffs.find((r) => r.status === 'Accepted')?.proposed ?? 'phonics center cards';
      const tagList = [
        proposedTag,
        'cvc blending cards',
        'short vowel phonics',
        'kindergarten reading',
        'early reader pdf',
        'homeschool phonics',
        'small group literacy',
        'decodable word cards',
        'us letter a4 pdf',
        'ink saving bw',
        'science of reading',
        'preschool reading',
        'printable flashcards',
      ].slice(0, 13);
      const tagsCsv = tagList.join(', ');
      const descDiff = s.listingDiffs.find((r) => r.tab === 'Description');
      const opening = (descDiff?.status === 'Accepted' ? descDiff.proposed : sku?.textProposed) ?? '';
      const acceptedFaqs = s.aeoDiffs
        .filter((d) => d.status === 'Accepted' && (!sku || !d.skuId || d.skuId === sku.id))
        .map((d) => `Q: ${d.question}\nA: ${d.proposed}`)
        .join('\n\n');
      const fullDesc = [
        opening,
        acceptedFaqs ? `\nFREQUENTLY ASKED QUESTIONS\n${acceptedFaqs}` : '',
        '\nDISCLOSURE & FORMAT\n• Digital PDF download — includes US Letter (8.5×11 in) & A4 (210×297 mm).\n• Independent original resource; not affiliated with UFLI or Orton-Gillingham.\n• Delivered cards & adult guide are human-authored. Listing copy assisted & owner-verified.',
      ].filter(Boolean).join('\n');
      const altDiff = s.listingDiffs.find((r) => r.tab === 'Gallery & Alt Text');
      const altText = (altDiff?.status === 'Accepted' ? altDiff.proposed : altDiff?.original) ?? 'Printable phonics blending cards showing dot-and-arrow decoding cues.';

      openModal({
        title: `Etsy Seller Paste Sheet — ${sku?.id ?? 'Flagship'}`,
        body: html`
          <div class="space-y-4 text-xs">
            <div class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-ink">1. Final Listing Title</span>
                <div class="flex items-center gap-2">
                  ${Pill(`${finalTitle.length} / 140 chars`, finalTitle.length <= 140 ? 'green' : 'red')}
                  <button type="button" data-action="copy-text" data-value="${finalTitle}" class="px-2.5 py-1 rounded-md font-semibold btn-outline">Copy Title</button>
                </div>
              </div>
              <div class="p-2.5 rounded-lg bg-surface border border-stone font-semibold text-ink">${finalTitle}</div>
            </div>

            <div class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-ink">2. 13 Etsy Tags (≤20 chars each)</span>
                <button type="button" data-action="copy-text" data-value="${tagsCsv}" class="px-2.5 py-1 rounded-md font-semibold btn-outline">Copy All Tags</button>
              </div>
              <div class="flex flex-wrap gap-1.5">
                ${tagList.map((t) => html`<span class="px-2 py-0.5 rounded-full text-[10px] font-semibold border ${t.length <= 20 ? 'pill-green' : 'pill-red'}">${t} (${t.length})</span>`)}
              </div>
            </div>

            <div class="p-3 rounded-xl bg-cream border border-stone space-y-1.5">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-ink">3. Merged Description (+ Accepted AEO FAQs &amp; Disclosures)</span>
                <button type="button" data-action="copy-text" data-value="${fullDesc}" class="px-2.5 py-1 rounded-md font-semibold btn-outline">Copy Description</button>
              </div>
              <pre class="p-2.5 rounded-lg bg-surface border border-stone text-[11px] whitespace-pre-wrap font-sans leading-relaxed max-h-48 overflow-y-auto">${fullDesc}</pre>
            </div>

            <div class="p-3 rounded-xl bg-cream border border-stone flex flex-wrap items-center justify-between gap-2">
              <div class="min-w-0">
                <span class="font-bold text-ink">4. Slot 1 Alt Text (${altText.length}/250)</span>
                <div class="text-[11px] text-ink-2 truncate">${altText}</div>
              </div>
              <button type="button" data-action="copy-text" data-value="${altText}" class="px-2.5 py-1 rounded-md font-semibold btn-outline shrink-0">Copy Alt</button>
            </div>
          </div>
        `,
        footer: sku
          ? html`<button type="button" id="pasteSheetDeployBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Mark ${sku.id} Deployed (Start Watchdog) →</button>`
          : undefined,
      });
      if (sku) {
        document.getElementById('pasteSheetDeployBtn')?.addEventListener('click', () => {
          actions.approveCatalogChange(sku.id, sku.ownerComments || 'Approved via Etsy Seller Paste Sheet');
          actions.markCatalogDeployed(sku.id, sku.ownerComments || 'Published manually via Etsy Seller Paste Sheet');
          closeModal();
          showToast(`${sku.id} marked Deployed — conversion watchdog active`);
        });
      }
      return;
    }

    // Workforce
    case 'set-wf-subtab':
      store.updateUi((ui) => {
        ui.workforceSubTab =
          value === 'queues' || value === 'automations' || value === 'memory' ? value : 'roster';
      });
      return;
    case 'open-agent':
      store.updateUi((ui) => {
        ui.selectedAgentId = id;
        ui.selectedRespId = null;
      });
      return;
    case 'back-workforce':
      store.updateUi((ui) => {
        ui.selectedAgentId = null;
        ui.selectedRespId = null;
      });
      return;
    case 'back-agent':
      store.updateUi((ui) => {
        ui.selectedRespId = null;
      });
      return;
    case 'open-resp':
      store.updateUi((ui) => {
        ui.selectedRespId = id;
      });
      return;
    case 'save-resp-prompt': {
      const [agentId, respId] = id.split('|');
      const prompt = document.querySelector<HTMLTextAreaElement>('#respPromptEditor')?.value ?? '';
      if (agentId && respId && actions.saveResponsibilityPrompt(agentId, respId, prompt)) {
        showToast(`Saved prompt for ${respId}`);
      }
      return;
    }
    case 'advance-agent-task': {
      const [agentId, taskId] = id.split('|');
      if (agentId && taskId) {
        const pct = actions.advanceAgentTask(agentId, taskId);
        if (pct !== null) showToast(`${taskId} updated to ${pct}%`);
      }
      return;
    }
    case 'promote-future-task': {
      const [agentId, taskId] = id.split('|');
      if (agentId && taskId) {
        const title = actions.promoteFutureTask(agentId, taskId);
        if (title) showToast(`Promoted "${title}" to Current Tasks`);
      }
      return;
    }
    case 'toggle-agent-status': {
      const next = actions.toggleAgentStatus(id);
      if (next) showToast(`Agent status: ${next}`);
      return;
    }
    case 'set-agent-tier':
      actions.setAgentTier(id, value as AutonomyTier);
      showToast(`Autonomy set to ${value}`);
      return;
    case 'run-agent-now': {
      const name = actions.runAgentCheck(id);
      if (name) showToast(`${name} demo check completed`);
      return;
    }
    case 'filter-queue-agent':
      store.updateUi((ui) => {
        ui.queueAgentFilter = value;
      });
      return;
    case 'open-add-queue-modal':
      openAddQueueModal();
      return;
    case 'move-queue': {
      const res = actions.moveQueueItem(id, parseInt(value, 10) || 0);
      showToast(res.ok ? `Moved to Queue ${res.queue}` : res.reason, res.ok ? 'ok' : 'error');
      return;
    }
    case 'toggle-auto': {
      const status = actions.toggleAutomation(id);
      if (status) showToast(`Automation ${status}`);
      return;
    }
    case 'run-auto': {
      const name = actions.runAutomation(id);
      if (name) showToast(`Triggered ${name} (demo)`);
      return;
    }

    // Personas
    case 'filter-persona':
      store.updateUi((ui) => {
        ui.personaPathFilter = value;
      });
      return;
    case 'select-persona':
      store.updateUi((ui) => {
        ui.selectedPersonaId = id;
      });
      return;
    case 'open-log-evidence-modal':
      openLogEvidenceModal();
      return;

    // Command Center consolidated sub-tab
    case 'set-command-tab':
      store.updateUi((ui) => {
        ui.commandSubTab = value === 'financials' ? 'financials' : 'overview';
        if (ui.commandSubTab === 'financials') ui.selectedPillarId = null;
      });
      return;

    // AEO & Customer Research Hub
    case 'set-aeo-tab':
      store.updateUi((ui) => {
        const valid = ['lab', 'qa', 'entity', 'personas', 'gate'] as const;
        if ((valid as readonly string[]).includes(value)) {
          ui.aeoSubTab = value as UiState['aeoSubTab'];
        }
      });
      return;
    case 'toggle-step':
      actions.toggleStorefrontStep(id);
      return;
    case 'filter-aeo':
      store.updateUi((ui) => {
        ui.aeoAudienceFilter = value;
      });
      return;
    case 'filter-aeo-engine':
      store.updateUi((ui) => {
        ui.aeoEngineFilter = value;
      });
      return;
    case 'filter-aeo-run-type':
      store.updateUi((ui) => {
        ui.aeoRunTypeFilter = value;
      });
      return;
    case 'filter-aeo-sku':
      store.updateUi((ui) => {
        ui.aeoSkuFilter = value;
      });
      return;
    case 'aeo-status':
      actions.setAeoDiffStatus(id, value === 'Accepted' ? 'Accepted' : 'Rejected');
      showToast(`AEO answer ${value}`);
      return;
    case 'toggle-aeo-read-aloud': {
      const key = el.dataset.key as keyof AeoReadAloudChecks | undefined;
      if (id && key) actions.toggleAeoReadAloud(id, key);
      return;
    }
    case 'set-claim-status':
      actions.setClaimStatus(id, value as AeoClaimStatus);
      showToast(`Claim assessment → ${value}`);
      return;
    case 'open-log-aeo-obs': {
      const skuOpts = store.getState().catalogProducts.map((p) => html`<option value="${p.id}">${p.id}</option>`);
      openModal({
        title: 'Log Answer-Engine Observation',
        body: html`
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label class="space-y-1">
              <span class="font-semibold text-ink">Engine Surface</span>
              <select id="aeoObsEngine" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream">
                <option value="ChatGPT">ChatGPT</option>
                <option value="ChatGPT (@Etsy)">ChatGPT (@Etsy)</option>
                <option value="Gemini Apps">Gemini Apps</option>
                <option value="Google AI Mode">Google AI Mode</option>
                <option value="Claude Web Search">Claude Web Search</option>
              </select>
            </label>
            <label class="space-y-1">
              <span class="font-semibold text-ink">Run Type</span>
              <select id="aeoObsRunType" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream">
                <option value="Independent Discovery">Independent Discovery</option>
                <option value="URL-Supplied Accuracy">URL-Supplied Accuracy</option>
              </select>
            </label>
            <label class="space-y-1">
              <span class="font-semibold text-ink">Outcome</span>
              <select id="aeoObsOutcome" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream">
                <option value="Not Observed">Not Observed</option>
                <option value="Target Item Link">Target Item Link</option>
                <option value="Shopping Card">Shopping Card</option>
                <option value="Shop Mention">Shop Mention</option>
                <option value="Other Shop Item">Other Shop Item</option>
                <option value="Not Tested">Not Tested</option>
                <option value="Inaccessible">Inaccessible</option>
              </select>
            </label>
            <label class="space-y-1">
              <span class="font-semibold text-ink">SKU</span>
              <select id="aeoObsSku" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream">${skuOpts}</select>
            </label>
            <label class="space-y-1">
              <span class="font-semibold text-ink">Audience</span>
              <select id="aeoObsAudience" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream">
                <option value="Parent">Parent</option>
                <option value="Teacher">Teacher</option>
                <option value="Homeschool">Homeschool</option>
              </select>
            </label>
            <label class="space-y-1">
              <span class="font-semibold text-ink">Market</span>
              <input id="aeoObsMarket" type="text" value="US" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" />
            </label>
            <label class="space-y-1 sm:col-span-2">
              <span class="font-semibold text-ink">Returned URL / ID or Note</span>
              <input id="aeoObsUrl" type="text" placeholder="e.g. None returned or DEMO-CARD-002" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" />
            </label>
            <label class="space-y-1 sm:col-span-2">
              <span class="font-semibold text-ink">Factual Errors Observed</span>
              <input id="aeoObsErr" type="text" placeholder="e.g. Missed A4 parity or None observed" class="w-full px-3 py-2 rounded-lg border border-stone bg-cream" />
            </label>
          </div>
        `,
        footer: html`<button type="button" id="saveAeoObsBtn" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Save Observation</button>`,
      });
      document.getElementById('saveAeoObsBtn')?.addEventListener('click', () => {
        const val = (idStr: string) => (document.getElementById(idStr) as HTMLInputElement | HTMLSelectElement | null)?.value ?? '';
        const newId = actions.logAeoObservation({
          engine: val('aeoObsEngine') as AeoEngine,
          surfaceMode: 'Manual Fresh-Chat Run',
          runType: val('aeoObsRunType') as AeoRunType,
          audience: (val('aeoObsAudience') || 'Parent') as 'Parent' | 'Teacher' | 'Homeschool',
          market: val('aeoObsMarket') || 'Unknown',
          skuId: val('aeoObsSku') || 'SKU-DEMO-001',
          prompt: 'Logged manual observation',
          outcome: val('aeoObsOutcome') as AeoOutcome,
          returnedUrlOrId: val('aeoObsUrl') || 'None recorded',
          factualErrors: val('aeoObsErr') || 'None observed',
          checkoutEligible: 'Unknown',
        });
        closeModal();
        showToast(`Logged observation ${newId}`);
      });
      return;
    }
    case 'export-aeo-handoff': {
      const s = store.getState();
      const accepted = s.aeoDiffs.filter((d) => d.status === 'Accepted');
      const issues = s.aeoClaimEvidence.filter((c) => c.status === 'Confirmed Issue');
      const payload = JSON.stringify(
        {
          handoffId: 'HOF-AEO-SEO-DEMO',
          fromAgent: 'agent-aeo-brand-authority',
          toAgent: 'agent-seo-marketplace',
          acceptedQaCount: accepted.length,
          openClaimIssues: issues.map((i) => ({ id: i.id, skuId: i.skuId, gapNote: i.gapNote })),
          jsonLdDraft: JSON.parse(buildJsonLdDraft(s)),
        },
        null,
        2,
      );
      openModal({
        title: 'HOF-* Handoff Draft: AEO → SEO & Marketplace',
        body: html`<pre class="p-3 rounded-xl bg-ink text-paper text-[11px] font-mono overflow-x-auto max-h-80">${payload}</pre>`,
        footer: html`<button type="button" data-action="copy-text" data-value="${payload}" class="px-4 py-2 rounded-lg text-xs font-semibold btn-primary">Copy Handoff JSON</button>`,
      });
      return;
    }
    case 'export-publish-pack':
      showToast('Manual publish pack staged (demo — zero auto-push)');
      return;

    // Memory
    case 'freshness-audit': {
      const fixed = actions.runFreshnessAudit();
      showToast(fixed > 0 ? `Freshness audit reconciled ${fixed} stale layer(s)` : 'All layers already fresh');
      return;
    }
    case 'sync-drive':
      showToast('Demo only — no live Google Drive sync in browser');
      return;

    // Utility
    case 'copy-text':
      copyText(value);
      return;
  }
}

function bindGlobalListeners(): void {
  // Shell clicks (sidebar, mobile top bar, synthetic banner)
  document.addEventListener('click', (e) => {
    const target = e.target as HTMLElement | null;
    if (!target) return;

    const navBtn = target.closest<HTMLElement>('[data-nav]');
    if (navBtn) {
      const screen = navBtn.dataset.nav as ScreenId;
      store.updateUi((ui) => {
        ui.activeScreen = screen;
        if (screen === 'command') ui.selectedPillarId = null;
        if (screen === 'catalog') ui.selectedCatalogSkuId = null;
        if (screen === 'pipeline') {
          ui.selectedDiscoveryId = null;
          ui.selectedPipelineStage = null;
          ui.selectedPipelineItemId = null;
        }
        if (screen === 'workforce') {
          ui.selectedAgentId = null;
          ui.selectedRespId = null;
        }
      });
      closeMobileDrawer();
      return;
    }

    const shellBtn = target.closest<HTMLElement>('[data-shell]');
    if (shellBtn) {
      switch (shellBtn.dataset.shell) {
        case 'open-drawer':
          openMobileDrawer();
          break;
        case 'close-drawer':
          closeMobileDrawer();
          break;
        case 'export-json':
          store.markClean();
          openExportModal();
          break;
        case 'import-json':
          triggerImportPicker();
          break;
        case 'quick-jump':
          openQuickJumpModal();
          break;
        case 'reset-confirm':
          openModal({
            title: 'Reset Demo State?',
            body: html`<p class="text-xs text-ink-2">This will discard all local edits and restore the synthetic baseline. Export JSON first if you want to keep changes.</p>`,
            footer: html`<button type="button" id="confirmResetBtn" class="px-4 py-2 rounded-lg text-xs font-semibold bg-crimson-ink text-white hover:opacity-90">Yes, Reset to Baseline</button>`,
          });
          document.getElementById('confirmResetBtn')?.addEventListener('click', () => {
            actions.resetAll();
            closeModal();
            showToast('Demo state reset to baseline');
          });
          break;
      }
      return;
    }

    const actionEl = target.closest<HTMLElement>('[data-action]');
    if (actionEl && actionEl.dataset.action) {
      handleAction(actionEl.dataset.action, actionEl);
    }
  });

  // Keyboard activation for interactive non-button tiles (e.g. KpiTile)
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const target = e.target as HTMLElement | null;
    if (!target || target.tagName === 'BUTTON' || target.tagName === 'A') return;
    const actionEl = target.closest<HTMLElement>('[role="button"][data-action]');
    if (actionEl && actionEl.dataset.action) {
      e.preventDefault();
      handleAction(actionEl.dataset.action, actionEl);
    }
  });

  document.getElementById('mobileOverlay')?.addEventListener('click', closeMobileDrawer);

  // Delegated text/range inputs inside #appContent
  const app = document.getElementById('appContent');
  app?.addEventListener('input', (e) => {
    const el = e.target as HTMLInputElement | null;
    if (!el?.dataset?.input) return;
    switch (el.dataset.input) {
      case 'dlog-search':
        store.updateUi((ui) => {
          ui.decisionLogSearch = el.value;
        });
        break;
      case 'persona-search':
        store.updateUi((ui) => {
          ui.personaSearch = el.value;
        });
        break;
      case 'memory-search':
        store.updateUi((ui) => {
          ui.memorySearch = el.value;
        });
        break;
      case 'rubric-score':
        actions.setRubricScore(el.dataset.id ?? '', parseInt(el.value, 10) || 0);
        break;
      case 'aov-sim-price':
        store.updateUi((ui) => {
          ui.aovSim.targetAov = Math.max(1, parseFloat(el.value) || 16.99);
        });
        break;
      case 'aov-sim-orders':
        store.updateUi((ui) => {
          ui.aovSim.ordersPerMonth = Math.max(1, parseInt(el.value, 10) || 25);
        });
        break;
    }
  });

  app?.addEventListener('change', (e) => {
    const el = e.target as HTMLInputElement | null;
    if (!el?.dataset?.change) return;
    if (el.dataset.change === 'toggle-ms') {
      actions.toggleMicroSkill(el.dataset.id ?? '', el.checked);
    } else if (el.dataset.change === 'toggle-pip-check') {
      const [itemId, key] = (el.dataset.id ?? '').split('|');
      if (itemId && key) {
        actions.togglePipelineCheck(itemId, key as keyof PipelineChecks, el.checked);
      }
    }
  });

  // Import OS State JSON file input
  const fileInput = document.getElementById('importStateFileInput') as HTMLInputElement | null;
  fileInput?.addEventListener('change', async () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = parseImportedJson(text);
      if (!parsed.ok) {
        showToast(`Import failed: ${parsed.error}`, 'error');
        return;
      }
      store.replaceData(parsed.state);
      showToast(`Imported ${file.name}`);
    } catch {
      showToast('Could not read selected JSON file', 'error');
    }
  });

  // Hash navigation (supports Back/Forward & deep links)
  window.addEventListener('hashchange', () => {
    if (window.location.hash === lastSyncedHash) return;
    const route = parseHash(window.location.hash);
    const flagshipId = store.getData().catalogProducts[0]?.id ?? null;
    store.updateUi((ui) => applyRouteToUi(route, ui, flagshipId));
  });

  // Keyboard triage shortcuts + global Cmd/Ctrl+K Quick Jump
  document.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openQuickJumpModal();
      return;
    }
    const tag = (e.target as HTMLElement | null)?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || e.metaKey || e.ctrlKey || e.altKey) return;
    const ui = store.getUi();
    if (ui.activeScreen !== 'decisions' || ui.decisionsSubTab !== 'pending') return;
    const list = store.getData().decisions;
    if (list.length === 0) return;
    const idx = Math.max(0, list.findIndex((d) => d.id === ui.selectedDecisionId));
    const curr = list[idx];
    if (!curr) return;
    const k = e.key.toLowerCase();
    if (k === 'j') {
      store.updateUi((u) => { u.selectedDecisionId = list[(idx + 1) % list.length].id; });
    } else if (k === 'k') {
      store.updateUi((u) => { u.selectedDecisionId = list[(idx - 1 + list.length) % list.length].id; });
    } else if (k === 'a' || k === 'r' || k === 'd') {
      const status: PendingDecision['status'] = k === 'a' ? 'Approved' : k === 'r' ? 'Revision Requested' : 'Deferred';
      if (actions.decideGate(curr.id, status)) {
        const nextPending = store.getData().decisions.find((d) => d.status === 'Pending');
        if (nextPending) store.updateUi((u) => { u.selectedDecisionId = nextPending.id; });
        showToast(`${curr.id} → ${status}${nextPending ? ` • Next: ${nextPending.id}` : ' • Inbox clear!'}`);
      }
    }
  });
}

function openQuickJumpModal(): void {
  const s = store.getData();
  const entries = [
    ...s.catalogProducts.map((p) => ({ group: 'SKU', id: p.id, label: `${p.id} — ${p.title}`, nav: 'catalog' as ScreenId })),
    ...s.decisions.map((d) => ({ group: 'Gate', id: d.id, label: `${d.id} — ${d.title}`, nav: 'decisions' as ScreenId })),
    ...s.pipelineItems.map((i) => ({ group: 'Pipeline', id: i.id, label: `${i.id} — ${i.title} (Stage ${i.stage})`, nav: 'pipeline' as ScreenId })),
    ...s.agents.map((a) => ({ group: 'Agent', id: a.id, label: `${a.name} — ${a.status}`, nav: 'workforce' as ScreenId })),
    ...s.aeoClaimEvidence.map((c) => ({ group: 'AEO Claim', id: c.id, label: `${c.id} (${c.skuId}) — ${c.status}`, nav: 'storefront' as ScreenId })),
  ];

  const renderList = (query: string) => {
    const q = query.trim().toLowerCase();
    const hits = entries.filter((e) => !q || e.label.toLowerCase().includes(q) || e.group.toLowerCase().includes(q)).slice(0, 12);
    return html`
      ${hits.length === 0
        ? html`<div class="py-4 text-center text-ink-2 text-xs">No matches found.</div>`
        : hits.map(
            (h) => html`
              <button type="button" data-qj="${h.group}|${h.id}" class="w-full text-left px-3 py-2 rounded-lg border border-stone bg-cream hover:border-terra flex items-center justify-between gap-2 text-xs">
                <span class="truncate font-medium text-ink">${h.label}</span>
                <span class="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-surface border border-stone text-ink-2 shrink-0">${h.group}</span>
              </button>
            `,
          )}
    `;
  };

  openModal({
    title: 'Quick Jump (⌘K)',
    body: html`
      <div class="space-y-3">
        <input id="qjInput" type="text" placeholder="Search SKUs, Gates, Pipeline tasks, Agents, AEO claims…" class="w-full px-3.5 py-2.5 rounded-xl border border-stone bg-surface text-xs focus:outline-none focus:border-terra" />
        <div id="qjList" class="space-y-1.5 max-h-72 overflow-y-auto">${renderList('')}</div>
      </div>
    `,
  });

  const input = document.getElementById('qjInput') as HTMLInputElement | null;
  const listEl = document.getElementById('qjList');
  input?.focus();
  input?.addEventListener('input', () => {
    if (listEl) listEl.innerHTML = renderList(input.value).value;
  });
  listEl?.addEventListener('click', (ev) => {
    const btn = (ev.target as HTMLElement | null)?.closest<HTMLElement>('[data-qj]');
    if (!btn?.dataset.qj) return;
    const [group, id] = btn.dataset.qj.split('|');
    store.updateUi((ui) => {
      if (group === 'SKU') { ui.activeScreen = 'catalog'; ui.selectedCatalogSkuId = id; }
      else if (group === 'Gate') { ui.activeScreen = 'decisions'; ui.decisionsSubTab = 'pending'; ui.selectedDecisionId = id; }
      else if (group === 'Pipeline') {
        const it = s.pipelineItems.find((x) => x.id === id);
        ui.activeScreen = 'pipeline'; ui.pipelineSubTab = 'board'; ui.selectedPipelineStage = it?.stage ?? 1; ui.selectedPipelineItemId = id;
      } else if (group === 'Agent') { ui.activeScreen = 'workforce'; ui.selectedAgentId = id; ui.selectedRespId = null; }
      else if (group === 'AEO Claim') { ui.activeScreen = 'storefront'; ui.aeoSubTab = 'entity'; }
    });
    closeModal();
  });
}

function bootstrap(): void {
  if (window.location.hash) {
    const route = parseHash(window.location.hash);
    const flagshipId = store.getData().catalogProducts[0]?.id ?? null;
    store.updateUi((ui) => applyRouteToUi(route, ui, flagshipId));
  }
  store.subscribe(render);
  bindGlobalListeners();
  render();
}

bootstrap();
