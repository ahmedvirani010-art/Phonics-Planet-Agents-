import type {
  ActivityEntry,
  ApprovalRecord,
  CommandMode,
  DriveSyncStatus,
  InitiativeRecord,
  QualityReviewRecord,
  TaskRecord,
  WeeklyBriefing,
} from '../types.ts';
import { schemaValidator } from '../validation/schemaValidator.ts';

export class DrivePersistenceError extends Error {
  statusCode: number;
  syncStatus: DriveSyncStatus;
  constructor(message: string, syncStatus: DriveSyncStatus, statusCode = 503) {
    super(message);
    this.name = 'DrivePersistenceError';
    this.syncStatus = syncStatus;
    this.statusCode = statusCode;
  }
}

export interface DriveSnapshot {
  master_index: {
    schema_version: string;
    project: string;
    drive_file_id: string;
    updated_at: string;
  };
  initiatives: InitiativeRecord[];
  tasks: TaskRecord[];
  approvals: ApprovalRecord[];
  quality_reviews: QualityReviewRecord[];
  weekly_briefing: WeeklyBriefing;
  recent_developments: ActivityEntry[];
  checkpoints: Record<string, { saved_at: string; payload: unknown }>;
}

function createSyntheticDemoSnapshot(): DriveSnapshot {
  const initiatives: InitiativeRecord[] = [
    {
      id: 'INIT-000001',
      schema_version: '1.0.0',
      title: 'CVC Decodable Mini-Books Launch Pack',
      status: 'quality_review',
      created_at: '2026-12-01T09:00:00Z',
      updated_at: '2026-12-13T16:10:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'pending',
      related_records: ['TASK-000001', 'TASK-000002', 'TASK-000003', 'QA-000002', 'APR-000002'],
      evidence_refs: ['EVD-000014', 'KB-000004'],
      record_version: 3,
      authority_tier: 'level_3',
      priority_score: 91,
      acceptance_criteria: [
        '100% decodable against taught short-vowel CVC scope with zero untaught vowel teams',
        'Verified parent demand from at least 5 independent homeschool/K-1 buyer signals',
        'VA-ready print specification and Level 3 owner approval prior to production spend',
      ],
      assigned_agents: [
        'agent-customer-intelligence',
        'agent-product-innovation',
        'skill-educational-quality-assurance',
      ],
      blockers: ['QA-000002 flagged 4 untaught vowel-team words in Book 3 draft'],
      business_objective:
        'Capture kindergarten blending-stall demand with a Science of Reading aligned printable CVC mini-book bundle priced at $14.',
      expected_commercial_benefit: 'Projected $1,100–$1,650 incremental quarterly revenue across Etsy & TpT.',
      coordinator: 'agent-chief-of-staff',
      current_stage: 'Educational QA Remediation',
      stage_progression: [
        { key: 'research', label: 'Research', status: 'completed' },
        { key: 'validation', label: 'Validation', status: 'completed' },
        { key: 'preparation', label: 'VA Specification', status: 'completed' },
        { key: 'review', label: 'Independent QA', status: 'blocked' },
        { key: 'approval', label: 'Owner Approval', status: 'upcoming' },
        { key: 'implementation', label: 'Implementation', status: 'upcoming' },
      ],
      next_action: 'Replace 4 non-decodable words in Book 3 and resubmit to Educational QA',
      next_decision_required: 'Approve $180 VA illustration & layout budget after QA pass (APR-000002)',
      expected_completion_date: '2026-12-22',
      drive_file_id: 'drive-init-000001',
      evidence_summaries: [
        {
          id: 'EVD-000014',
          title: 'Parent interviews & Reddit threads on kindergarten CVC blending stalls',
          source: 'Reddit r/homeschool & Etsy buyer reviews (n=19)',
          validation_status: 'validated',
        },
        {
          id: 'KB-000004',
          title: 'Phonics Planet K-1 Scope & Sequence Standard',
          source: '02 - Shared Business Knowledge',
          validation_status: 'authoritative',
        },
      ],
    },
    {
      id: 'INIT-000002',
      schema_version: '1.0.0',
      title: 'Etsy Core CVC Word Builders Listing Conversion Overhaul',
      status: 'awaiting_approval',
      created_at: '2026-12-03T10:30:00Z',
      updated_at: '2026-12-13T17:10:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'pending',
      related_records: ['TASK-000004', 'TASK-000005', 'APR-000001'],
      evidence_refs: ['EVD-000018', 'QA-000001'],
      record_version: 2,
      authority_tier: 'level_3',
      priority_score: 88,
      acceptance_criteria: [
        'Rewrite title, 13 Etsy tags, and first 3 gallery slide briefs based on search-intent audit',
        'Verify instructional claims with Educational QA before live listing approval',
        'Obtain explicit Level 3 owner authorization before any live Etsy listing edit',
      ],
      assigned_agents: ['agent-seo-marketplace', 'agent-faceless-marketing'],
      blockers: [],
      business_objective:
        'Recover declining Etsy conversion rate (from 3.4% to 2.1% over 6 weeks) on flagship CVC Word Builders pack.',
      expected_commercial_benefit: 'Estimated +35–55% lift in monthly unit velocity without paid ad spend.',
      coordinator: 'agent-chief-of-staff',
      current_stage: 'Awaiting Owner Approval',
      stage_progression: [
        { key: 'research', label: 'Listing Audit', status: 'completed' },
        { key: 'preparation', label: 'Draft & Mockup Brief', status: 'completed' },
        { key: 'review', label: 'CoS & QA Review', status: 'completed' },
        { key: 'approval', label: 'Owner Approval', status: 'current' },
        { key: 'implementation', label: 'Live Update', status: 'upcoming' },
      ],
      next_action: 'Owner review of APR-000001 to authorize live Etsy title/tag & gallery update',
      next_decision_required: 'Authorize live Etsy listing update (APR-000001)',
      expected_completion_date: '2026-12-16',
      drive_file_id: 'drive-init-000002',
      evidence_summaries: [
        {
          id: 'EVD-000018',
          title: 'Etsy 90-day listing funnel drop-off & competitor thumbnail benchmark',
          source: 'Etsy Shop Stats & top-12 organic search comparison',
          validation_status: 'validated',
        },
      ],
    },
    {
      id: 'INIT-000003',
      schema_version: '1.0.0',
      title: 'Two-Week Organic Pinterest & Faceless Video Sprint',
      status: 'awaiting_approval',
      created_at: '2026-12-05T14:00:00Z',
      updated_at: '2026-12-13T12:15:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'pending',
      related_records: ['TASK-000006', 'APR-000003'],
      evidence_refs: ['EVD-000018'],
      record_version: 2,
      authority_tier: 'level_3',
      priority_score: 79,
      acceptance_criteria: [
        '14 tabletop faceless Pinterest pins and 4 short-form hands-only video scripts prepared',
        'Zero external scheduling or posting prior to explicit owner approval',
      ],
      assigned_agents: ['agent-faceless-marketing', 'agent-seo-marketplace'],
      blockers: [],
      business_objective:
        'Generate sustained organic winter-break discovery traffic for phonics printables using faceless tabletop demonstrations.',
      expected_commercial_benefit: 'Projected 1,800–2,500 organic Pinterest outbound clicks over 30 days at $0 ad spend.',
      coordinator: 'agent-chief-of-staff',
      current_stage: 'Awaiting Owner Approval',
      stage_progression: [
        { key: 'preparation', label: 'Campaign Plan & Scripts', status: 'completed' },
        { key: 'review', label: 'CoS Review', status: 'completed' },
        { key: 'approval', label: 'Owner Publish Approval', status: 'current' },
        { key: 'implementation', label: 'Publishing', status: 'upcoming' },
      ],
      next_action: 'Owner decision on APR-000003 before scheduling external Pinterest posts',
      next_decision_required: 'Approve 14-day Pinterest & Reel publishing calendar (APR-000003)',
      expected_completion_date: '2026-12-18',
      drive_file_id: 'drive-init-000003',
      evidence_summaries: [
        {
          id: 'EVD-000018',
          title: 'Winter homeschool search seasonality & click-through benchmarks',
          source: 'Pinterest Trends (US/UK/CA)',
          validation_status: 'provisional',
        },
      ],
    },
    {
      id: 'INIT-000004',
      schema_version: '1.0.0',
      title: 'Answer-Engine Authority Hub: Why Children Stall at Blending',
      status: 'in_progress',
      created_at: '2026-12-06T08:45:00Z',
      updated_at: '2026-12-13T10:20:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['TASK-000007', 'TASK-000008'],
      evidence_refs: ['EVD-000014'],
      record_version: 1,
      authority_tier: 'level_2',
      priority_score: 74,
      acceptance_criteria: [
        'Map top 20 parent & teacher blending questions asked in AI search and Reddit/Quora',
        'Draft structured Science of Reading answer templates ready for CoS & Educational QA review',
      ],
      assigned_agents: ['agent-aeo-brand-authority', 'agent-customer-intelligence'],
      blockers: [],
      business_objective:
        'Position Phonics Planet as an authoritative citation source for parent questions on continuous blending and decodable readers.',
      expected_commercial_benefit: 'Builds compounding organic brand authority and lower-funnel product discovery.',
      coordinator: 'agent-chief-of-staff',
      current_stage: 'CoS Deliverable Review',
      stage_progression: [
        { key: 'research', label: 'Question Mapping', status: 'completed' },
        { key: 'preparation', label: 'Authority Drafts', status: 'current' },
        { key: 'review', label: 'CoS & Educational QA', status: 'upcoming' },
        { key: 'approval', label: 'External Publish Gate', status: 'upcoming' },
      ],
      next_action: 'Chief of Staff review of submitted 20-question AEO FAQ matrix',
      next_decision_required: 'None until community/blog publication stage',
      expected_completion_date: '2026-12-24',
      drive_file_id: 'drive-init-000004',
      evidence_summaries: [
        {
          id: 'EVD-000014',
          title: 'Recurring blending misconceptions in parent forums',
          source: 'Reddit & Quora topic audit',
          validation_status: 'validated',
        },
      ],
    },
    {
      id: 'INIT-000005',
      schema_version: '1.0.0',
      title: 'Q1 Digraph & Blends Expansion Opportunity Sizing',
      status: 'researching',
      created_at: '2026-12-09T11:00:00Z',
      updated_at: '2026-12-13T09:30:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['TASK-000009'],
      evidence_refs: [],
      record_version: 1,
      authority_tier: 'level_2',
      priority_score: 68,
      acceptance_criteria: [
        'Evaluate repeat-buyer willingness to purchase a Stage 2 Digraphs follow-on bundle',
        'Deliver conservative commercial scoring memo with explicit assumptions vs verified evidence',
      ],
      assigned_agents: ['agent-customer-intelligence', 'agent-product-innovation'],
      blockers: [],
      business_objective:
        'Identify the highest-margin follow-on phonics bundle for existing CVC buyers entering Q1.',
      expected_commercial_benefit: 'Increases customer lifetime value via natural Stage 1 → Stage 2 progression.',
      coordinator: 'agent-chief-of-staff',
      current_stage: 'Customer & Market Research',
      stage_progression: [
        { key: 'research', label: 'Demand Research', status: 'current' },
        { key: 'validation', label: 'Commercial Validation', status: 'upcoming' },
        { key: 'approval', label: 'Investment Decision', status: 'upcoming' },
      ],
      next_action: 'Complete competitor gap matrix and repeat-buyer review synthesis',
      next_decision_required: 'Go/no-go scoping review by Chief of Staff',
      expected_completion_date: '2026-12-29',
      drive_file_id: 'drive-init-000005',
      evidence_summaries: [],
    },
  ];

  const qualityReviews: QualityReviewRecord[] = [
    {
      id: 'QA-000001',
      schema_version: '1.0.0',
      title: 'Educational Claims Audit — CVC Word Builders Etsy Listing Copy',
      status: 'completed',
      created_at: '2026-12-11T14:00:00Z',
      updated_at: '2026-12-11T16:30:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'skill-educational-quality-assurance',
      approval_status: 'not_required',
      related_records: ['TASK-000004', 'INIT-000002'],
      evidence_refs: ['KB-000004'],
      record_version: 1,
      review_type: 'educational_qa',
      target_record_id: 'TASK-000004',
      reviewer: 'skill-educational-quality-assurance',
      verdict: 'pass',
      findings: [
        'All Science of Reading claims match orthographically mapped CVC phoneme-grapheme correspondences.',
        'Age and grade-level phrasing accurately specifies Kindergarten / early Grade 1 emerging blenders.',
      ],
      blocking_issues: [],
      drive_file_id: 'drive-qa-000001',
      phonics_scope_checked: 'Short vowels a, e, i, o, u (CVC closed syllables only)',
    },
    {
      id: 'QA-000002',
      schema_version: '1.0.0',
      title: 'Decodability & Sequencing Audit — CVC Mini-Books VA Spec v1',
      status: 'remediation_required',
      created_at: '2026-12-12T15:00:00Z',
      updated_at: '2026-12-13T13:20:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'skill-educational-quality-assurance',
      approval_status: 'not_required',
      related_records: ['TASK-000002', 'INIT-000001'],
      evidence_refs: ['KB-000004'],
      record_version: 1,
      review_type: 'educational_qa',
      target_record_id: 'TASK-000002',
      reviewer: 'skill-educational-quality-assurance',
      verdict: 'fail',
      findings: [
        'Books 1 and 2 achieve 97% decodability within taught short-vowel scope.',
        'Book 3 introduces 4 untaught vowel-team words ("rain", "boat", "seed", "play") prior to Stage 3 instruction.',
        'High-frequency heart words are not marked separately in the teacher guide.',
      ],
      blocking_issues: [
        'Replace all 4 untaught vowel-team words in Book 3 with strict CVC alternatives before SEO or VA production.',
        'Add explicit heart-word callout box for "the" and "to" on inside cover.',
      ],
      drive_file_id: 'drive-qa-000002',
      phonics_scope_checked: 'Stage 1 CVC closed syllables (no vowel teams or r-controlled vowels)',
    },
  ];

  const tasks: TaskRecord[] = [
    {
      id: 'TASK-000001',
      schema_version: '1.0.0',
      title: 'Synthesize K-1 parent blending-stall interviews & review evidence',
      status: 'completed',
      created_at: '2026-12-01T09:30:00Z',
      updated_at: '2026-12-09T15:20:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000001', 'EVD-000014'],
      evidence_refs: ['EVD-000014'],
      record_version: 2,
      initiative_id: 'INIT-000001',
      assigned_to: 'agent-customer-intelligence',
      objective:
        'Verify whether kindergarten parents actively pay for printable decodable mini-books targeting the letter-sound to CVC blending gap.',
      deliverables: ['EVD-000014 Blending Stall Evidence Dossier'],
      acceptance_criteria: [
        'Minimum 15 independent buyer or parent evidence entries with source locators',
        'Separate verified quotes from hypotheses and document sample limitations',
      ],
      dependencies: [],
      display_status: 'Completed',
      review_status: 'cos_accepted',
      review_authority: 'level_2',
      priority: 'high',
      due_date: '2026-12-09',
      next_action: 'Completed — handed off to Product Innovation',
      expected_deliverable: 'Structured evidence dossier (EVD-000014) with persona friction summary',
      applicable_skills: ['memory-retrieval', 'evidence-validation', 'memory-handoff'],
      estimated_effort: '2.5 hrs agent research',
      approval_requirements: 'Level 2 CoS review only',
      operating_boundaries: ['Read-only research only; zero forum posting'],
      assignment_state: 'delegated',
      execution_status: 'Completed & verified in Drive',
      drive_file_id: 'drive-task-000001',
      drive_records: [
        { file_id: 'drive-evd-000014', label: 'EVD-000014 Blending Stall Synthesis.json', layer: '08 - Research and Evidence' },
      ],
      requires_educational_qa: false,
      educational_qa_id: null,
      submitted_deliverables: [
        {
          id: 'DEL-000001',
          title: 'K-1 Blending Stall Buyer Evidence Dossier',
          type: 'report',
          version: 1,
          submitted_by: 'agent-customer-intelligence',
          submitted_at: '2026-12-09T11:40:00Z',
          drive_file_id: 'drive-del-000001',
          drive_layer: '08 - Research and Evidence',
          summary:
            '19 verified buyer reviews and parent community threads confirm strong frustration when children know isolated letter sounds but stall at 3-sound blending. High willingness to pay $12–$16 for print-and-fold decodable sets.',
          supporting_evidence: ['EVD-000014 (19 cited quotes)', 'Etsy competitor review sentiment table'],
          limitations: ['Self-selected online parent communities; exact search volume unverified without paid keyword tool'],
          commercial_implications: 'Supports $14 price point with strong differentiation around strict Science of Reading decodability.',
          risks: ['Free school-provided worksheets act as partial substitute if value proposition is unclear'],
        },
      ],
      review_history: [
        {
          id: 'REV-000001',
          timestamp: '2026-12-09T15:20:00Z',
          reviewer: 'agent-chief-of-staff',
          action: 'accepted',
          deliverable_version: 1,
          comments: 'Evidence clearly separates verified quotes from assumptions. Cleared for Product Innovation specification.',
        },
      ],
      activity_log: [
        {
          id: 'ACT-101',
          timestamp: '2026-12-01T09:30:00Z',
          actor: 'agent-chief-of-staff',
          category: 'assignment',
          summary: 'Delegated TASK-000001 to Customer Intelligence Agent',
          material: true,
        },
        {
          id: 'ACT-102',
          timestamp: '2026-12-09T15:20:00Z',
          actor: 'agent-chief-of-staff',
          category: 'review',
          summary: 'Accepted EVD-000014 and marked TASK-000001 completed',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000002',
      schema_version: '1.0.0',
      title: 'Produce VA-ready CVC Decodable Mini-Books specification (10-book set)',
      status: 'blocked',
      created_at: '2026-12-09T16:00:00Z',
      updated_at: '2026-12-13T15:40:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000001', 'QA-000002'],
      evidence_refs: ['EVD-000014', 'QA-000002', 'KB-000004'],
      record_version: 3,
      initiative_id: 'INIT-000001',
      assigned_to: 'agent-product-innovation',
      objective:
        'Author a print-ready, page-by-page VA specification for 10 CVC decodable mini-books including controlled word lists and teacher guidance.',
      deliverables: ['CVC Mini-Books VA Specification v1'],
      acceptance_criteria: [
        'All 10 mini-books strictly use taught short-vowel CVC graphemes',
        'Must receive Independent Educational QA pass verdict before production handoff',
        'Include unit economics and VA production budget estimate',
      ],
      dependencies: ['TASK-000001'],
      display_status: 'Blocked',
      review_status: 'qa_failed',
      review_authority: 'level_2',
      priority: 'critical',
      due_date: '2026-12-15',
      next_action: 'Remediate 4 non-decodable words in Book 3 & resubmit for QA-000002 re-audit',
      expected_deliverable: 'VA-ready specification document with controlled word-list appendix',
      applicable_skills: ['memory-retrieval', 'decision-proposal', 'memory-handoff'],
      estimated_effort: '4 hrs specification + QA revision',
      approval_requirements: 'Mandatory Independent Educational QA pass; Level 3 approval for VA spend',
      operating_boundaries: ['Do not commission VA spend before QA pass and APR-000002 approval'],
      assignment_state: 'delegated',
      execution_status: 'Revision brief recorded — awaiting manual agent pickup',
      drive_file_id: 'drive-task-000002',
      drive_records: [
        { file_id: 'drive-del-000002', label: 'CVC-Mini-Books-VA-Spec-v1.docx', layer: '09 - Business Deliverables' },
        { file_id: 'drive-qa-000002', label: 'QA-000002-Decodability-Audit.json', layer: '09 - Business Deliverables' },
      ],
      requires_educational_qa: true,
      educational_qa_id: 'QA-000002',
      submitted_deliverables: [
        {
          id: 'DEL-000002',
          title: 'CVC Decodable Mini-Books VA Specification',
          type: 'specification',
          version: 1,
          submitted_by: 'agent-product-innovation',
          submitted_at: '2026-12-12T13:10:00Z',
          drive_file_id: 'drive-del-000002',
          drive_layer: '09 - Business Deliverables',
          summary:
            'Full 10-book print layout spec (8 pages each, monochrome fold-and-staple friendly) with unit margin model ($14 retail, $180 one-time VA layout cost, 14-unit break-even).',
          supporting_evidence: ['EVD-000014', 'KB-000004'],
          limitations: ['Illustration style guide pending final VA sample check'],
          commercial_implications: 'Break-even in ~3 weeks at conservative velocity; strong upsell pair with CVC Word Builders.',
          risks: ['Educational QA failed Book 3 decodability check — cannot proceed until fixed'],
        },
      ],
      review_history: [
        {
          id: 'REV-000002',
          timestamp: '2026-12-13T13:20:00Z',
          reviewer: 'skill-educational-quality-assurance',
          action: 'qa_fail',
          deliverable_version: 1,
          comments: 'Book 3 contains 4 untaught vowel-team words ("rain", "boat", "seed", "play"). Progression blocked until remediated.',
          deficiencies: ['4 untaught vowel-team words in Book 3', 'Missing heart-word callout box'],
          corrective_actions: ['Replace with CVC words ("mud", "log", "bug", "run")', 'Add inside-cover heart-word note'],
        },
      ],
      activity_log: [
        {
          id: 'ACT-201',
          timestamp: '2026-12-12T13:10:00Z',
          actor: 'agent-product-innovation',
          category: 'deliverable',
          summary: 'Submitted CVC Mini-Books VA Specification v1',
          material: true,
        },
        {
          id: 'ACT-202',
          timestamp: '2026-12-13T13:20:00Z',
          actor: 'skill-educational-quality-assurance',
          category: 'blocker',
          summary: 'Issued fail verdict on QA-000002; blocked progression until Book 3 decodability is corrected',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000003',
      schema_version: '1.0.0',
      title: 'Commercial feasibility & pricing tier model for CVC Mini-Books',
      status: 'quality_review',
      created_at: '2026-12-10T10:00:00Z',
      updated_at: '2026-12-13T15:10:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000001'],
      evidence_refs: ['EVD-000014'],
      record_version: 2,
      initiative_id: 'INIT-000001',
      assigned_to: 'agent-product-innovation',
      objective:
        'Model standalone ($14) vs bundle ($22 with CVC Word Builders) unit economics, Etsy/TpT fee impact, and conservative break-even timeline.',
      deliverables: ['CVC Mini-Books Commercial Feasibility Memo v1'],
      acceptance_criteria: [
        'Compare standalone and bundle net margins after Etsy & TpT fees',
        'Include conservative, base, and downside payback scenarios',
      ],
      dependencies: ['TASK-000001'],
      display_status: 'Awaiting CoS review',
      review_status: 'awaiting_cos_review',
      review_authority: 'level_2',
      priority: 'high',
      due_date: '2026-12-14',
      next_action: 'Chief of Staff review of commercial memo before finalizing APR-000002',
      expected_deliverable: 'Commercial feasibility spreadsheet & executive recommendation memo',
      applicable_skills: ['memory-retrieval', 'decision-proposal'],
      estimated_effort: '2 hrs modeling',
      approval_requirements: 'CoS review; pricing & VA spend require Level 3 owner approval',
      operating_boundaries: ['Do not publish pricing changes without Level 3 approval'],
      assignment_state: 'delegated',
      execution_status: 'Submitted for Chief of Staff review',
      drive_file_id: 'drive-task-000003',
      drive_records: [
        { file_id: 'drive-del-000003', label: 'CVC-Mini-Books-Margin-Model-v1.xlsx', layer: '09 - Business Deliverables' },
      ],
      requires_educational_qa: false,
      educational_qa_id: null,
      submitted_deliverables: [
        {
          id: 'DEL-000003',
          title: 'CVC Mini-Books Commercial Feasibility & Pricing Model',
          type: 'spreadsheet',
          version: 1,
          submitted_by: 'agent-product-innovation',
          submitted_at: '2026-12-13T15:10:00Z',
          drive_file_id: 'drive-del-000003',
          drive_layer: '09 - Business Deliverables',
          summary:
            'Recommends $14 standalone launch price (89.4% net margin on Etsy after fees) and $22 bundle with CVC Word Builders. Downside break-even on $180 VA layout cost is 15 units (~5 weeks).',
          supporting_evidence: ['Competitor pricing benchmark across 14 Etsy/TpT decodable bundles', 'EVD-000014'],
          limitations: ['Conversion rate assumes existing shop baseline of 2.6%; does not account for seasonal Q1 spike'],
          commercial_implications: 'Bundle option lifts average order value by +42% with zero incremental fulfillment cost.',
          risks: ['Price sensitivity above $15 for digital-only printables in homeschool segment'],
        },
      ],
      review_history: [],
      activity_log: [
        {
          id: 'ACT-301',
          timestamp: '2026-12-13T15:10:00Z',
          actor: 'agent-product-innovation',
          category: 'deliverable',
          summary: 'Submitted CVC Mini-Books Commercial Feasibility Model v1 for CoS review',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000004',
      schema_version: '1.0.0',
      title: 'Audit flagship Etsy CVC Word Builders listing & draft conversion overhaul',
      status: 'owner_action_required',
      created_at: '2026-12-03T11:00:00Z',
      updated_at: '2026-12-13T17:05:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'pending',
      related_records: ['INIT-000002', 'QA-000001', 'APR-000001'],
      evidence_refs: ['EVD-000018', 'QA-000001'],
      record_version: 3,
      initiative_id: 'INIT-000002',
      assigned_to: 'agent-seo-marketplace',
      objective:
        'Diagnose the 6-week Etsy conversion drop and prepare an optimized title, 13 search tags, description structure, and top-3 gallery slide brief.',
      deliverables: ['Etsy Listing Overhaul Draft v2', 'Thumbnail & Video Slide Brief'],
      acceptance_criteria: [
        'Preserve Science of Reading accuracy (verified via QA-000001)',
        'Draft-only output; zero live Etsy edits prior to owner authorization (APR-000001)',
      ],
      dependencies: [],
      display_status: 'Awaiting owner approval',
      review_status: 'escalated_to_owner',
      review_authority: 'level_3',
      priority: 'critical',
      due_date: '2026-12-15',
      next_action: 'Awaiting owner decision on APR-000001 (Live listing edit)',
      expected_deliverable: 'Optimized Etsy listing copy & 3-slide visual conversion brief',
      applicable_skills: ['memory-retrieval', 'evidence-validation', 'memory-handoff'],
      estimated_effort: '3 hrs audit & draft',
      approval_requirements: 'Level 3 Owner approval required before live Etsy publication',
      operating_boundaries: ['Draft preparation only; live listing edits strictly prohibited without APR-*'],
      assignment_state: 'delegated',
      execution_status: 'CoS accepted & Educational QA passed — awaiting Owner Approval APR-000001',
      drive_file_id: 'drive-task-000004',
      drive_records: [
        { file_id: 'drive-del-000004', label: 'Etsy-CVC-Word-Builders-Overhaul-v2.md', layer: '09 - Business Deliverables' },
        { file_id: 'drive-qa-000001', label: 'QA-000001-Listing-Claims-Pass.json', layer: '09 - Business Deliverables' },
      ],
      requires_educational_qa: true,
      educational_qa_id: 'QA-000001',
      submitted_deliverables: [
        {
          id: 'DEL-000004',
          title: 'Etsy CVC Word Builders Listing Overhaul Draft',
          type: 'listing_draft',
          version: 2,
          submitted_by: 'agent-seo-marketplace',
          submitted_at: '2026-12-12T10:15:00Z',
          drive_file_id: 'drive-del-000004',
          drive_layer: '09 - Business Deliverables',
          summary:
            'Replaces generic lead title with high-intent "Science of Reading CVC Word Builders | Kindergarten Blending Printables". Restructures first 3 gallery images to show exact print-and-use pages and skill scope.',
          supporting_evidence: ['EVD-000018 (90-day Etsy traffic vs conversion split)', 'QA-000001 (Educational QA Pass)'],
          limitations: ['Etsy search rank shift typically takes 7–14 days to stabilize after title updates'],
          commercial_implications: 'Restoring conversion from 2.1% back to 3.2% adds ~$420/month on current impression volume.',
          risks: ['Temporary 3–5 day ranking re-indexing wobble on Etsy search'],
        },
      ],
      review_history: [
        {
          id: 'REV-000003',
          timestamp: '2026-12-11T16:30:00Z',
          reviewer: 'skill-educational-quality-assurance',
          action: 'qa_pass',
          deliverable_version: 2,
          comments: 'Educational claims verified accurate for Kindergarten / early Grade 1 CVC scope.',
        },
        {
          id: 'REV-000004',
          timestamp: '2026-12-13T17:05:00Z',
          reviewer: 'agent-chief-of-staff',
          action: 'escalated_to_owner',
          deliverable_version: 2,
          comments: 'QA passed and evidence validated. Escalated as APR-000001 for explicit Level 3 live-listing approval.',
        },
      ],
      activity_log: [
        {
          id: 'ACT-401',
          timestamp: '2026-12-11T16:30:00Z',
          actor: 'skill-educational-quality-assurance',
          category: 'review',
          summary: 'QA-000001 passed for Etsy listing copy claims',
          material: true,
        },
        {
          id: 'ACT-402',
          timestamp: '2026-12-13T17:05:00Z',
          actor: 'agent-chief-of-staff',
          category: 'approval',
          summary: 'Escalated TASK-000004 to Owner Approval Queue as APR-000001',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000005',
      schema_version: '1.0.0',
      title: 'Benchmark top-12 TpT decodable bundle pricing & preview decks',
      status: 'completed',
      created_at: '2026-12-04T09:00:00Z',
      updated_at: '2026-12-11T11:45:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000002'],
      evidence_refs: ['EVD-000018'],
      record_version: 2,
      initiative_id: 'INIT-000002',
      assigned_to: 'agent-seo-marketplace',
      objective:
        'Catalog how top-performing TpT phonics sellers structure downloadable preview PDFs and bundle pricing anchors.',
      deliverables: ['TpT Competitor Preview & Pricing Benchmark'],
      acceptance_criteria: ['Minimum 12 verified competitor listings audited with conversion cues noted'],
      dependencies: [],
      display_status: 'Completed',
      review_status: 'cos_accepted',
      review_authority: 'level_2',
      priority: 'medium',
      due_date: '2026-12-11',
      next_action: 'Completed — findings incorporated into listing gallery brief',
      expected_deliverable: 'Competitor benchmark table with preview-file recommendations',
      applicable_skills: ['memory-retrieval', 'evidence-validation'],
      estimated_effort: '2 hrs audit',
      approval_requirements: 'Level 2 CoS review',
      operating_boundaries: ['Read-only marketplace research'],
      assignment_state: 'delegated',
      execution_status: 'Completed & verified in Drive',
      drive_file_id: 'drive-task-000005',
      drive_records: [
        { file_id: 'drive-del-000005', label: 'TpT-Competitor-Benchmark-Dec2026.csv', layer: '08 - Research and Evidence' },
      ],
      requires_educational_qa: false,
      educational_qa_id: null,
      submitted_deliverables: [
        {
          id: 'DEL-000005',
          title: 'TpT Top-12 Decodable Preview & Pricing Benchmark',
          type: 'spreadsheet',
          version: 1,
          submitted_by: 'agent-seo-marketplace',
          submitted_at: '2026-12-11T09:30:00Z',
          drive_file_id: 'drive-del-000005',
          drive_layer: '08 - Research and Evidence',
          summary:
            '10 of 12 top-selling TpT phonics packs include a watermarked 4-page full sample preview PDF showing exact font clarity and scope table.',
          supporting_evidence: ['12 documented TpT listing URLs and preview page counts'],
          limitations: ['TpT unit sales are estimated from review counts (historical 3–5% review ratio assumption)'],
        },
      ],
      review_history: [
        {
          id: 'REV-000005',
          timestamp: '2026-12-11T11:45:00Z',
          reviewer: 'agent-chief-of-staff',
          action: 'accepted',
          deliverable_version: 1,
          comments: 'Clear, actionable finding on sample preview PDFs. Accepted.',
        },
      ],
      activity_log: [
        {
          id: 'ACT-501',
          timestamp: '2026-12-11T11:45:00Z',
          actor: 'agent-chief-of-staff',
          category: 'review',
          summary: 'Accepted TpT Competitor Benchmark and completed TASK-000005',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000006',
      schema_version: '1.0.0',
      title: 'Prepare 14-day Pinterest pin batch & faceless tabletop video scripts',
      status: 'owner_action_required',
      created_at: '2026-12-06T13:00:00Z',
      updated_at: '2026-12-13T12:15:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'pending',
      related_records: ['INIT-000003', 'APR-000003'],
      evidence_refs: ['EVD-000018'],
      record_version: 2,
      initiative_id: 'INIT-000003',
      assigned_to: 'agent-faceless-marketing',
      objective:
        'Create a two-week faceless organic Pinterest content calendar (14 pins + 4 hands-only tabletop blending reel scripts) driving traffic to flagship CVC pack.',
      deliverables: ['14-Day Pinterest Calendar & Faceless Script Pack v1'],
      acceptance_criteria: [
        '100% faceless format (hands-on tabletop printables & text overlays only)',
        'Zero external posting until owner approves APR-000003',
      ],
      dependencies: ['TASK-000004'],
      display_status: 'Awaiting owner approval',
      review_status: 'escalated_to_owner',
      review_authority: 'level_3',
      priority: 'high',
      due_date: '2026-12-17',
      next_action: 'Awaiting owner decision on APR-000003 (External marketing publication)',
      expected_deliverable: 'Content calendar spreadsheet and 4 tabletop video scripts',
      applicable_skills: ['memory-retrieval', 'memory-handoff'],
      estimated_effort: '3 hrs content preparation',
      approval_requirements: 'Level 3 Owner approval required before external Pinterest/social publishing',
      operating_boundaries: ['Faceless brand policy; no paid boosts; no unapproved publishing'],
      assignment_state: 'delegated',
      execution_status: 'CoS reviewed — awaiting Owner Approval APR-000003',
      drive_file_id: 'drive-task-000006',
      drive_records: [
        { file_id: 'drive-del-000006', label: 'Pinterest-14Day-Faceless-Calendar-v1.md', layer: '09 - Business Deliverables' },
      ],
      requires_educational_qa: false,
      educational_qa_id: null,
      submitted_deliverables: [
        {
          id: 'DEL-000006',
          title: '14-Day Organic Pinterest & Faceless Video Campaign Pack',
          type: 'campaign_brief',
          version: 1,
          submitted_by: 'agent-faceless-marketing',
          submitted_at: '2026-12-13T11:30:00Z',
          drive_file_id: 'drive-del-000006',
          drive_layer: '09 - Business Deliverables',
          summary:
            '14 keyword-aligned Pinterest pins (vertical 2:3) and 4 25-second overhead tabletop scripts demonstrating continuous blending strips with clear print-at-home hooks.',
          supporting_evidence: ['Pinterest Trends winter homeschool search curve', 'Top-performing pin hook structure'],
          limitations: ['Requires 20 minutes of owner or VA overhead phone filming for the 4 video clips'],
          commercial_implications: 'Zero media cost; builds evergreen search pins ahead of January homeschool reset.',
          risks: ['Delayed publishing past Dec 20 misses peak late-December planning window'],
        },
      ],
      review_history: [
        {
          id: 'REV-000006',
          timestamp: '2026-12-13T12:15:00Z',
          reviewer: 'agent-chief-of-staff',
          action: 'escalated_to_owner',
          deliverable_version: 1,
          comments: 'All scripts follow faceless tabletop guidelines. Escalated to Owner Approval Queue as APR-000003.',
        },
      ],
      activity_log: [
        {
          id: 'ACT-601',
          timestamp: '2026-12-13T11:30:00Z',
          actor: 'agent-faceless-marketing',
          category: 'deliverable',
          summary: 'Submitted 14-day Pinterest & faceless video campaign pack',
          material: true,
        },
        {
          id: 'ACT-602',
          timestamp: '2026-12-13T12:15:00Z',
          actor: 'agent-chief-of-staff',
          category: 'approval',
          summary: 'Escalated marketing publication calendar as APR-000003',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000007',
      schema_version: '1.0.0',
      title: 'Map top-20 parent blending questions for Answer Engine Optimization',
      status: 'quality_review',
      created_at: '2026-12-07T09:00:00Z',
      updated_at: '2026-12-12T19:15:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000004'],
      evidence_refs: ['EVD-000014'],
      record_version: 2,
      initiative_id: 'INIT-000004',
      assigned_to: 'agent-aeo-brand-authority',
      objective:
        'Compile the 20 highest-intent parent and teacher questions on CVC blending stalls and draft concise Science of Reading answer structures.',
      deliverables: ['AEO Blending Question & Answer Matrix v1'],
      acceptance_criteria: [
        'Every question traced to observed parent queries or community threads',
        'Zero promotional spam; educational authority framing only',
      ],
      dependencies: [],
      display_status: 'Awaiting CoS review',
      review_status: 'awaiting_cos_review',
      review_authority: 'level_2',
      priority: 'medium',
      due_date: '2026-12-14',
      next_action: 'Chief of Staff review & decision on commissioning Educational QA',
      expected_deliverable: 'Structured 20-question AEO FAQ matrix with citation guidance',
      applicable_skills: ['memory-retrieval', 'evidence-validation', 'memory-handoff'],
      estimated_effort: '2.5 hrs drafting',
      approval_requirements: 'CoS review; external Reddit/Quora posts require Level 3 owner approval',
      operating_boundaries: ['No external posting; draft recommendations only'],
      assignment_state: 'delegated',
      execution_status: 'Submitted for Chief of Staff review',
      drive_file_id: 'drive-task-000007',
      drive_records: [
        { file_id: 'drive-del-000007', label: 'AEO-Blending-FAQ-Matrix-v1.md', layer: '09 - Business Deliverables' },
      ],
      requires_educational_qa: true,
      educational_qa_id: null,
      submitted_deliverables: [
        {
          id: 'DEL-000007',
          title: '20-Question Science of Reading AEO Blending Matrix',
          type: 'recommendation',
          version: 1,
          submitted_by: 'agent-aeo-brand-authority',
          submitted_at: '2026-12-12T19:15:00Z',
          drive_file_id: 'drive-del-000007',
          drive_layer: '09 - Business Deliverables',
          summary:
            'Structured 20 parent/teacher queries (e.g., "Why can my 5-year-old say letter sounds but not blend CVC words?") with 60-word direct-answer blocks optimized for AI answer engines and community helpfulness.',
          supporting_evidence: ['EVD-000014', 'Observed recurring threads across r/homeschool, r/Teachers, and Quora'],
          limitations: ['Requires Independent Educational QA verification before any external publishing'],
          commercial_implications: 'Establishes non-promotional brand trust that funnels organically to printable guides.',
          risks: ['Must undergo Educational QA before publishing to protect Science of Reading credibility'],
        },
      ],
      review_history: [],
      activity_log: [
        {
          id: 'ACT-701',
          timestamp: '2026-12-12T19:15:00Z',
          actor: 'agent-aeo-brand-authority',
          category: 'deliverable',
          summary: 'Submitted 20-Question AEO Blending Matrix v1 for Chief of Staff review',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000008',
      schema_version: '1.0.0',
      title: 'Draft 5 non-promotional Reddit & Quora educational response templates',
      status: 'pending',
      created_at: '2026-12-10T14:00:00Z',
      updated_at: '2026-12-10T14:00:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000004', 'TASK-000007'],
      evidence_refs: [],
      record_version: 1,
      initiative_id: 'INIT-000004',
      assigned_to: 'agent-aeo-brand-authority',
      objective:
        'Convert the highest-priority approved AEO questions into 5 community-rule-compliant educational response drafts for owner review.',
      deliverables: ['5 Community Educational Response Drafts'],
      acceptance_criteria: [
        'Strictly comply with subreddit anti-self-promotion rules',
        'Wait for TASK-000007 approval before drafting',
      ],
      dependencies: ['TASK-000007'],
      display_status: 'Assigned',
      review_status: 'not_submitted',
      review_authority: 'level_3',
      priority: 'low',
      due_date: '2026-12-20',
      next_action: 'Waiting on TASK-000007 CoS & Educational QA sign-off',
      expected_deliverable: '5 draft community responses with subreddit rule checks',
      applicable_skills: ['memory-retrieval', 'memory-handoff'],
      estimated_effort: '1.5 hrs drafting',
      approval_requirements: 'External posting requires Level 3 owner approval',
      operating_boundaries: ['Draft only; zero external posting'],
      assignment_state: 'delegated',
      execution_status: 'Assignment prepared — agent execution integration not connected',
      drive_file_id: 'drive-task-000008',
      drive_records: [],
      requires_educational_qa: true,
      educational_qa_id: null,
      submitted_deliverables: [],
      review_history: [],
      activity_log: [
        {
          id: 'ACT-801',
          timestamp: '2026-12-10T14:00:00Z',
          actor: 'agent-chief-of-staff',
          category: 'assignment',
          summary: 'Prepared TASK-000008 dependent on TASK-000007',
          material: false,
        },
      ],
    },
    {
      id: 'TASK-000009',
      schema_version: '1.0.0',
      title: 'Analyze Stage 2 Digraphs & Blends repeat-buyer demand signals',
      status: 'in_progress',
      created_at: '2026-12-09T11:30:00Z',
      updated_at: '2026-12-13T09:30:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000005'],
      evidence_refs: [],
      record_version: 1,
      initiative_id: 'INIT-000005',
      assigned_to: 'agent-customer-intelligence',
      objective:
        'Gather buyer review evidence and teacher curriculum pain points around the CVC-to-Digraphs transition (sh, ch, th, wh, ck).',
      deliverables: ['Stage 2 Digraph Demand Signal Brief'],
      acceptance_criteria: [
        'Document at least 12 independent parent/teacher evidence records',
        'Identify common instructional pitfalls in existing competitor bundles',
      ],
      dependencies: [],
      display_status: 'In progress',
      review_status: 'not_submitted',
      review_authority: 'level_2',
      priority: 'medium',
      due_date: '2026-12-19',
      next_action: 'Finish compiling competitor review gap table',
      expected_deliverable: 'Evidence-backed demand signal brief',
      applicable_skills: ['memory-retrieval', 'evidence-validation'],
      estimated_effort: '2.5 hrs research',
      approval_requirements: 'Level 2 CoS review',
      operating_boundaries: ['Read-only research; separate assumptions from evidence'],
      assignment_state: 'delegated',
      execution_status: 'In progress (manual coordination active)',
      drive_file_id: 'drive-task-000009',
      drive_records: [],
      requires_educational_qa: false,
      educational_qa_id: null,
      submitted_deliverables: [],
      review_history: [],
      activity_log: [
        {
          id: 'ACT-901',
          timestamp: '2026-12-09T11:30:00Z',
          actor: 'agent-chief-of-staff',
          category: 'assignment',
          summary: 'Delegated TASK-000009 to Customer Intelligence Agent',
          material: true,
        },
      ],
    },
    {
      id: 'TASK-000010',
      schema_version: '1.0.0',
      title: 'Audit Etsy shop announcement & cross-sell bundle links for holiday week',
      status: 'pending',
      created_at: '2026-12-12T08:00:00Z',
      updated_at: '2026-12-12T08:00:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'agent-chief-of-staff',
      approval_status: 'not_required',
      related_records: ['INIT-000002'],
      evidence_refs: [],
      record_version: 1,
      initiative_id: 'INIT-000002',
      assigned_to: 'agent-seo-marketplace',
      objective:
        'Prepare recommended cross-sell bundle copy linking CVC Word Builders to upcoming decodable mini-books.',
      deliverables: ['Shop Cross-Sell Copy Recommendations'],
      acceptance_criteria: ['Clear bundle navigation suggestions without altering live shop settings'],
      dependencies: ['TASK-000004'],
      display_status: 'Backlog',
      review_status: 'not_submitted',
      review_authority: 'level_2',
      priority: 'low',
      due_date: '2026-12-21',
      next_action: 'Queued behind TASK-000004 live listing decision',
      expected_deliverable: 'Short cross-sell recommendation sheet',
      applicable_skills: ['memory-retrieval'],
      estimated_effort: '1 hr',
      approval_requirements: 'Live shop updates require Level 3 owner approval',
      operating_boundaries: ['Draft recommendations only'],
      assignment_state: 'prepared_draft',
      execution_status: 'Assignment prepared — agent execution integration not connected',
      drive_file_id: 'drive-task-000010',
      drive_records: [],
      requires_educational_qa: false,
      educational_qa_id: null,
      submitted_deliverables: [],
      review_history: [],
      activity_log: [
        {
          id: 'ACT-1001',
          timestamp: '2026-12-12T08:00:00Z',
          actor: 'agent-chief-of-staff',
          category: 'assignment',
          summary: 'Prepared TASK-000010 in backlog',
          material: false,
        },
      ],
    },
  ];

  const approvals: ApprovalRecord[] = [
    {
      id: 'APR-000001',
      schema_version: '1.0.0',
      title: 'Authorize Live Etsy Update — CVC Word Builders Listing',
      status: 'pending',
      created_at: '2026-12-13T17:05:00Z',
      updated_at: '2026-12-13T17:05:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'owner',
      approval_status: 'pending',
      related_records: ['INIT-000002', 'TASK-000004', 'QA-000001'],
      evidence_refs: ['EVD-000018', 'QA-000001'],
      record_version: 1,
      scope: 'live_listing_publish',
      authority_tier: 'level_3',
      target_record_id: 'TASK-000004',
      target_record_version: 3,
      approved_by: 'owner',
      expires_at: '2026-12-20T23:59:59Z',
      conditions: [],
      decision_required: 'Approve live publication of updated title, 13 search tags, and top-3 gallery slides on Etsy CVC Word Builders listing.',
      why_it_matters:
        'Flagship Etsy conversion fell from 3.4% to 2.1% over 6 weeks while impressions stayed flat; recovering conversion directly restores core shop revenue before January homeschool demand.',
      responsible_agent: 'agent-seo-marketplace',
      cos_recommendation: 'Approve — Educational QA (QA-000001) passed and copy directly addresses observed gallery drop-off.',
      supporting_evidence: [
        'EVD-000018: 90-day Etsy shop funnel shows stable impressions but 38% drop in listing-to-cart rate.',
        'QA-000001: Independent Educational QA verified all Science of Reading & Kindergarten scope claims.',
        'DEL-000005: 10 of 12 top competitors lead with full-page sample thumbnails in slots 1–3.',
      ],
      available_alternatives: [
        'Approve full title, tag, and gallery update now (Recommended).',
        'Update gallery thumbnails only and hold title/tag changes to avoid 3–5 day re-indexing.',
        'Defer until January and monitor organic conversion without edits.',
      ],
      expected_commercial_benefit: 'Projected +$350 to +$480/month incremental sales at $0 paid ad spend.',
      estimated_cost: '$0 direct spend',
      estimated_owner_effort: '10 minutes to review & paste approved copy into Etsy Seller Dashboard',
      risks_and_delay_consequences:
        'Short 3–5 day Etsy search re-indexing wobble is typical. Delaying past Dec 18 misses late-December winter-break lesson-planning buyers.',
      priority: 'critical',
      time_sensitivity: 'Within 48 hours',
      deliverable_links: [
        {
          title: 'Etsy CVC Word Builders Overhaul Draft v2',
          drive_file_id: 'drive-del-000004',
          layer: '09 - Business Deliverables',
          version: 2,
        },
        {
          title: 'QA-000001 Independent Educational QA Pass Report',
          drive_file_id: 'drive-qa-000001',
          layer: '09 - Business Deliverables',
          version: 1,
        },
      ],
      owner_decision_state: 'pending',
      drive_file_id: 'drive-apr-000001',
    },
    {
      id: 'APR-000002',
      schema_version: '1.0.0',
      title: 'Conditional VA Production Budget — CVC Decodable Mini-Books ($180)',
      status: 'pending',
      created_at: '2026-12-13T15:30:00Z',
      updated_at: '2026-12-13T15:30:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'owner',
      approval_status: 'pending',
      related_records: ['INIT-000001', 'TASK-000002', 'TASK-000003', 'QA-000002'],
      evidence_refs: ['EVD-000014', 'QA-000002'],
      record_version: 1,
      scope: 'product_investment',
      authority_tier: 'level_3',
      target_record_id: 'INIT-000001',
      target_record_version: 3,
      approved_by: 'owner',
      expires_at: '2026-12-23T23:59:59Z',
      conditions: ['Release of $180 VA payment strictly contingent on Independent Educational QA pass on Spec v2'],
      decision_required: 'Approve $180 VA layout & illustration budget for the 10-book CVC Decodable Mini-Books pack (conditional on QA-000002 remediation pass).',
      why_it_matters:
        'Positions Phonics Planet to launch a high-margin ($14 standalone / $22 bundle) follow-on product addressing our #1 verified parent pain point.',
      responsible_agent: 'agent-product-innovation',
      cos_recommendation:
        'Approve with strict QA condition (or Defer 48h until Spec v2 passes QA-000002) — commercial case is strong (15-unit break-even), but zero spend will be triggered until Book 3 decodability passes.',
      supporting_evidence: [
        'EVD-000014: 19 independent parent/review signals citing CVC blending stall frustration.',
        'DEL-000003: Unit margin model shows 89.4% net margin and 15-unit break-even.',
        'QA-000002: Currently FAILED on 4 words in Book 3 — remediation in progress.',
      ],
      available_alternatives: [
        'Approve $180 cap conditioned on mandatory Educational QA pass on Spec v2.',
        'Defer approval until Spec v2 formally passes Independent Educational QA.',
        'Reject VA spend and test a text-only blackline prototype first ($0 spend).',
      ],
      expected_commercial_benefit: 'Projected $1,100–$1,650 incremental quarterly revenue plus +42% bundle AOV lift.',
      estimated_cost: '$180 one-time VA layout & spot illustration fee',
      estimated_owner_effort: '5 minutes decision + 10 minutes final PDF spot check before release',
      risks_and_delay_consequences:
        'Spending before QA pass would cause rework (prevented by hard QA gate). Deferring beyond Dec 22 pushes launch past early-January curriculum reset.',
      priority: 'high',
      time_sensitivity: 'This week (gated on QA pass)',
      deliverable_links: [
        {
          title: 'CVC Mini-Books Commercial Feasibility Model v1',
          drive_file_id: 'drive-del-000003',
          layer: '09 - Business Deliverables',
          version: 1,
        },
        {
          title: 'QA-000002 Decodability Audit (Remediation Required)',
          drive_file_id: 'drive-qa-000002',
          layer: '09 - Business Deliverables',
          version: 1,
        },
      ],
      owner_decision_state: 'pending',
      drive_file_id: 'drive-apr-000002',
    },
    {
      id: 'APR-000003',
      schema_version: '1.0.0',
      title: 'Approve 14-Day Organic Pinterest & Faceless Video Publishing Schedule',
      status: 'pending',
      created_at: '2026-12-13T12:15:00Z',
      updated_at: '2026-12-13T12:15:00Z',
      created_by: 'agent-chief-of-staff',
      owner: 'owner',
      approval_status: 'pending',
      related_records: ['INIT-000003', 'TASK-000006'],
      evidence_refs: ['EVD-000018'],
      record_version: 1,
      scope: 'external_communication',
      authority_tier: 'level_3',
      target_record_id: 'TASK-000006',
      target_record_version: 2,
      approved_by: 'owner',
      expires_at: '2026-12-19T23:59:59Z',
      conditions: [],
      decision_required: 'Approve external publication of 14 Pinterest pins and 4 faceless tabletop demonstration video scripts.',
      why_it_matters:
        'Captures seasonal December–January homeschool and teacher lesson-planning searches with zero paid advertising cost.',
      responsible_agent: 'agent-faceless-marketing',
      cos_recommendation: 'Approve — aligns with faceless brand identity and routes traffic to the newly optimized Etsy listing.',
      supporting_evidence: [
        'DEL-000006: Complete 14-day content calendar with keyword-aligned pin copy and 4 overhead tabletop scripts.',
        'Pinterest Trends indicates peak phonics printable saves from Dec 26 to Jan 18.',
      ],
      available_alternatives: [
        'Approve all 14 pins + 4 tabletop video scripts (Recommended).',
        'Approve static pins only (0 filming effort) and defer the 4 short video clips.',
        'Request revisions to align hooks with upcoming Mini-Books launch.',
      ],
      expected_commercial_benefit: 'Estimated 1,800–2,500 organic outbound clicks over 30 days at $0 media spend.',
      estimated_cost: '$0 media spend',
      estimated_owner_effort: '20 minutes to record 4 tabletop hands-only clips (or 5 min if static pins only)',
      risks_and_delay_consequences:
        'Missing the Dec 20 publish window reduces peak holiday-break pin indexing momentum.',
      priority: 'high',
      time_sensitivity: 'By Dec 18',
      deliverable_links: [
        {
          title: '14-Day Organic Pinterest & Faceless Video Pack v1',
          drive_file_id: 'drive-del-000006',
          layer: '09 - Business Deliverables',
          version: 1,
        },
      ],
      owner_decision_state: 'pending',
      drive_file_id: 'drive-apr-000003',
    },
  ];

  const recentDevelopments: ActivityEntry[] = [
    {
      id: 'DEV-001',
      timestamp: '2026-12-13T17:05:00Z',
      actor: 'agent-chief-of-staff',
      category: 'approval',
      summary: 'Escalated Etsy CVC Word Builders listing overhaul (TASK-000004) to Owner Approval Queue as APR-000001 after QA-000001 passed.',
      material: true,
      related_id: 'APR-000001',
    },
    {
      id: 'DEV-002',
      timestamp: '2026-12-13T15:10:00Z',
      actor: 'agent-product-innovation',
      category: 'deliverable',
      summary: 'Submitted CVC Mini-Books Commercial Feasibility Model v1 ($14 standalone / $22 bundle, 15-unit break-even) for Chief of Staff review.',
      material: true,
      related_id: 'TASK-000003',
    },
    {
      id: 'DEV-003',
      timestamp: '2026-12-13T13:20:00Z',
      actor: 'skill-educational-quality-assurance',
      category: 'blocker',
      summary: 'Independent Educational QA failed QA-000002 on CVC Mini-Books Book 3 (4 untaught vowel-team words); production blocked until remediated.',
      material: true,
      related_id: 'TASK-000002',
    },
    {
      id: 'DEV-004',
      timestamp: '2026-12-13T12:15:00Z',
      actor: 'agent-chief-of-staff',
      category: 'approval',
      summary: 'Reviewed and escalated 14-day faceless Pinterest & video campaign calendar (TASK-000006) as APR-000003.',
      material: true,
      related_id: 'APR-000003',
    },
    {
      id: 'DEV-005',
      timestamp: '2026-12-12T19:15:00Z',
      actor: 'agent-aeo-brand-authority',
      category: 'deliverable',
      summary: 'Completed 20-question Science of Reading AEO Blending Matrix (TASK-000007); awaiting Chief of Staff review.',
      material: true,
      related_id: 'TASK-000007',
    },
    {
      id: 'DEV-006',
      timestamp: '2026-12-11T16:30:00Z',
      actor: 'skill-educational-quality-assurance',
      category: 'review',
      summary: 'Issued pass verdict on QA-000001 verifying Science of Reading claims for the Etsy CVC Word Builders listing draft.',
      material: true,
      related_id: 'TASK-000004',
    },
    {
      id: 'DEV-007',
      timestamp: '2026-12-11T11:45:00Z',
      actor: 'agent-seo-marketplace',
      category: 'finding',
      summary: 'TpT benchmark (TASK-000005) found 10 of 12 top-selling phonics bundles include a 4-page downloadable sample preview PDF.',
      material: true,
      related_id: 'TASK-000005',
    },
  ];

  const weeklyBriefing: WeeklyBriefing = {
    id: 'BRIEF-2026-W50',
    week_label: 'Week of Dec 7 – Dec 13, 2026',
    prepared_by: 'agent-chief-of-staff',
    prepared_at: '2026-12-13T17:15:00Z',
    drive_file_id: 'drive-brief-2026-w50',
    executive_summary:
      'Two revenue-impacting initiatives are ready for your decision this week (Etsy flagship listing conversion overhaul and 14-day organic Pinterest sprint), requiring ~30 minutes of total owner review. Meanwhile, Independent Educational QA caught 4 untaught vowel-team words in Book 3 of our upcoming CVC Decodable Mini-Books pack—protecting instructional integrity before any VA layout spend is committed.',
    business_achievements: [
      'Diagnosed the 6-week Etsy conversion drop on CVC Word Builders (3.4% → 2.1%) and completed QA-verified listing & gallery overhaul draft.',
      'Validated kindergarten CVC blending-stall buyer demand across 19 independent parent/review evidence records (EVD-000014).',
      'Completed commercial margin modeling for CVC Decodable Mini-Books showing 89.4% Etsy net margin and 15-unit break-even.',
      'Prepared a zero-ad-spend 14-day faceless Pinterest & tabletop video campaign ahead of the peak late-December homeschool planning window.',
    ],
    research_findings: [
      {
        title: 'Sample Preview PDFs Drive Marketplace Trust',
        finding: '10 of 12 top-selling TpT phonics packs provide a 4-page watermarked preview PDF showing exact font clarity and phonics scope.',
        evidence_ref: 'EVD-000018',
      },
      {
        title: 'Parent Blending-Stall Willingness to Pay',
        finding: 'Homeschool parents consistently report children mastering isolated letter sounds yet stalling at 3-sound blending, showing strong demand for $12–$16 strictly decodable mini-books.',
        evidence_ref: 'EVD-000014',
      },
    ],
    commercial_opportunities: [
      {
        title: 'CVC Word Builders + Mini-Books $22 Bundle',
        impact: 'Projected +42% average order value lift with zero incremental fulfillment cost.',
        stage: 'Pending QA-000002 remediation & APR-000002',
      },
      {
        title: 'Etsy Gallery & Title Conversion Recovery',
        impact: 'Restoring conversion from 2.1% to 3.2% yields ~$350–$480/month at existing traffic volume.',
        stage: 'Ready for Level 3 approval (APR-000001)',
      },
      {
        title: 'Stage 2 Digraphs & Blends Follow-On Pack',
        impact: 'Captures repeat-buyer lifetime value from existing CVC customers in Q1.',
        stage: 'In demand research (INIT-000005)',
      },
    ],
    tasks_completed: [
      {
        task_id: 'TASK-000001',
        title: 'Synthesize K-1 parent blending-stall interviews & review evidence',
        agent: 'agent-customer-intelligence',
        outcome: 'Delivered validated evidence dossier EVD-000014 supporting $14 Mini-Books launch.',
      },
      {
        task_id: 'TASK-000005',
        title: 'Benchmark top-12 TpT decodable bundle pricing & preview decks',
        agent: 'agent-seo-marketplace',
        outcome: 'Identified 4-page preview PDF standard now incorporated into gallery briefs.',
      },
    ],
    initiatives_progressing: [
      {
        initiative_id: 'INIT-000002',
        title: 'Etsy Core CVC Word Builders Listing Conversion Overhaul',
        stage: 'Awaiting Owner Approval',
        progress: '2/3 tasks complete; QA passed',
      },
      {
        initiative_id: 'INIT-000003',
        title: 'Two-Week Organic Pinterest & Faceless Video Sprint',
        stage: 'Awaiting Owner Approval',
        progress: '1/1 prep task complete; ready for publish decision',
      },
      {
        initiative_id: 'INIT-000004',
        title: 'Answer-Engine Authority Hub: Why Children Stall at Blending',
        stage: 'CoS Deliverable Review',
        progress: '20-question matrix submitted; community drafts queued',
      },
      {
        initiative_id: 'INIT-000005',
        title: 'Q1 Digraph & Blends Expansion Opportunity Sizing',
        stage: 'Customer & Market Research',
        progress: 'Demand signal research underway',
      },
    ],
    outstanding_blockers: [
      {
        record_id: 'TASK-000002',
        summary: 'Independent Educational QA (QA-000002) failed Book 3 of CVC Mini-Books due to 4 untaught vowel-team words. Product Innovation is revising Spec v2.',
        owner_needed: false,
      },
      {
        record_id: 'APR-000001',
        summary: 'Live Etsy listing update cannot proceed until explicit Level 3 Owner authorization is recorded.',
        owner_needed: true,
      },
    ],
    owner_decisions_required: [
      {
        approval_id: 'APR-000001',
        decision: 'Authorize live Etsy update for CVC Word Builders listing',
        time_sensitivity: 'Within 48 hours',
        effort: '10 min',
      },
      {
        approval_id: 'APR-000003',
        decision: 'Approve 14-day organic Pinterest & faceless video publishing schedule',
        time_sensitivity: 'By Dec 18',
        effort: '5–20 min',
      },
      {
        approval_id: 'APR-000002',
        decision: 'Approve conditional $180 VA layout budget for CVC Mini-Books (gated on QA pass)',
        time_sensitivity: 'This week',
        effort: '5 min',
      },
    ],
    next_week_priorities: [
      'Execute approved Etsy CVC Word Builders listing update and monitor 14-day conversion trajectory.',
      'Complete Book 3 decodability remediation on CVC Mini-Books and pass Independent Educational QA re-audit.',
      'Commission Independent Educational QA on the 20-question AEO Blending Matrix before drafting community responses.',
      'Complete Stage 2 Digraphs demand research to determine Q1 product roadmap slot.',
    ],
    lessons_learned: [
      'Enforcing Independent Educational QA prior to VA commissioning prevented $180 in avoidable layout rework on Book 3.',
      'Requiring explicit separation of draft preparation from live publishing keeps SEO and marketing velocity high without creating brand risk.',
    ],
  };

  return {
    master_index: {
      schema_version: '1.0.0',
      project: 'Phonics Planet OS (Synthetic Demonstration Mirror)',
      drive_file_id: 'drive-master-index-demo-000',
      updated_at: '2026-12-13T17:15:00Z',
    },
    initiatives,
    tasks,
    approvals,
    quality_reviews: qualityReviews,
    weekly_briefing: weeklyBriefing,
    recent_developments: recentDevelopments,
    checkpoints: {},
  };
}

/**
 * Modular Google Drive persistence adapter.
 * Strictly separates Synthetic Demonstration Mode from Connected Production Mode,
 * enforces JSON Schema Draft 2020-12 validation, optimistic concurrency, checkpoints, and write verification.
 */
export class GoogleDriveAdapter {
  private mode: CommandMode;
  private syncStatus: DriveSyncStatus = 'Synced';
  private simulatedFailure: 'none' | 'read_only' | 'unavailable' | 'conflict' = 'none';
  private snapshot: DriveSnapshot;
  private lastVerifiedAt: string;

  constructor() {
    const envMode = process.env.PP_ENV === 'production' ? 'production' : 'demonstration';
    this.mode = envMode;
    this.snapshot = createSyntheticDemoSnapshot();
    this.lastVerifiedAt = new Date().toISOString();
    this.validateInitialSnapshot();
  }

  private validateInitialSnapshot(): void {
    for (const init of this.snapshot.initiatives) {
      schemaValidator.validateRecord('initiative', init);
    }
    for (const task of this.snapshot.tasks) {
      schemaValidator.validateRecord('task', task);
    }
    for (const apr of this.snapshot.approvals) {
      schemaValidator.validateRecord('approval', apr);
    }
    for (const qa of this.snapshot.quality_reviews) {
      schemaValidator.validateRecord('quality-review', qa);
    }
  }

  public getMode(): CommandMode {
    return this.mode;
  }

  public isProductionDriveConfigured(): boolean {
    return Boolean(process.env.PP_DRIVE_ROOT_FOLDER_ID && process.env.PP_DRIVE_MASTER_INDEX_FILE_ID);
  }

  public getSyncStatus(): {
    mode: CommandMode;
    sync_status: DriveSyncStatus;
    connected: boolean;
    message: string;
    last_verified_at: string;
  } {
    if (this.mode === 'production') {
      if (!this.isProductionDriveConfigured()) {
        return {
          mode: 'production',
          sync_status: 'Read-only',
          connected: false,
          message:
            'Production Google Drive credentials and folder IDs (PP_DRIVE_ROOT_FOLDER_ID) are not configured. Writes are blocked.',
          last_verified_at: this.lastVerifiedAt,
        };
      }
      return {
        mode: 'production',
        sync_status: 'Failed',
        connected: false,
        message: 'Google Drive OAuth transport is not yet connected in this environment. Writes are blocked.',
        last_verified_at: this.lastVerifiedAt,
      };
    }

    if (this.simulatedFailure === 'unavailable') {
      return {
        mode: 'demonstration',
        sync_status: 'Failed',
        connected: false,
        message: 'Simulated Google Drive outage active — authoritative writes cannot be verified.',
        last_verified_at: this.lastVerifiedAt,
      };
    }
    if (this.simulatedFailure === 'read_only') {
      return {
        mode: 'demonstration',
        sync_status: 'Read-only',
        connected: true,
        message: 'Google Drive adapter is in Read-only safeguard mode. Only draft viewing is permitted.',
        last_verified_at: this.lastVerifiedAt,
      };
    }
    if (this.simulatedFailure === 'conflict') {
      return {
        mode: 'demonstration',
        sync_status: 'Conflict detected',
        connected: true,
        message: 'Simulated version conflict active — reload authoritative record before retrying writes.',
        last_verified_at: this.lastVerifiedAt,
      };
    }

    return {
      mode: 'demonstration',
      sync_status: this.syncStatus,
      connected: true,
      message: 'Synthetic Demonstration Mode — validated in-memory Google Drive mirror (no live business data modified).',
      last_verified_at: this.lastVerifiedAt,
    };
  }

  public setMode(mode: CommandMode): void {
    this.mode = mode;
    if (mode === 'production') {
      this.syncStatus = 'Read-only';
    } else {
      this.syncStatus = this.simulatedFailure === 'none' ? 'Synced' : this.syncStatus;
    }
  }

  public setSimulatedDriveState(state: 'none' | 'read_only' | 'unavailable' | 'conflict'): void {
    this.simulatedFailure = state;
    if (state === 'none') this.syncStatus = 'Synced';
    if (state === 'read_only') this.syncStatus = 'Read-only';
    if (state === 'unavailable') this.syncStatus = 'Failed';
    if (state === 'conflict') this.syncStatus = 'Conflict detected';
  }

  public resetDemoData(): void {
    this.simulatedFailure = 'none';
    this.mode = 'demonstration';
    this.syncStatus = 'Synced';
    this.snapshot = createSyntheticDemoSnapshot();
    this.lastVerifiedAt = new Date().toISOString();
  }

  public getSnapshot(): DriveSnapshot {
    if (this.mode === 'demonstration' && this.simulatedFailure === 'unavailable') {
      throw new DrivePersistenceError(
        'Google Drive is currently unavailable. Authoritative records cannot be retrieved or verified.',
        'Failed',
        503
      );
    }
    return this.snapshot;
  }

  public assertWritable(): void {
    if (this.mode === 'production') {
      throw new DrivePersistenceError(
        'Production Google Drive transport is not connected. Cannot persist or verify authoritative writes in Production Mode.',
        'Read-only',
        503
      );
    }
    if (this.simulatedFailure === 'unavailable') {
      throw new DrivePersistenceError(
        'Google Drive unavailable: write aborted because authoritative persistence cannot be verified.',
        'Failed',
        503
      );
    }
    if (this.simulatedFailure === 'read_only') {
      throw new DrivePersistenceError(
        'Google Drive is in Read-only mode: persistent mutations are blocked.',
        'Read-only',
        403
      );
    }
    if (this.simulatedFailure === 'conflict') {
      throw new DrivePersistenceError(
        'Google Drive concurrency conflict detected: remote record_version changed before write.',
        'Conflict detected',
        409
      );
    }
  }

  public saveCheckpoint(recordId: string, version: number, payload: unknown): void {
    this.snapshot.checkpoints[`pre-update-${recordId}-v${version}`] = {
      saved_at: new Date().toISOString(),
      payload: structuredClone(payload),
    };
  }

  public verifyAndMarkSynced(): string {
    this.syncStatus = 'Synced';
    this.lastVerifiedAt = new Date().toISOString();
    this.snapshot.master_index.updated_at = this.lastVerifiedAt;
    return this.lastVerifiedAt;
  }
}

export const driveAdapter = new GoogleDriveAdapter();
