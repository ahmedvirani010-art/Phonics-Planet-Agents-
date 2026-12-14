import express from 'express';
import path from 'node:path';
import { createServer as createViteServer } from 'vite';
import { GovernanceViolationError } from './server/auth/governanceEnforcer.ts';
import { DrivePersistenceError, driveAdapter } from './server/integrations/googleDriveAdapter.ts';
import { commandService } from './server/services/commandService.ts';
import {
  AiPlannerError,
  buildManualStructuredTemplate,
  generateInstructionPlanWithGemini,
} from './server/services/instructionPlanner.ts';
import { SchemaValidationError } from './server/validation/schemaValidator.ts';

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '1mb' }));

  const getActor = (req: express.Request) =>
    commandService.enforcer.resolveActor(req.header('x-pp-actor'));

  // System & Integration Status
  app.get('/api/status', (_req, res) => {
    res.json(commandService.getSystemStatus());
  });

  app.get('/api/audit-log', (_req, res) => {
    res.json({ entries: commandService.enforcer.actionLog.slice(0, 50) });
  });

  // Settings / Mode controls
  app.post('/api/settings/mode', (req, res) => {
    const mode = req.body?.mode;
    if (mode !== 'demonstration' && mode !== 'production') {
      return res.status(400).json({ error: 'Invalid mode. Must be "demonstration" or "production".' });
    }
    driveAdapter.setMode(mode);
    return res.json(commandService.getSystemStatus());
  });

  app.post('/api/settings/drive-simulation', (req, res) => {
    const state = req.body?.state;
    if (!['none', 'read_only', 'unavailable', 'conflict'].includes(state)) {
      return res.status(400).json({ error: 'Invalid simulated Drive state.' });
    }
    driveAdapter.setSimulatedDriveState(state);
    return res.json(commandService.getSystemStatus());
  });

  app.post('/api/settings/reset-demo', (_req, res) => {
    driveAdapter.resetDemoData();
    return res.json(commandService.getSystemStatus());
  });

  // 1. Overview Dashboard
  app.get('/api/overview', (_req, res, next) => {
    try {
      res.json(commandService.getOverview());
    } catch (err) {
      next(err);
    }
  });

  // 2. Tasks
  app.get('/api/tasks', (_req, res, next) => {
    try {
      res.json({ tasks: commandService.getTasks() });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/tasks', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { title, objective, assigned_to, expected_deliverable, acceptance_criteria } = req.body ?? {};
      if (!title || !objective || !assigned_to || !expected_deliverable || !Array.isArray(acceptance_criteria) || acceptance_criteria.length === 0) {
        return res.status(400).json({
          error: 'Required fields missing: title, objective, assigned_to, expected_deliverable, and at least one acceptance criterion.',
        });
      }
      const created = commandService.createTask(actor, req.body);
      return res.status(201).json({ task: created });
    } catch (err) {
      next(err);
    }
  });

  app.patch('/api/tasks/:id/status', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { display_status, note } = req.body ?? {};
      if (!display_status) {
        return res.status(400).json({ error: 'display_status is required.' });
      }
      const updated = commandService.updateTaskStatus(actor, req.params.id, display_status, note);
      return res.json({ task: updated });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/tasks/:id/deliverables', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { title, type, summary } = req.body ?? {};
      if (!title || !summary) {
        return res.status(400).json({ error: 'Deliverable title and summary are required.' });
      }
      const updated = commandService.submitDeliverable(actor, req.params.id, {
        title,
        type: type || 'report',
        summary,
        supporting_evidence: Array.isArray(req.body.supporting_evidence) ? req.body.supporting_evidence : [],
        limitations: Array.isArray(req.body.limitations) ? req.body.limitations : [],
        commercial_implications: req.body.commercial_implications,
        risks: Array.isArray(req.body.risks) ? req.body.risks : [],
      });
      return res.status(201).json({ task: updated });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/tasks/:id/commission-qa', (req, res, next) => {
    try {
      const actor = getActor(req);
      const result = commandService.commissionEducationalQa(actor, req.params.id);
      return res.status(201).json(result);
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/tasks/:id/review', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { action, comments, deficiencies, corrective_actions, escalation } = req.body ?? {};
      if (!['accept', 'request_revision', 'reject', 'escalate_to_owner'].includes(action)) {
        return res.status(400).json({ error: 'Invalid CoS review action.' });
      }
      const result = commandService.reviewTaskAsChiefOfStaff(actor, req.params.id, {
        action,
        comments: String(comments ?? ''),
        deficiencies: Array.isArray(deficiencies) ? deficiencies : [],
        corrective_actions: Array.isArray(corrective_actions) ? corrective_actions : [],
        escalation,
      });
      return res.json(result);
    } catch (err) {
      next(err);
    }
  });

  // 3. Initiatives
  app.get('/api/initiatives', (_req, res, next) => {
    try {
      res.json({ initiatives: commandService.getInitiatives() });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/initiatives', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { title, business_objective, expected_commercial_benefit, assigned_agents, acceptance_criteria } =
        req.body ?? {};
      if (!title || !business_objective || !Array.isArray(assigned_agents) || assigned_agents.length === 0) {
        return res.status(400).json({
          error: 'title, business_objective, and at least one assigned agent are required.',
        });
      }
      const created = commandService.createInitiative(actor, {
        title,
        business_objective,
        expected_commercial_benefit: expected_commercial_benefit || 'Validate commercial benefit during scoping',
        priority_score: Number(req.body.priority_score ?? 75),
        authority_tier: req.body.authority_tier ?? 'level_2',
        assigned_agents,
        acceptance_criteria:
          Array.isArray(acceptance_criteria) && acceptance_criteria.length > 0
            ? acceptance_criteria
            : ['Deliver verified business outcome'],
        expected_completion_date: req.body.expected_completion_date ?? null,
        stages: Array.isArray(req.body.stages) ? req.body.stages : undefined,
      });
      return res.status(201).json({ initiative: created });
    } catch (err) {
      next(err);
    }
  });

  // 4. Agents
  app.get('/api/agents', (_req, res, next) => {
    try {
      res.json({ agents: commandService.getAgents() });
    } catch (err) {
      next(err);
    }
  });

  // 5. Review & Approvals + Educational QA
  app.get('/api/reviews', (_req, res, next) => {
    try {
      res.json(commandService.getReviewCenter());
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/approvals/:id/decide', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { decision, comments, conditions } = req.body ?? {};
      if (!['approve', 'reject', 'request_more_info', 'defer'].includes(decision)) {
        return res.status(400).json({ error: 'Invalid owner approval decision.' });
      }
      const updated = commandService.decideOwnerApproval(actor, req.params.id, {
        decision,
        comments,
        conditions: Array.isArray(conditions) ? conditions : [],
      });
      return res.json({ approval: updated });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/qa/:id/verdict', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { verdict, findings, blocking_issues } = req.body ?? {};
      if (!['pass', 'fail', 'needs_revision'].includes(verdict)) {
        return res.status(400).json({ error: 'Invalid Educational QA verdict.' });
      }
      const updated = commandService.recordEducationalQaVerdict(actor, req.params.id, {
        verdict,
        findings: Array.isArray(findings) ? findings : ['Independent educational review recorded.'],
        blocking_issues: Array.isArray(blocking_issues) ? blocking_issues : [],
      });
      return res.json({ qa: updated });
    } catch (err) {
      next(err);
    }
  });

  // 6. Weekly Briefing
  app.get('/api/briefing', (_req, res, next) => {
    try {
      res.json({ briefing: commandService.getWeeklyBriefing() });
    } catch (err) {
      next(err);
    }
  });

  // 7. Owner Natural-Language Instruction Interface
  app.post('/api/instructions/plan', async (req, res, next) => {
    try {
      const instruction = String(req.body?.instruction ?? '').trim();
      const mode = req.body?.mode === 'manual_template' ? 'manual_template' : 'gemini_ai';
      if (instruction.length < 5) {
        return res.status(400).json({ error: 'Please enter a concise business instruction (at least 5 characters).' });
      }
      commandService.enforcer.inspectExternalText(instruction, 'owner_instruction');

      if (mode === 'manual_template') {
        return res.json({ plan: buildManualStructuredTemplate(instruction) });
      }

      const plan = await generateInstructionPlanWithGemini(instruction);
      return res.json({ plan });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/instructions/commit', (req, res, next) => {
    try {
      const actor = getActor(req);
      const { plan, delegate_immediately } = req.body ?? {};
      if (!plan || !plan.proposed_initiative || !Array.isArray(plan.proposed_assignments)) {
        return res.status(400).json({ error: 'Valid proposed plan is required.' });
      }
      const result = commandService.commitInstructionPlan(actor, plan, Boolean(delegate_immediately));
      return res.status(201).json(result);
    } catch (err) {
      next(err);
    }
  });

  // Unified API error handler
  app.use('/api', (err: unknown, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
    if (err instanceof GovernanceViolationError) {
      return res.status(err.statusCode).json({ error: err.message, code: 'GOVERNANCE_VIOLATION' });
    }
    if (err instanceof SchemaValidationError) {
      return res.status(err.statusCode).json({ error: err.message, code: 'SCHEMA_VALIDATION_ERROR' });
    }
    if (err instanceof DrivePersistenceError) {
      return res.status(err.statusCode).json({ error: err.message, code: 'DRIVE_UNAVAILABLE', sync_status: err.syncStatus });
    }
    if (err instanceof AiPlannerError) {
      return res.status(err.statusCode).json({ error: err.message, code: err.code });
    }
    console.error('[Phonics Planet API Error]', err);
    return res.status(500).json({ error: err instanceof Error ? err.message : 'Internal server error' });
  });

  // Frontend serving (Vite dev middleware in dev, static dist in production)
  const isProd = process.env.NODE_ENV === 'production';
  if (!isProd) {
    const vite = await createViteServer({
      server: { middlewareMode: true, hmr: false },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(process.cwd(), 'dist');
    app.use(express.static(distDir));
    app.get('/{*splat}', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  const PORT = Number(process.env.PORT || 3000);
  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Phonics Planet Executive Command Centre listening on http://0.0.0.0:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
