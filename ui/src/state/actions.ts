import type {
  Agent,
  AutonomyTier,
  DecisionLogEntry,
  PendingDecision,
  PipelineChecks,
} from '../types/domain';
import type { Store } from './store';

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

export function createActions(store: Store) {
  return {
    // --- Discovery & Pipeline ---
    promoteDiscovery(discId: string): string | null {
      let promotedTitle: string | null = null;
      store.updateData((d) => {
        const c = d.discoveryCandidates.find((x) => x.id === discId);
        if (!c || c.promoted) return;
        c.promoted = true;
        promotedTitle = c.title;
        d.pipelineItems.unshift({
          id: `PIP-${String(d.pipelineItems.length + 1).padStart(2, '0')}`,
          title: c.title,
          tier: c.tier,
          price: c.price,
          stage: 1,
          rubricScore: c.score,
          lift: c.lift,
          owner: 'Product Innovation',
          vaCost: 0,
          checks: { spec: false, pdfs: false, guide: false, qa: false, media: false, legal: true },
        });
      });
      return promotedTitle;
    },

    addDiscovery(input: {
      title: string;
      customerPain: string;
      pastSuccess: string;
      competitorIntel: string;
      keyword: string;
      searches: number;
      clicks: number;
      competition: number;
    }): { passed: boolean; score: number } {
      const pass = input.competition <= 12000 && (input.searches >= 40 || input.clicks >= 35);
      const score = pass
        ? Math.min(96, Math.max(75, Math.round(70 + input.searches / 40 + (input.competition < 5000 ? 12 : 4))))
        : 42;
      store.updateData((d) => {
        d.discoveryCandidates.unshift({
          id: `DISC-${String(d.discoveryCandidates.length + 1).padStart(2, '0')}`,
          title: input.title,
          tier: 'Tier 2 Toolkit',
          price: 15.99,
          score,
          lift: pass ? '+$850 Yr-1 (est.)' : '$0 (Excluded)',
          zeroOverlap: true,
          customerPain: input.customerPain || 'Verified buyer pain entry',
          pastSuccess: input.pastSuccess || 'Extends flagship blending format',
          competitorIntel: input.competitorIntel || 'Gap on US Letter + A4 & adult scripts',
          keyword: input.keyword || 'phonics printable',
          searches: input.searches,
          clicks: input.clicks,
          competition: input.competition,
          promoted: false,
        });
      });
      return { passed: pass, score };
    },

    addPipelineItem(input: {
      title: string;
      tier: string;
      price: number;
      rubricScore: number;
      lift: string;
    }): void {
      store.updateData((d) => {
        d.pipelineItems.unshift({
          id: `PIP-${String(d.pipelineItems.length + 1).padStart(2, '0')}`,
          title: input.title,
          tier: input.tier,
          price: input.price,
          stage: 1,
          rubricScore: Math.min(100, Math.max(0, input.rubricScore)),
          lift: input.lift || '+$750 Yr-1 (est.)',
          owner: 'Product Innovation',
          vaCost: 0,
          checks: { spec: false, pdfs: false, guide: false, qa: false, media: false, legal: true },
        });
      });
    },

    movePipelineStage(itemId: string, dir: number, override = false): number | null {
      let next: number | null = null;
      store.updateData((d) => {
        const item = d.pipelineItems.find((x) => x.id === itemId);
        if (!item) return;
        const target = Math.max(1, Math.min(6, item.stage + dir));
        if (dir > 0 && !override) {
          const reqs: Array<[keyof PipelineChecks, string]> = [];
          if (item.stage === 2) reqs.push(['spec', 'Curriculum Spec']);
          if (item.stage === 3) reqs.push(['pdfs', 'US Letter + A4 PDFs'], ['guide', 'Human-Authored Guide']);
          if (item.stage === 4) reqs.push(['qa', 'Educational QA (>=95%)']);
          if (item.stage === 5) reqs.push(['legal', 'Non-Affiliation Disclaimer']);
          const missing = reqs.filter(([k]) => !item.checks[k]).map(([, lbl]) => lbl);
          if (missing.length > 0) return;
        }
        if (dir > 0 && override) {
          d.decisionLog.unshift({
            id: `DEC-${String(d.decisionLog.length + 1).padStart(4, '0')}`,
            date: todayIso(),
            title: `Owner Override: Advance ${item.id} to Stage ${target}`,
            gate: 'Scope',
            owner: 'Owner',
            status: 'Approved',
            rationale: 'Explicit owner override past unchecked stage exit gate.',
            outcome: `Moved to Stage ${target}`,
          });
        }
        item.stage = target;
        next = target;
      });
      return next;
    },

    getMissingPipelineChecks(itemId: string): string[] {
      const item = store.getData().pipelineItems.find((x) => x.id === itemId);
      if (!item) return [];
      const reqs: Array<[keyof PipelineChecks, string]> = [];
      if (item.stage === 2) reqs.push(['spec', 'Curriculum Spec']);
      if (item.stage === 3) reqs.push(['pdfs', 'US Letter + A4 PDFs'], ['guide', 'Human-Authored Guide']);
      if (item.stage === 4) reqs.push(['qa', 'Educational QA (>=95%)']);
      if (item.stage === 5) reqs.push(['legal', 'Non-Affiliation Disclaimer']);
      return reqs.filter(([k]) => !item.checks[k]).map(([, lbl]) => lbl);
    },

    pushAeoToCatalog(aeoId: string): { ok: boolean; skuId: string } {
      let ok = false;
      let skuId = 'SKU-DEMO-001';
      store.updateData((d) => {
        const aeo = d.aeoDiffs.find((x) => x.id === aeoId);
        if (!aeo) return;
        skuId = aeo.skuId || d.catalogProducts[0]?.id || 'SKU-DEMO-001';
        const diffId = `LD-AEO-${aeo.id}`;
        const existing = d.listingDiffs.find((x) => x.id === diffId);
        if (existing) {
          existing.original = aeo.original;
          existing.proposed = aeo.proposed;
          existing.status = 'Pending';
        } else {
          d.listingDiffs.unshift({
            id: diffId,
            tab: 'Description',
            field: `AEO Q&A (${aeo.id}): ${aeo.question}`,
            badge: aeo.evidenceLabel === 'Verified' ? 'High' : 'Medium',
            points: 4,
            source: 'AEO',
            original: aeo.original,
            proposed: aeo.proposed,
            status: 'Pending',
          });
        }
        ok = true;
      });
      return { ok, skuId };
    },

    togglePipelineCheck(itemId: string, key: keyof PipelineChecks, checked: boolean): void {
      store.updateData((d) => {
        const item = d.pipelineItems.find((x) => x.id === itemId);
        if (item) item.checks[key] = checked;
      });
    },

    sendPipelineToCatalog(itemId: string): string | null {
      let title: string | null = null;
      store.updateData((d) => {
        const item = d.pipelineItems.find((x) => x.id === itemId);
        if (!item) return;
        title = item.title;
        if (!d.catalogProducts.some((c) => c.title === item.title)) {
          d.catalogProducts.unshift({
            id: `SKU-NEW-${item.id.replace('PIP-', '')}`,
            title: item.title,
            format: 'US Letter + A4 • Newly Launched',
            tier: item.tier,
            price: item.price,
            views: 120,
            orders: 5,
            netRev: +(5 * item.price * 0.875).toFixed(2),
            feeDrag: 12.5,
            changeType: 'Mockup + Listing',
            suggestedAction: 'Collect 30-day launch baseline & check Slot 1 mobile crop',
            priority: 'Medium',
            visualBefore: 'Initial launch thumbnail.',
            visualAfter: 'Refine Slot 1 hook based on first 30 days of search click telemetry.',
            visualChecklist: ['Verify 4:3 mobile crop on Slot 1', 'Check real interior preview legibility'],
            textOriginal: item.title,
            textProposed: `${item.title} | Science of Reading Printable US Letter & A4`,
            textNotes: ['Review first 30 days of anonymized search terms'],
            workflowStatus: 'Pending Approval',
            ownerComments: '',
            approvedAt: null,
            deployedAt: null,
            postViews: 200,
            postOrders: 11,
            postLogged: false,
          });
        }
      });
      return title;
    },

    // --- Catalog & Improvement Loop ---
    saveCatalogComments(skuId: string, comments: string): void {
      store.updateData((d) => {
        const p = d.catalogProducts.find((x) => x.id === skuId);
        if (p) p.ownerComments = comments.trim();
      });
    },

    requestCatalogRevision(skuId: string, comments: string): void {
      store.updateData((d) => {
        const p = d.catalogProducts.find((x) => x.id === skuId);
        if (!p) return;
        p.ownerComments = comments.trim();
        p.workflowStatus = 'Revision Requested';
      });
    },

    approveCatalogChange(skuId: string, comments: string): void {
      store.updateData((d) => {
        const p = d.catalogProducts.find((x) => x.id === skuId);
        if (!p) return;
        p.ownerComments = comments.trim();
        p.workflowStatus = 'Approved';
        p.approvedAt = todayIso();
      });
    },

    markCatalogDeployed(skuId: string, comments: string): boolean {
      let ok = false;
      store.updateData((d) => {
        const p = d.catalogProducts.find((x) => x.id === skuId);
        if (!p || (p.workflowStatus !== 'Approved' && p.workflowStatus !== 'Deployed')) return;
        p.ownerComments = comments.trim();
        p.workflowStatus = 'Deployed';
        p.deployedAt = todayIso();
        p.postLogged = true;
        ok = true;
      });
      return ok;
    },

    updatePostDeployMetrics(skuId: string, postViews: number, postOrders: number): void {
      store.updateData((d) => {
        const p = d.catalogProducts.find((x) => x.id === skuId);
        if (!p) return;
        p.postViews = Math.max(1, postViews);
        p.postOrders = Math.max(0, postOrders);
        p.postLogged = true;
      });
    },

    logPostDeployOutcome(skuId: string): boolean {
      let ok = false;
      store.updateData((d) => {
        const p = d.catalogProducts.find((x) => x.id === skuId);
        if (!p) return;
        const baseOpv = p.views > 0 ? (p.orders / p.views) * 100 : 0;
        const postOpv = p.postViews > 0 ? (p.postOrders / p.postViews) * 100 : 0;
        const delta = postOpv - baseOpv;
        const revDelta = p.postOrders * p.price * (1 - p.feeDrag / 100) - p.netRev;
        d.decisionLog.unshift({
          id: `DEC-${String(d.decisionLog.length + 1).padStart(4, '0')}`,
          date: todayIso(),
          title: `${p.changeType}: ${p.title} (${p.id})`,
          gate: 'Publishing',
          owner: 'Owner',
          status: 'Deployed',
          rationale: p.ownerComments || 'Approved visual & listing refactor and marked deployed.',
          outcome: `${postOpv.toFixed(2)}% OPV (${delta >= 0 ? '+' : ''}${delta.toFixed(2)} pts • ${revDelta >= 0 ? '+' : ''}$${revDelta.toFixed(0)}/mo)`,
        });
        ok = true;
      });
      return ok;
    },

    // --- Decisions & Decision Log ---
    decideGate(id: string, status: PendingDecision['status']): boolean {
      let found = false;
      store.updateData((d) => {
        const gate = d.decisions.find((x) => x.id === id);
        if (!gate) return;
        gate.status = status;
        found = true;
        const today = todayIso();
        const existing = d.decisionLog.find((x) => x.id === id);
        const mappedStatus: DecisionLogEntry['status'] =
          status === 'Revision Requested' ? 'Pending' : status;
        if (status === 'Approved' && gate.targetType === 'sku' && gate.targetId) {
          const sku = d.catalogProducts.find((p) => p.id === gate.targetId);
          if (sku && sku.workflowStatus !== 'Deployed') {
            sku.workflowStatus = 'Approved';
            sku.approvedAt = today;
          }
        }
        if (existing) {
          existing.status = mappedStatus;
          existing.date = today;
        } else {
          d.decisionLog.unshift({
            id: gate.id,
            date: today,
            title: gate.title,
            gate: gate.gate,
            owner: 'Owner',
            status: mappedStatus,
            rationale: gate.brief.decision,
            outcome: status === 'Approved' ? 'Unlocked for execution' : status,
          });
        }
      });
      return found;
    },

    cycleDecisionLogStatus(id: string): string | null {
      let nextStatus: string | null = null;
      const order: DecisionLogEntry['status'][] = [
        'Pending',
        'Approved',
        'Deployed',
        'Deferred',
        'Rejected',
      ];
      store.updateData((d) => {
        const row = d.decisionLog.find((x) => x.id === id);
        if (!row) return;
        row.status = order[(order.indexOf(row.status) + 1) % order.length];
        nextStatus = row.status;
      });
      return nextStatus;
    },

    logDecision(input: {
      title: string;
      gate: string;
      status: DecisionLogEntry['status'];
      rationale: string;
      outcome: string;
    }): void {
      store.updateData((d) => {
        d.decisionLog.unshift({
          id: `DEC-${String(d.decisionLog.length + 1).padStart(4, '0')}`,
          date: todayIso(),
          title: input.title,
          gate: input.gate,
          owner: 'Owner',
          status: input.status,
          rationale: input.rationale || 'Logged by owner.',
          outcome: input.outcome || 'Tracking',
        });
      });
    },

    // --- Strategy & Financials ---
    advancePillar(id: string, delta = 10): number | null {
      let pct: number | null = null;
      store.updateData((d) => {
        const sp = d.strategyPillars.find((x) => x.id === id);
        if (!sp) return;
        if (delta > 0 && sp.pct >= 100) {
          sp.pct = 10;
        } else {
          sp.pct = Math.max(0, Math.min(100, sp.pct + delta));
        }
        sp.status = sp.pct >= 80 ? 'On Track' : sp.pct >= 40 ? 'Active' : 'In Progress';
        pct = sp.pct;
      });
      return pct;
    },

    advanceSprint(id: string): void {
      store.updateData((d) => {
        const sp = d.sprints.find((x) => x.id === id);
        if (!sp) return;
        sp.pct = sp.pct >= 100 ? 0 : Math.min(100, sp.pct + 25);
        sp.status = sp.pct >= 100 ? 'Complete' : sp.pct > 0 ? 'Active' : 'Queued';
      });
    },

    adjustSprintHours(id: string, delta: number): void {
      store.updateData((d) => {
        const sp = d.sprints.find((x) => x.id === id);
        if (!sp) return;
        sp.hoursLogged = Math.max(0, (sp.hoursLogged ?? 0) + delta);
      });
    },

    addSprint(input: {
      name: string;
      owner: string;
      startDay: number;
      endDay: number;
      hoursBudget: number;
      estimatedLift: number;
    }): string {
      const id = `sp-${Date.now().toString().slice(-4)}`;
      store.updateData((d) => {
        const start = Math.max(1, Math.min(90, input.startDay));
        const end = Math.max(start, Math.min(90, input.endDay));
        d.sprints.push({
          id,
          name: input.name || 'New Sprint',
          window: `Days ${start}–${end}`,
          hours: `${input.hoursBudget}h`,
          lift: `+$${input.estimatedLift.toLocaleString()} (est.)`,
          pct: 0,
          status: 'Queued',
          hoursBudget: input.hoursBudget,
          hoursLogged: 0,
          owner: input.owner || 'Chief of Staff',
          startDay: start,
          endDay: end,
          estimatedLift: input.estimatedLift,
          actualLift: 0,
          deliverables: ['Define milestone checklist'],
          linkedSkuIds: [],
        });
      });
      return id;
    },

    addSpendEntry(input: {
      category: 'VA' | 'Tooling' | 'Listing Fees' | 'Other';
      description: string;
      amount: number;
      status: 'Approved' | 'Pending' | 'Recurring ($0)';
      approvedBy?: string;
    }): string {
      const id = `SPN-${Date.now().toString().slice(-4)}`;
      store.updateData((d) => {
        d.spendEntries.unshift({
          id,
          date: todayIso(),
          category: input.category,
          description: input.description || 'Logged expense',
          amount: Math.max(0, input.amount),
          status: input.status,
          approvedBy: input.approvedBy || 'Owner',
        });
        d.vaSpendActual = d.spendEntries
          .filter((e) => e.status === 'Approved')
          .reduce((sum, e) => sum + e.amount, 0);
      });
      return id;
    },

    updateBudgetCaps(input: {
      vaBudgetCap: number;
      monthlyRevenueTarget: number;
      ownerHoursCap: number;
    }): void {
      store.updateData((d) => {
        if (input.vaBudgetCap > 0) d.vaBudgetCap = input.vaBudgetCap;
        if (input.monthlyRevenueTarget > 0) d.monthlyRevenueTarget = input.monthlyRevenueTarget;
        if (input.ownerHoursCap > 0) d.ownerHoursCap = input.ownerHoursCap;
      });
    },

    // --- Agents, Queues & Automations ---
    saveResponsibilityPrompt(agentId: string, respId: string, prompt: string): boolean {
      let ok = false;
      store.updateData((d) => {
        const ag = d.agents.find((x) => x.id === agentId);
        const rp = ag?.responsibilities.find((r) => r.id === respId);
        if (!rp) return;
        rp.prompt = prompt.trim();
        ok = true;
      });
      return ok;
    },

    advanceAgentTask(agentId: string, taskId: string): number | null {
      let next: number | null = null;
      store.updateData((d) => {
        const ag = d.agents.find((x) => x.id === agentId);
        const task = ag?.currentTasks.find((t) => t.id === taskId);
        if (!task) return;
        task.progress = Math.min(100, task.progress + 10);
        if (task.progress >= 100) task.status = 'Verified';
        next = task.progress;
      });
      return next;
    },

    promoteFutureTask(agentId: string, taskId: string): string | null {
      let title: string | null = null;
      store.updateData((d) => {
        const ag = d.agents.find((x) => x.id === agentId);
        if (!ag) return;
        const idx = ag.futureTasks.findIndex((t) => t.id === taskId);
        if (idx < 0) return;
        const [ft] = ag.futureTasks.splice(idx, 1);
        title = ft.title;
        ag.currentTasks.unshift({
          id: ft.id.replace('FUT-', 'TASK-'),
          title: ft.title,
          priority: 'P2',
          progress: 10,
          due: ft.window,
          status: 'In Progress',
        });
      });
      return title;
    },

    toggleAgentStatus(agentId: string): Agent['status'] | null {
      let next: Agent['status'] | null = null;
      store.updateData((d) => {
        const a = d.agents.find((x) => x.id === agentId);
        if (!a) return;
        a.status = a.status === 'Active' ? 'Paused' : 'Active';
        next = a.status;
      });
      return next;
    },

    setAgentTier(agentId: string, tier: AutonomyTier): void {
      store.updateData((d) => {
        const a = d.agents.find((x) => x.id === agentId);
        if (a) a.tier = tier;
      });
    },

    runAgentCheck(agentId: string): string | null {
      let name: string | null = null;
      store.updateData((d) => {
        const a = d.agents.find((x) => x.id === agentId);
        if (!a) return;
        name = a.name;
        a.lastRun = 'Just now';
        a.progress = Math.min(100, a.progress + 5);
        a.logs.unshift({
          time: 'Just now',
          text: `Manual demo health check completed on ${a.task}.`,
          ok: true,
        });
        if (a.logs.length > 5) a.logs.pop();
      });
      return name;
    },

    addQueueItem(title: string, agent: string, priority: string): void {
      store.updateData((d) => {
        d.queues.push({
          id: `INIT-${String(d.queues.length + 1).padStart(6, '0')}`,
          title,
          queue: 2,
          priority,
          stage: 'Prioritized',
          agent,
          progress: 10,
        });
      });
    },

    moveQueueItem(id: string, dir: number): { ok: true; queue: number } | { ok: false; reason: string } {
      let result: { ok: true; queue: number } | { ok: false; reason: string } = {
        ok: false,
        reason: 'Item not found.',
      };
      store.updateData((d) => {
        const item = d.queues.find((q) => q.id === id);
        if (!item) return;
        const target = Math.max(1, Math.min(4, item.queue + dir)) as 1 | 2 | 3 | 4;
        if (target === 1 && item.queue !== 1 && d.queues.filter((q) => q.queue === 1).length >= 2) {
          result = {
            ok: false,
            reason: 'Blocked: Queue 1 Active WIP Cap is strictly locked at 2 projects.',
          };
          return;
        }
        item.queue = target;
        result = { ok: true, queue: target };
      });
      return result;
    },

    toggleAutomation(id: string): string | null {
      let status: string | null = null;
      store.updateData((d) => {
        const a = d.automations.find((x) => x.id === id);
        if (!a) return;
        a.status = a.status === 'Active' ? 'Paused' : 'Active';
        status = a.status;
      });
      return status;
    },

    runAutomation(id: string): string | null {
      let name: string | null = null;
      store.updateData((d) => {
        const a = d.automations.find((x) => x.id === id);
        if (!a) return;
        a.lastRun = 'Just now';
        name = a.name;
      });
      return name;
    },

    // --- Personas & Curriculum ---
    logEvidence(personaId: string, code: string, label: string): boolean {
      let ok = false;
      store.updateData((d) => {
        const p = d.personas.find((x) => x.id === personaId);
        if (!p) return;
        p.pains.push({ code: code || 'CP-NEW', label: label || 'New field observation', status: 'Verified' });
        p.evidenceCount += 1;
        ok = true;
      });
      return ok;
    },

    toggleMicroSkill(id: string, done: boolean): void {
      store.updateData((d) => {
        const ms = d.microSkills.find((m) => m.id === id);
        if (ms) ms.done = done;
      });
    },

    setRubricScore(key: string, score: number): void {
      store.updateData((d) => {
        const r = d.rubric.find((x) => x.key === key);
        if (r) r.score = Math.max(0, Math.min(r.max, score));
      });
    },

    // --- Storefront, AEO & Listing Review ---
    toggleStorefrontStep(id: string): void {
      store.updateData((d) => {
        const st = d.storefrontSteps.find((x) => x.id === id);
        if (st) st.done = !st.done;
      });
    },

    setAeoDiffStatus(id: string, status: 'Accepted' | 'Rejected'): void {
      store.updateData((d) => {
        const item = d.aeoDiffs.find((x) => x.id === id);
        if (item) item.status = status;
      });
    },

    logAeoObservation(input: {
      engine: AeoEngine;
      surfaceMode: string;
      runType: AeoRunType;
      audience: 'Parent' | 'Teacher' | 'Homeschool';
      market: string;
      skuId: string;
      prompt: string;
      outcome: AeoOutcome;
      returnedUrlOrId: string;
      factualErrors: string;
      checkoutEligible: 'Verified' | 'Not Eligible' | 'Unknown';
    }): string {
      const id = `OBS-${Date.now().toString().slice(-4)}`;
      store.updateData((d) => {
        d.aeoObservations.unshift({
          id,
          engine: input.engine,
          surfaceMode: input.surfaceMode || 'Default mode',
          runType: input.runType,
          audience: input.audience,
          market: input.market || 'Unknown',
          listingVersion: 'v1.4 (Manual Log)',
          date: todayIso(),
          prompt: input.prompt || 'Unbranded fresh-chat query',
          outcome: input.outcome,
          returnedUrlOrId: input.returnedUrlOrId || 'None recorded',
          factualErrors: input.factualErrors || 'None noted',
          checkoutEligible: input.checkoutEligible,
          skuId: input.skuId || 'SKU-DEMO-001',
        });
      });
      return id;
    },

    toggleAeoReadAloud(id: string, key: keyof AeoReadAloudChecks): void {
      store.updateData((d) => {
        const item = d.aeoDiffs.find((x) => x.id === id);
        if (!item) return;
        const current = item.readAloudChecks ?? {
          parentAction: false,
          teacherFit: false,
          formatPrepClear: false,
          noHypeClaims: false,
        };
        current[key] = !current[key];
        item.readAloudChecks = current;
      });
    },

    setClaimStatus(id: string, status: AeoClaimStatus): void {
      store.updateData((d) => {
        const claim = d.aeoClaimEvidence.find((x) => x.id === id);
        if (claim) claim.status = status;
      });
    },

    setListingDiffStatus(id: string, status: 'Accepted' | 'Rejected'): void {
      store.updateData((d) => {
        const item = d.listingDiffs.find((x) => x.id === id);
        if (!item) return;
        item.status = status;
        const earned = d.listingDiffs
          .filter((r) => r.status === 'Accepted')
          .reduce((s, r) => s + r.points, 0);
        d.flagshipAuditScore = Math.min(100, 76 + earned);
      });
    },

    // --- Memory ---
    runFreshnessAudit(): number {
      let fixed = 0;
      store.updateData((d) => {
        d.memoryLayers.forEach((l) => {
          if (l.stale) {
            l.stale = false;
            l.freshness = 'Fresh (Just audited)';
            fixed += 1;
          }
        });
      });
      return fixed;
    },

    resetAll(): void {
      store.resetAll();
    },
  };
}

export type Actions = ReturnType<typeof createActions>;
