export interface StateMeta {
  synthetic: boolean;
  schemaVersion: string;
  label?: string;
}

export type ScreenId =
  | 'command'
  | 'decisions'
  | 'catalog'
  | 'pipeline'
  | 'workforce'
  | 'personas'
  | 'storefront'
  | 'financials'
  | 'memory'
  | 'loop'
  | 'curriculum'
  | 'listing';

export type AutonomyTier = 'L1 Auto' | 'L2 Report' | 'L3 HITL';
export type AgentStatus = 'Active' | 'Paused' | 'Shelved';

export interface DiscoveryCandidate {
  id: string;
  title: string;
  tier: string;
  price: number;
  score: number;
  lift: string;
  zeroOverlap: boolean;
  customerPain: string;
  pastSuccess: string;
  competitorIntel: string;
  keyword: string;
  searches: number;
  clicks: number;
  competition: number;
  promoted: boolean;
}

export interface PipelineChecks {
  spec: boolean;
  pdfs: boolean;
  guide: boolean;
  qa: boolean;
  media: boolean;
  legal: boolean;
}

export interface PipelineItem {
  id: string;
  title: string;
  tier: string;
  price: number;
  stage: number;
  rubricScore: number;
  lift: string;
  owner: string;
  vaCost: number;
  checks: PipelineChecks;
}

export type CatalogWorkflowStatus =
  | 'Pending Approval'
  | 'Approved'
  | 'Revision Requested'
  | 'Deployed';

export interface CatalogProduct {
  id: string;
  title: string;
  format: string;
  tier: string;
  price: number;
  views: number;
  orders: number;
  netRev: number;
  feeDrag: number;
  changeType: string;
  suggestedAction: string;
  priority: string;
  visualBefore: string;
  visualAfter: string;
  visualChecklist: string[];
  textOriginal: string;
  textProposed: string;
  textNotes: string[];
  workflowStatus: CatalogWorkflowStatus;
  ownerComments: string;
  approvedAt: string | null;
  deployedAt: string | null;
  postViews: number;
  postOrders: number;
  postLogged: boolean;
}

export interface DecisionLogEntry {
  id: string;
  date: string;
  title: string;
  gate: string;
  owner: string;
  status: 'Pending' | 'Approved' | 'Deployed' | 'Deferred' | 'Rejected';
  rationale: string;
  outcome: string;
}

export interface StrategyPillar {
  id: string;
  name: string;
  phase: string;
  target: string;
  pct: number;
  status: string;
  priority?: string;
  owner?: string;
  rationale?: string;
  exitGate?: string;
  milestones?: string[];
  linkedScreen?: ScreenId;
}

export interface EngineHealth {
  name: string;
  owner: string;
  slip: number;
  open: number;
  health: string;
}

export interface DecisionBrief {
  decision: string;
  evidence: string;
  options: string;
  recommendation: string;
  benefit: string;
  costEffort: string;
  risks: string;
  delayCost: string;
}

export interface PendingDecision {
  id: string;
  title: string;
  gate: string;
  severity: 'Critical' | 'High' | 'Medium' | 'Low';
  status: 'Pending' | 'Approved' | 'Rejected' | 'Deferred' | 'Revision Requested';
  dueDate: string;
  workstream: string;
  brief: DecisionBrief;
  compliance: string[];
  targetType?: 'sku' | 'pipeline' | 'aeo' | 'financials' | 'memory';
  targetId?: string;
}

export interface AgentLog {
  time: string;
  text: string;
  ok: boolean;
}

export interface AgentTask {
  id: string;
  title: string;
  priority: string;
  progress: number;
  due: string;
  status: string;
}

export interface FutureTask {
  id: string;
  title: string;
  window: string;
  trigger: string;
}

export interface Responsibility {
  id: string;
  title: string;
  cadence: string;
  gate: AutonomyTier;
  trigger: string;
  prompt: string;
  context: string[];
  tools: string[];
  guardrails: string[];
  output: string;
  kpi: string;
}

export interface Agent {
  id: string;
  name: string;
  role: 'Orchestrator' | 'Specialist';
  domain: string;
  tier: AutonomyTier;
  task: string;
  progress: number;
  qaRate: number;
  status: AgentStatus;
  hoursSaved: number;
  lastRun: string;
  mcps: string[];
  upstream: string;
  downstream: string;
  logs: AgentLog[];
  currentTasks: AgentTask[];
  futureTasks: FutureTask[];
  responsibilities: Responsibility[];
}

export interface Automation {
  id: string;
  name: string;
  primitive: string;
  schedule: string;
  agent: string;
  status: 'Active' | 'Paused';
  lastRun: string;
  payoff: string;
}

export interface QueueItem {
  id: string;
  title: string;
  queue: 1 | 2 | 3 | 4;
  priority: string;
  stage: string;
  agent: string;
  progress: number;
}

export interface PersonaPain {
  code: string;
  label: string;
  status: string;
}

export interface PersonaEvidenceNote {
  source: string;
  summary: string;
  confidence: 'Verified' | 'Observed' | 'Hypothesis';
}

export interface Persona {
  id: string;
  name: string;
  badge: string;
  path: 'Home (Path B)' | 'Classroom (Path A)';
  stage: string;
  evidenceCount: number;
  trigger: string;
  adultJob: string;
  success: string;
  switchRoute: string;
  pains: PersonaPain[];
  skus: string[];
  ageRange?: string;
  setting?: string;
  budget?: string;
  printPreference?: string;
  timeAvailable?: string;
  coreMessage?: string;
  buyingTriggers?: string[];
  mustHaves?: string[];
  objections?: string[];
  channels?: string[];
  searchTerms?: string[];
  evidenceNotes?: PersonaEvidenceNote[];
}

export interface CurriculumUnit {
  id: string;
  title: string;
  lessons: string;
  ccss: string;
  status: string;
  price: string;
  lift: string;
}

export interface MicroSkill {
  id: string;
  label: string;
  done: boolean;
}

export interface RubricCriterion {
  key: string;
  label: string;
  score: number;
  max: number;
}

export interface StorefrontStep {
  id: string;
  label: string;
  done: boolean;
}

export interface AeoReadAloudChecks {
  parentAction: boolean;
  teacherFit: boolean;
  formatPrepClear: boolean;
  noHypeClaims: boolean;
}

export type AeoEngine =
  | 'ChatGPT'
  | 'ChatGPT (@Etsy)'
  | 'Gemini Apps'
  | 'Google AI Mode'
  | 'Claude Web Search';

export type AeoRunType = 'Independent Discovery' | 'URL-Supplied Accuracy';

export type AeoOutcome =
  | 'Target Item Link'
  | 'Shopping Card'
  | 'Shop Mention'
  | 'Other Shop Item'
  | 'Not Observed'
  | 'Not Tested'
  | 'Inaccessible';

export interface AeoObservation {
  id: string;
  engine: AeoEngine;
  surfaceMode: string;
  runType: AeoRunType;
  audience: 'Parent' | 'Teacher' | 'Homeschool';
  market: string;
  listingVersion: string;
  date: string;
  prompt: string;
  outcome: AeoOutcome;
  returnedUrlOrId: string;
  factualErrors: string;
  checkoutEligible: 'Verified' | 'Not Eligible' | 'Unknown';
  skuId: string;
}

export type AeoClaimStatus =
  | 'Supported'
  | 'Confirmed Issue'
  | 'Needs Confirmation'
  | 'Could Not Assess';

export interface AeoClaimEvidence {
  id: string;
  skuId: string;
  componentOrFile: string;
  supportedFact: string;
  publicClaim: string;
  status: AeoClaimStatus;
  gapNote: string;
}

export interface AeoDiff {
  id: string;
  question: string;
  audience: string;
  channel: string;
  tag: string;
  source: string;
  original: string;
  proposed: string;
  status: 'Pending' | 'Accepted' | 'Rejected';
  skuId?: string;
  primaryIntent?: string;
  evidenceSource?: string;
  placement?: string;
  evidenceLabel?: 'Verified' | 'Observed' | 'Inferred';
  overlapNote?: string;
  readAloudChecks?: AeoReadAloudChecks;
}

export interface ListingDiff {
  id: string;
  tab: 'Title' | '13 Tags' | 'Description' | 'Gallery & Alt Text';
  field: string;
  badge: string;
  points: number;
  source: string;
  original: string;
  proposed: string;
  status: 'Pending' | 'Accepted' | 'Rejected';
}

export interface Sprint {
  id: string;
  name: string;
  window: string;
  hours: string;
  lift: string;
  pct: number;
  status: string;
  hoursBudget?: number;
  hoursLogged?: number;
  owner?: string;
  startDay?: number;
  endDay?: number;
  estimatedLift?: number;
  actualLift?: number;
  deliverables?: string[];
  linkedSkuIds?: string[];
}

export interface SpendEntry {
  id: string;
  date: string;
  category: 'VA' | 'Tooling' | 'Listing Fees' | 'Other';
  description: string;
  amount: number;
  status: 'Approved' | 'Pending' | 'Recurring ($0)';
  approvedBy: string;
}

export interface MemoryLayer {
  id: string;
  name: string;
  cat: string;
  records: string;
  freshness: string;
  stale: boolean;
  locked: boolean;
}

/**
 * Pure domain/business state persisted to localStorage and exported as JSON.
 * UI-only view/filter state lives separately in `UiState`.
 */
export interface OsState {
  meta: StateMeta;
  ownerHoursUsed: number;
  ownerHoursCap: number;
  monthlyRevenue: number;
  monthlyRevenueTarget: number;
  flagshipAuditScore: number;
  vaSpendActual: number;
  vaBudgetCap: number;
  discoveryCandidates: DiscoveryCandidate[];
  pipelineItems: PipelineItem[];
  catalogProducts: CatalogProduct[];
  decisionLog: DecisionLogEntry[];
  strategyPillars: StrategyPillar[];
  engines: EngineHealth[];
  decisions: PendingDecision[];
  agents: Agent[];
  automations: Automation[];
  queues: QueueItem[];
  personas: Persona[];
  curriculumUnits: CurriculumUnit[];
  microSkills: MicroSkill[];
  rubric: RubricCriterion[];
  storefrontSteps: StorefrontStep[];
  aeoDiffs: AeoDiff[];
  aeoObservations: AeoObservation[];
  aeoClaimEvidence: AeoClaimEvidence[];
  listingDiffs: ListingDiff[];
  sprints: Sprint[];
  spendEntries: SpendEntry[];
  memoryLayers: MemoryLayer[];
}

/**
 * Ephemeral UI navigation & filter state (not mixed into exported business data).
 */
export interface UiState {
  activeScreen: ScreenId;
  commandSubTab: 'overview' | 'financials';
  financialsSubTab: 'sprints' | 'economics' | 'budget';
  aovSim: {
    targetAov: number;
    ordersPerMonth: number;
    offsiteAdsPct: 0 | 12 | 15;
  };
  decisionsSubTab: 'pending' | 'log';
  decisionFullBrief: boolean;
  catalogDetailTab: 'triage' | 'diff';
  catalogViewMode: 'baseline' | 'full';
  catalogSort: 'leaks' | 'views' | 'opv' | 'netRev' | 'netLift';
  workforceSubTab: 'roster' | 'queues' | 'automations' | 'memory';
  pipelineSubTab: 'board' | 'studio';
  aeoSubTab: 'lab' | 'qa' | 'entity' | 'personas' | 'gate';
  selectedAgentId: string | null;
  selectedRespId: string | null;
  selectedCatalogSkuId: string | null;
  selectedPillarId: string | null;
  selectedDiscoveryId: string | null;
  selectedPipelineStage: number | null;
  selectedPipelineItemId: string | null;
  selectedDecisionId: string | null;
  selectedPersonaId: string | null;
  selectedUnitId: string | null;
  queueAgentFilter: string;
  discoveryFilter: string;
  decisionFilter: string;
  decisionLogFilter: string;
  decisionLogSearch: string;
  pipelineTierFilter: string;
  catalogFilter: string;
  personaPathFilter: string;
  personaSearch: string;
  aeoAudienceFilter: string;
  aeoEngineFilter: string;
  aeoRunTypeFilter: string;
  aeoSkuFilter: string;
  listingReviewMode: 'Quick Review' | 'Deep Research';
  listingReviewTab: ListingDiff['tab'];
  engineFilter: string;
  touchpoint: 'Daily Digest' | 'Midweek Approval' | 'Weekly Review' | 'Monthly';
  memorySearch: string;
}

export interface AppSnapshot {
  data: OsState;
  ui: UiState;
}
