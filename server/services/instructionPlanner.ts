import { GoogleGenAI, Type } from '@google/genai';
import type { InstructionPlanProposal } from '../types.ts';

export class AiPlannerError extends Error {
  statusCode: number;
  code: string;
  constructor(message: string, code = 'AI_PLANNER_ERROR', statusCode = 500) {
    super(message);
    this.name = 'AiPlannerError';
    this.code = code;
    this.statusCode = statusCode;
  }
}

const VALID_SPECIALISTS = [
  'agent-chief-of-staff',
  'agent-customer-intelligence',
  'agent-product-innovation',
  'agent-seo-marketplace',
  'agent-aeo-brand-authority',
  'agent-faceless-marketing',
  'skill-educational-quality-assurance',
];

const VALID_SCOPES = [
  'draft_preparation',
  'product_investment',
  'pricing_or_discount',
  'live_listing_publish',
  'external_communication',
  'expenditure',
  'protected_memory_change',
  'system_architecture_change',
];

export function isAiPlannerConfigured(): boolean {
  return Boolean(process.env.GEMINI_API_KEY && process.env.GEMINI_API_KEY.trim().length > 0);
}

/**
 * Uses server-side @google/genai (gemini-4-hydrogen) to have the Chief of Staff
 * translate a natural-language business instruction into a structured Phonics Planet execution plan.
 * Propagates real configuration/upstream errors rather than masking them with fabricated AI output.
 */
export async function generateInstructionPlanWithGemini(instruction: string): Promise<InstructionPlanProposal> {
  const apiKey = process.env.GEMINI_API_KEY?.trim();
  if (!apiKey) {
    throw new AiPlannerError(
      'Authorized Gemini AI integration is not configured (GEMINI_API_KEY is unset). Add a key in Settings > Secrets or use the manual structured assignment template.',
      'AI_NOT_CONFIGURED',
      503
    );
  }

  const ai = new GoogleGenAI({
    apiKey,
    httpOptions: {
      headers: {
        'User-Agent': 'aistudio-build',
      },
    },
  });

  const systemInstruction = `You are the Chief of Staff (agent-chief-of-staff) for Phonics Planet, a Science of Reading phonics printables business selling on Etsy and Teachers Pay Teachers (TpT).
Translate the Business Owner's natural-language instruction into a concise, practical operational plan adhering strictly to Phonics Planet governance:
- Permanent specialist agents:
  1. agent-customer-intelligence (buyer pain points, demand validation, review analysis)
  2. agent-product-innovation (market gaps, commercial feasibility, VA-ready phonics product specs)
  3. agent-seo-marketplace (Etsy/TpT listing audits, keywords, conversion optimization, competitor benchmarks)
  4. agent-aeo-brand-authority (parent/teacher question mapping, answer-engine content, Reddit/Quora drafts)
  5. agent-faceless-marketing (Pinterest strategy, faceless tabletop video scripts, organic calendars)
- On-demand independent function: skill-educational-quality-assurance (mandatory for any educational content or instructional claim).
- Never force irrelevant agents into the plan; select ONLY the relevant agents.
- Authority tiers:
  - level_1: Autonomous research and draft preparation
  - level_2: Chief of Staff prioritization, delegation, and deliverable review
  - level_3: Explicit Owner Approval required for expenditure, product investment, pricing changes, live listing edits, external publishing/communications, protected memory changes, or architecture changes.
- Never assume approval to publish live or spend money; separate draft preparation from live execution.
Keep all strings crisp, concrete, and executive-ready.`;

  try {
    const response = await ai.models.generateContent({
      model: 'gemini-4-hydrogen',
      contents: `Owner instruction: "${instruction}"\n\nPrepare a structured Chief of Staff plan.`,
      config: {
        systemInstruction,
        responseMimeType: 'application/json',
        responseSchema: {
          type: Type.OBJECT,
          properties: {
            objective_interpretation: { type: Type.STRING },
            proposed_initiative: {
              type: Type.OBJECT,
              properties: {
                title: { type: Type.STRING },
                business_objective: { type: Type.STRING },
                expected_commercial_benefit: { type: Type.STRING },
                priority_score: { type: Type.INTEGER },
                authority_tier: { type: Type.STRING, enum: ['level_1', 'level_2', 'level_3'] },
              },
              required: ['title', 'business_objective', 'expected_commercial_benefit', 'priority_score', 'authority_tier'],
            },
            relevant_agents: {
              type: Type.ARRAY,
              items: { type: Type.STRING, enum: VALID_SPECIALISTS },
            },
            proposed_assignments: {
              type: Type.ARRAY,
              items: {
                type: Type.OBJECT,
                properties: {
                  title: { type: Type.STRING },
                  assigned_to: { type: Type.STRING, enum: VALID_SPECIALISTS },
                  objective: { type: Type.STRING },
                  expected_deliverable: { type: Type.STRING },
                  acceptance_criteria: { type: Type.ARRAY, items: { type: Type.STRING } },
                  dependencies: { type: Type.ARRAY, items: { type: Type.STRING } },
                  priority: { type: Type.STRING, enum: ['critical', 'high', 'medium', 'low'] },
                  requires_educational_qa: { type: Type.BOOLEAN },
                  review_authority: { type: Type.STRING, enum: ['level_1', 'level_2', 'level_3'] },
                },
                required: [
                  'title',
                  'assigned_to',
                  'objective',
                  'expected_deliverable',
                  'acceptance_criteria',
                  'dependencies',
                  'priority',
                  'requires_educational_qa',
                  'review_authority',
                ],
              },
            },
            approval_requirements: {
              type: Type.ARRAY,
              items: {
                type: Type.OBJECT,
                properties: {
                  scope: { type: Type.STRING, enum: VALID_SCOPES },
                  reason: { type: Type.STRING },
                  requires_owner_approval: { type: Type.BOOLEAN },
                },
                required: ['scope', 'reason', 'requires_owner_approval'],
              },
            },
          },
          required: [
            'objective_interpretation',
            'proposed_initiative',
            'relevant_agents',
            'proposed_assignments',
            'approval_requirements',
          ],
        },
      },
    });

    const rawText = (response.text ?? '').trim();
    if (!rawText) {
      throw new AiPlannerError('Gemini returned an empty response while preparing the instruction plan.', 'EMPTY_RESPONSE', 502);
    }

    const parsed = JSON.parse(rawText);
    return {
      source: 'gemini_ai',
      model: 'gemini-4-hydrogen',
      instruction,
      objective_interpretation: parsed.objective_interpretation,
      proposed_initiative: {
        ...parsed.proposed_initiative,
        priority_score: Math.min(100, Math.max(0, Number(parsed.proposed_initiative.priority_score) || 75)),
      },
      relevant_agents: parsed.relevant_agents,
      proposed_assignments: parsed.proposed_assignments,
      approval_requirements: parsed.approval_requirements,
      execution_notice:
        'Plan proposed by Chief of Staff AI. Creating assignments records them in the queue as prepared drafts; external agent execution runtime is not connected.',
    };
  } catch (err) {
    if (err instanceof AiPlannerError) throw err;
    const message = err instanceof Error ? err.message : 'Unknown Gemini API error';
    throw new AiPlannerError(`Gemini Chief of Staff planning failed: ${message}`, 'UPSTREAM_ERROR', 502);
  }
}

/**
 * Explicit manual structured template generator invoked ONLY when the user clicks
 * "Prepare Manual Draft Plan" without AI generation.
 */
export function buildManualStructuredTemplate(instruction: string): InstructionPlanProposal {
  const lower = instruction.toLowerCase();
  const isSalesOrListing = lower.includes('sales') || lower.includes('listing') || lower.includes('conversion') || lower.includes('etsy');
  const isMarketing = lower.includes('pinterest') || lower.includes('marketing') || lower.includes('campaign') || lower.includes('video');
  const isProduct = lower.includes('product') || lower.includes('profitable') || lower.includes('bundle') || lower.includes('phonics');

  if (isMarketing) {
    return {
      source: 'manual_template',
      instruction,
      objective_interpretation: `Manual structured draft prepared from owner instruction: "${instruction}". Scope restricted to organic faceless preparation prior to external publishing approval.`,
      proposed_initiative: {
        title: instruction.slice(0, 80),
        business_objective: instruction,
        expected_commercial_benefit: 'Organic discovery growth without paid media spend (validate conversion impact post-launch).',
        priority_score: 76,
        authority_tier: 'level_3',
      },
      relevant_agents: ['agent-faceless-marketing', 'agent-seo-marketplace'],
      proposed_assignments: [
        {
          title: 'Align target product keywords & landing listing hooks',
          assigned_to: 'agent-seo-marketplace',
          objective: 'Provide verified search phrases and top buyer value props for campaign messaging.',
          expected_deliverable: 'Keyword & hook alignment sheet',
          acceptance_criteria: ['Match existing Science of Reading product claims', 'No live listing edits'],
          dependencies: [],
          priority: 'medium',
          requires_educational_qa: false,
          review_authority: 'level_2',
        },
        {
          title: 'Prepare faceless organic campaign plan & tabletop scripts',
          assigned_to: 'agent-faceless-marketing',
          objective: `Draft the campaign calendar and faceless creative assets addressing: ${instruction}`,
          expected_deliverable: 'Campaign calendar & faceless video script brief',
          acceptance_criteria: ['100% faceless format', 'Zero unapproved external publishing'],
          dependencies: ['Align target product keywords & landing listing hooks'],
          priority: 'high',
          requires_educational_qa: false,
          review_authority: 'level_3',
        },
      ],
      approval_requirements: [
        {
          scope: 'external_communication',
          reason: 'Publishing pins, videos, or external social posts requires explicit Level 3 owner authorization.',
          requires_owner_approval: true,
        },
      ],
      execution_notice:
        'Manual template prepared (no AI model invoked). Assignments will be saved as prepared drafts; agent execution runtime is not connected.',
    };
  }

  if (isSalesOrListing) {
    return {
      source: 'manual_template',
      instruction,
      objective_interpretation: `Manual structured diagnostic draft for: "${instruction}". Pairs buyer friction diagnosis with marketplace conversion audit before proposing live listing changes.`,
      proposed_initiative: {
        title: instruction.slice(0, 80),
        business_objective: instruction,
        expected_commercial_benefit: 'Identify root causes of conversion or traffic decline and prepare verified corrective drafts.',
        priority_score: 85,
        authority_tier: 'level_3',
      },
      relevant_agents: ['agent-seo-marketplace', 'agent-customer-intelligence'],
      proposed_assignments: [
        {
          title: 'Audit listing funnel, search ranking, and competitor benchmarks',
          assigned_to: 'agent-seo-marketplace',
          objective: 'Diagnose impression vs click-through vs conversion changes across active listings.',
          expected_deliverable: 'Listing conversion audit & draft optimization recommendations',
          acceptance_criteria: ['Separate observed shop metrics from hypotheses', 'Draft-only; zero live listing edits'],
          dependencies: [],
          priority: 'high',
          requires_educational_qa: false,
          review_authority: 'level_2',
        },
        {
          title: 'Review recent buyer feedback and shifting parent demand signals',
          assigned_to: 'agent-customer-intelligence',
          objective: 'Check whether buyer objections, price sensitivity, or seasonal needs changed.',
          expected_deliverable: 'Customer friction & demand memo',
          acceptance_criteria: ['Cite verifiable customer quotes or reviews', 'Document sample limitations'],
          dependencies: [],
          priority: 'high',
          requires_educational_qa: false,
          review_authority: 'level_2',
        },
      ],
      approval_requirements: [
        {
          scope: 'live_listing_publish',
          reason: 'Any resulting live Etsy/TpT listing edit requires explicit Level 3 owner approval.',
          requires_owner_approval: true,
        },
      ],
      execution_notice:
        'Manual template prepared (no AI model invoked). Assignments will be saved as prepared drafts; agent execution runtime is not connected.',
    };
  }

  return {
    source: 'manual_template',
    instruction,
    objective_interpretation: `Manual structured research & commercial scoping plan for: "${instruction}".`,
    proposed_initiative: {
      title: instruction.slice(0, 80),
      business_objective: instruction,
      expected_commercial_benefit: isProduct
        ? 'Validate demand and unit economics before committing VA production budget.'
        : 'Deliver evidence-backed recommendations to inform owner decision-making.',
      priority_score: 80,
      authority_tier: isProduct ? 'level_3' : 'level_2',
    },
    relevant_agents: ['agent-customer-intelligence', 'agent-product-innovation'],
    proposed_assignments: [
      {
        title: 'Validate customer pain points and purchasing demand',
        assigned_to: 'agent-customer-intelligence',
        objective: `Gather evidence-backed customer insights relevant to: ${instruction}`,
        expected_deliverable: 'Validated evidence dossier (EVD-*)',
        acceptance_criteria: ['Separate verified evidence from assumptions', 'Document source locators and limitations'],
        dependencies: [],
        priority: 'high',
        requires_educational_qa: false,
        review_authority: 'level_2',
      },
      {
        title: 'Assess commercial feasibility and draft product opportunity memo',
        assigned_to: 'agent-product-innovation',
        objective: 'Evaluate market gap, differentiation, pricing, and conservative profitability.',
        expected_deliverable: 'Commercial feasibility & opportunity memo',
        acceptance_criteria: ['Include conservative break-even model', 'Flag educational scope for Independent QA'],
        dependencies: ['Validate customer pain points and purchasing demand'],
        priority: 'high',
        requires_educational_qa: true,
        review_authority: 'level_2',
      },
    ],
    approval_requirements: [
      {
        scope: 'product_investment',
        reason: 'Product development investment or VA budget requires explicit Level 3 owner approval.',
        requires_owner_approval: true,
      },
    ],
    execution_notice:
      'Manual template prepared (no AI model invoked). Assignments will be saved as prepared drafts; agent execution runtime is not connected.',
  };
}
