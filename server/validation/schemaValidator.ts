import fs from 'node:fs';
import path from 'node:path';
import Ajv2020Import from 'ajv/dist/2020.js';
import addFormatsImport from 'ajv-formats';
import * as yaml from 'js-yaml';
import type { AgentDirectoryProfile, AgentId, InitiativeStatus } from '../types.ts';
import { AGENT_ACTION_ALLOWLIST } from '../auth/governanceEnforcer.ts';

const Ajv2020 = (Ajv2020Import as unknown as { default?: typeof Ajv2020Import }).default ?? Ajv2020Import;
const addFormats = (addFormatsImport as unknown as { default?: typeof addFormatsImport }).default ?? addFormatsImport;

const REPO_ROOT = process.cwd();
const SCHEMAS_DIR = path.join(REPO_ROOT, 'schemas');
const AGENTS_DIR = path.join(REPO_ROOT, 'agents');

export const INITIATIVE_TRANSITIONS: Record<InitiativeStatus, Set<InitiativeStatus>> = {
  identified: new Set(['researching', 'deferred', 'rejected', 'cancelled']),
  researching: new Set(['validated', 'blocked', 'owner_action_required', 'deferred', 'cancelled']),
  validated: new Set(['prioritized', 'deferred', 'rejected', 'cancelled']),
  prioritized: new Set(['awaiting_approval', 'in_progress', 'blocked', 'deferred', 'cancelled']),
  awaiting_approval: new Set(['approved', 'rejected', 'deferred', 'owner_action_required']),
  approved: new Set(['in_progress', 'blocked', 'cancelled']),
  in_progress: new Set(['quality_review', 'blocked', 'owner_action_required', 'cancelled']),
  quality_review: new Set(['completed', 'in_progress', 'blocked', 'owner_action_required']),
  completed: new Set(['performance_review']),
  performance_review: new Set(),
  blocked: new Set(['researching', 'prioritized', 'in_progress', 'quality_review', 'cancelled']),
  owner_action_required: new Set(['researching', 'prioritized', 'approved', 'in_progress', 'rejected', 'cancelled']),
  deferred: new Set(['identified', 'prioritized', 'cancelled']),
  rejected: new Set(),
  cancelled: new Set(),
};

const REQUIRED_AGENT_FILES = [
  'IDENTITY.md',
  'SOUL.md',
  'AGENTS.md',
  'RESPONSIBILITIES.md',
  'MEMORY.md',
  'TOOLS.yaml',
  'WORKFLOWS.yaml',
  'EVALUATION.md',
  'README.md',
];

const REQUIRED_FRONTMATTER_KEYS = [
  'id',
  'name',
  'version',
  'status',
  'reports_to',
  'department',
  'phase',
  'authority_level',
  'memory_provider',
];

export class SchemaValidationError extends Error {
  statusCode = 400;
  constructor(message: string) {
    super(message);
    this.name = 'SchemaValidationError';
  }
}

class RepoSchemaValidator {
  private ajv: InstanceType<typeof Ajv2020>;
  public readonly loadedSchemas: string[] = [];

  constructor() {
    this.ajv = new Ajv2020({ strict: false, allErrors: true });
    addFormats(this.ajv);
    this.loadSchemas();
  }

  private loadSchemas(): void {
    if (!fs.existsSync(SCHEMAS_DIR)) return;
    const files = fs
      .readdirSync(SCHEMAS_DIR)
      .filter((f) => f.endsWith('.schema.json'))
      .sort((a, b) => (a === '_base.schema.json' ? -1 : b === '_base.schema.json' ? 1 : a.localeCompare(b)));

    for (const file of files) {
      const fullPath = path.join(SCHEMAS_DIR, file);
      const raw = JSON.parse(fs.readFileSync(fullPath, 'utf-8'));
      const schemaId: string = raw.$id ?? file;
      if (!this.ajv.getSchema(schemaId)) {
        this.ajv.addSchema(raw, schemaId);
      }
      if (!this.ajv.getSchema(file)) {
        this.ajv.addSchema({ ...raw, $id: file }, file);
      }
      this.loadedSchemas.push(file.replace('.schema.json', ''));
    }
  }

  public validateRecord(schemaName: string, record: unknown): void {
    const fileKey = `${schemaName}.schema.json`;
    const validate = this.ajv.getSchema(fileKey);
    if (!validate) {
      throw new SchemaValidationError(`Unknown repository schema: ${schemaName}`);
    }
    const ok = validate(record);
    if (!ok) {
      const details = (validate.errors ?? [])
        .map((e) => `${e.instancePath || '/'} ${e.message ?? 'invalid'}`)
        .join('; ');
      throw new SchemaValidationError(`Schema '${schemaName}' validation failed: ${details}`);
    }
  }

  public validateInitiativeTransition(currentStatus: InitiativeStatus, nextStatus: InitiativeStatus): void {
    if (currentStatus === nextStatus) return;
    const allowed = INITIATIVE_TRANSITIONS[currentStatus];
    if (!allowed || !allowed.has(nextStatus)) {
      throw new SchemaValidationError(
        `Invalid initiative lifecycle transition '${currentStatus}' -> '${nextStatus}'. Permitted: ${[...(allowed ?? [])].join(', ') || 'none'}.`
      );
    }
  }

  public validateRepository(): string[] {
    const errors: string[] = [];

    // Validate YAML files in governance, workflows, agents
    const yamlDirs = ['governance', 'workflows', 'agents'];
    for (const dirName of yamlDirs) {
      const dirPath = path.join(REPO_ROOT, dirName);
      if (!fs.existsSync(dirPath)) continue;
      for (const filePath of walkFiles(dirPath, (f) => f.endsWith('.yaml'))) {
        try {
          yaml.load(fs.readFileSync(filePath, 'utf-8'));
        } catch (err) {
          errors.push(`Invalid YAML in ${path.relative(REPO_ROOT, filePath)}: ${(err as Error).message}`);
        }
      }
    }

    // Validate JSON Schemas
    if (fs.existsSync(SCHEMAS_DIR)) {
      for (const file of fs.readdirSync(SCHEMAS_DIR).filter((f) => f.endsWith('.schema.json'))) {
        try {
          JSON.parse(fs.readFileSync(path.join(SCHEMAS_DIR, file), 'utf-8'));
        } catch (err) {
          errors.push(`Invalid JSON Schema ${file}: ${(err as Error).message}`);
        }
      }
    }

    // Validate agent directories & frontmatter
    if (fs.existsSync(AGENTS_DIR)) {
      for (const entry of fs.readdirSync(AGENTS_DIR, { withFileTypes: true })) {
        if (!entry.isDirectory()) continue;
        const agentDir = path.join(AGENTS_DIR, entry.name);
        for (const reqFile of REQUIRED_AGENT_FILES) {
          if (!fs.existsSync(path.join(agentDir, reqFile))) {
            errors.push(`Agent ${entry.name} missing ${reqFile}`);
          }
        }
        const identityPath = path.join(agentDir, 'IDENTITY.md');
        if (fs.existsSync(identityPath)) {
          try {
            const fm = extractFrontmatter(fs.readFileSync(identityPath, 'utf-8'));
            for (const key of REQUIRED_FRONTMATTER_KEYS) {
              if (!(key in fm)) {
                errors.push(`agents/${entry.name}/IDENTITY.md missing frontmatter key '${key}'`);
              }
            }
          } catch (err) {
            errors.push(`agents/${entry.name}/IDENTITY.md: ${(err as Error).message}`);
          }
        }
      }
    }

    return errors;
  }

  public loadAgentDirectory(): AgentDirectoryProfile[] {
    const definitions: Array<{
      slug?: string;
      id: AgentId;
      fallbackName: string;
      roleType: 'orchestrator' | 'specialist' | 'on_demand_skill';
      responsibilities: string[];
      skills: string[];
      workingMemoryLabel: string;
      workingMemoryFileId: string;
      performance: AgentDirectoryProfile['recent_performance'];
    }> = [
      {
        slug: 'chief-of-staff',
        id: 'agent-chief-of-staff',
        fallbackName: 'Chief of Staff',
        roleType: 'orchestrator',
        responsibilities: [
          'Business prioritization and initiative management',
          'Task delegation and cross-agent coordination',
          'Deliverable quality review and revision routing',
          'Resource allocation and knowledge governance',
          'Executive reporting and Level 3 owner decision escalation',
        ],
        skills: ['initiative-prioritization', 'task-delegation', 'deliverable-quality-assurance', 'decision-proposal', 'approval-verification', 'knowledge-promotion'],
        workingMemoryLabel: '07 - Agent Working Memory / Chief of Staff',
        workingMemoryFileId: 'drive-wm-cos-001',
        performance: {
          completed_30d: 14,
          revision_rate: '0% (Reviewer)',
          last_activity_at: '2026-12-13T17:10:00Z',
          last_activity_summary: 'Prepared Level 3 approval packet APR-000001 for Etsy listing update',
        },
      },
      {
        slug: 'customer-intelligence',
        id: 'agent-customer-intelligence',
        fallbackName: 'Customer Intelligence Agent',
        roleType: 'specialist',
        responsibilities: [
          'Customer persona research and segmentation',
          'Customer pain analysis across homeschool and K-2 teachers',
          'Purchasing motivations and demand validation',
          'Search behaviour and evidence-backed customer insights',
        ],
        skills: ['memory-retrieval', 'evidence-validation', 'memory-handoff'],
        workingMemoryLabel: '07 - Agent Working Memory / Customer Intelligence',
        workingMemoryFileId: 'drive-wm-ci-002',
        performance: {
          completed_30d: 6,
          revision_rate: '12%',
          last_activity_at: '2026-12-13T16:25:00Z',
          last_activity_summary: 'Submitted parent blending-stall evidence synthesis (EVD-000014)',
        },
      },
      {
        slug: 'product-innovation',
        id: 'agent-product-innovation',
        fallbackName: 'Product Innovation & Commercial Intelligence Agent',
        roleType: 'specialist',
        responsibilities: [
          'Market-gap analysis and product opportunity assessment',
          'Commercial feasibility, differentiation, and profitability analysis',
          'Detailed VA-ready phonics product specifications',
        ],
        skills: ['memory-retrieval', 'evidence-validation', 'decision-proposal', 'memory-handoff'],
        workingMemoryLabel: '07 - Agent Working Memory / Product Innovation',
        workingMemoryFileId: 'drive-wm-pi-003',
        performance: {
          completed_30d: 5,
          revision_rate: '20%',
          last_activity_at: '2026-12-13T15:40:00Z',
          last_activity_summary: 'Revising CVC Decodable Mini-Books VA spec following QA-000002',
        },
      },
      {
        slug: 'seo-marketplace',
        id: 'agent-seo-marketplace',
        fallbackName: 'SEO & Marketplace Agent',
        roleType: 'specialist',
        responsibilities: [
          'Etsy and TpT listing audits and conversion optimization',
          'Keyword research and marketplace discoverability',
          'Competitor benchmarking and listing draft preparation',
        ],
        skills: ['memory-retrieval', 'evidence-validation', 'memory-handoff'],
        workingMemoryLabel: '07 - Agent Working Memory / SEO Marketplace',
        workingMemoryFileId: 'drive-wm-seo-004',
        performance: {
          completed_30d: 7,
          revision_rate: '14%',
          last_activity_at: '2026-12-13T14:55:00Z',
          last_activity_summary: 'Delivered optimized Etsy title, tags, and thumbnail brief for CVC Word Builders',
        },
      },
      {
        slug: 'aeo-brand-authority',
        id: 'agent-aeo-brand-authority',
        fallbackName: 'AEO & Brand Authority Agent',
        roleType: 'specialist',
        responsibilities: [
          'Customer question mapping and answer-engine discoverability',
          'Educational content opportunities grounded in Science of Reading',
          'Brand authority development and Reddit/Quora participation drafts',
        ],
        skills: ['memory-retrieval', 'evidence-validation', 'memory-handoff'],
        workingMemoryLabel: '07 - Agent Working Memory / AEO Brand Authority',
        workingMemoryFileId: 'drive-wm-aeo-005',
        performance: {
          completed_30d: 4,
          revision_rate: '0%',
          last_activity_at: '2026-12-12T19:15:00Z',
          last_activity_summary: 'Submitted structured FAQ matrix for parent blending questions',
        },
      },
      {
        slug: 'faceless-marketing',
        id: 'agent-faceless-marketing',
        fallbackName: 'Faceless Marketing Agent',
        roleType: 'specialist',
        responsibilities: [
          'Organic content strategy and campaign planning',
          'Pinterest marketing and faceless short-form video scripts',
          'Product demonstrations, repurposing, and performance measurement',
        ],
        skills: ['memory-retrieval', 'memory-handoff'],
        workingMemoryLabel: '07 - Agent Working Memory / Faceless Marketing',
        workingMemoryFileId: 'drive-wm-fm-006',
        performance: {
          completed_30d: 5,
          revision_rate: '17%',
          last_activity_at: '2026-12-13T11:30:00Z',
          last_activity_summary: 'Drafted 14-day Pinterest pin batch and tabletop demo script for approval',
        },
      },
      {
        id: 'skill-educational-quality-assurance',
        fallbackName: 'Independent Educational Quality Assurance',
        roleType: 'on_demand_skill',
        responsibilities: [
          'Science of Reading accuracy and phonics sequencing verification',
          'Strict decodability audit against taught grapheme-phoneme scope',
          'Learner readiness and validation of all instructional claims',
          'Independent pass/fail gate that cannot be overridden by commercial urgency',
        ],
        skills: ['educational-quality-assurance'],
        workingMemoryLabel: '09 - Business Deliverables / Educational QA Reports',
        workingMemoryFileId: 'drive-qa-reports-007',
        performance: {
          completed_30d: 4,
          revision_rate: 'Independent Gate',
          last_activity_at: '2026-12-13T13:20:00Z',
          last_activity_summary: 'Issued fail verdict on QA-000002 (untaught vowel teams in CVC deck)',
        },
      },
    ];

    return definitions.map((def) => {
      let fm: Record<string, unknown> = {};
      let mission = '';
      if (def.slug) {
        const identityPath = path.join(AGENTS_DIR, def.slug, 'IDENTITY.md');
        if (fs.existsSync(identityPath)) {
          const text = fs.readFileSync(identityPath, 'utf-8');
          try {
            fm = extractFrontmatter(text);
          } catch {
            fm = {};
          }
          const missionMatch = text.match(/## Mission\s+([\s\S]+?)(\n## |$)/);
          if (missionMatch) {
            mission = missionMatch[1].trim();
          }
        }
      } else {
        mission =
          'Independent on-demand review function protecting Science of Reading accuracy, decodability integrity, and learner readiness across every educational deliverable.';
      }

      return {
        id: def.id,
        name: def.fallbackName,
        department: String(fm.department ?? (def.roleType === 'on_demand_skill' ? 'independent-qa-skill' : 'operations')),
        role_type: def.roleType,
        authority_level: String(fm.authority_level ?? (def.roleType === 'on_demand_skill' ? 'independent-review-gate' : 'specialist')),
        reports_to: String(fm.reports_to ?? (def.id === 'agent-chief-of-staff' ? 'owner' : 'agent-chief-of-staff')),
        version: String(fm.version ?? '1.0.0'),
        status: String(fm.status ?? 'active'),
        mission,
        responsibilities: def.responsibilities,
        applicable_skills: def.skills,
        allowed_actions: Array.from(AGENT_ACTION_ALLOWLIST[def.id] ?? []),
        working_memory_ref: {
          folder_label: def.workingMemoryLabel,
          drive_file_id: def.workingMemoryFileId,
        },
        recent_performance: def.performance,
      };
    });
  }
}

function extractFrontmatter(text: string): Record<string, unknown> {
  if (!text.startsWith('---\n')) {
    throw new Error('Missing YAML frontmatter');
  }
  const end = text.indexOf('\n---\n', 4);
  if (end === -1) {
    throw new Error('Unterminated YAML frontmatter');
  }
  return (yaml.load(text.slice(4, end)) as Record<string, unknown>) ?? {};
}

function walkFiles(dir: string, predicate: (filePath: string) => boolean): string[] {
  const results: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === 'node_modules' || entry.name === '.git' || entry.name === '.venv') continue;
      results.push(...walkFiles(full, predicate));
    } else if (predicate(full)) {
      results.push(full);
    }
  }
  return results;
}

export const schemaValidator = new RepoSchemaValidator();
