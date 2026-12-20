import { SYNTHETIC_STATE, createInitialUiState } from '../data/fixtures';
import type { OsState, UiState } from '../types/domain';

export const DATA_STORAGE_KEY = 'phonics_planet_os_state_v14';
export const UI_STORAGE_KEY = 'phonics_planet_os_ui_v14';

const REQUIRED_ARRAY_KEYS: ReadonlyArray<keyof OsState> = [
  'discoveryCandidates',
  'pipelineItems',
  'catalogProducts',
  'decisionLog',
  'strategyPillars',
  'engines',
  'decisions',
  'agents',
  'automations',
  'queues',
  'personas',
  'curriculumUnits',
  'microSkills',
  'rubric',
  'storefrontSteps',
  'aeoDiffs',
  'aeoObservations',
  'aeoClaimEvidence',
  'listingDiffs',
  'sprints',
  'spendEntries',
  'memoryLayers',
];

const ALLOWED_TOP_LEVEL_KEYS = new Set<string>([
  'meta',
  'ownerHoursUsed',
  'ownerHoursCap',
  'monthlyRevenue',
  'monthlyRevenueTarget',
  'flagshipAuditScore',
  'vaSpendActual',
  'vaBudgetCap',
  ...REQUIRED_ARRAY_KEYS,
]);

export function cloneData<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

export interface ValidationResult {
  ok: true;
  state: OsState;
}

export interface ValidationError {
  ok: false;
  error: string;
}

/**
 * Validates an imported JSON payload before merging into OS state.
 * Rejects non-objects, unknown top-level keys, and non-array collection fields.
 * Supports importing both v14 (`{ meta, ... }`) and legacy prototype v13 snapshots
 * by ignoring known legacy UI-only keys when `meta` is absent.
 */
const LEGACY_UI_KEYS = new Set<string>([
  'activeScreen',
  'decisionsSubTab',
  'catalogDetailTab',
  'workforceSubTab',
  'pipelineSubTab',
  'selectedAgentId',
  'openedAgentId',
  'selectedRespId',
  'selectedCatalogSkuId',
  'selectedDecisionId',
  'selectedPersonaId',
  'selectedUnitId',
  'queueAgentFilter',
  'discoveryFilter',
  'decisionFilter',
  'decisionLogFilter',
  'decisionLogSearch',
  'pipelineTierFilter',
  'catalogFilter',
  'personaPathFilter',
  'personaSearch',
  'aeoAudienceFilter',
  'listingReviewMode',
  'listingReviewTab',
  'engineFilter',
  'touchpoint',
  'memorySearch',
  'skuTelemetry',
  'experiments',
  'loopCycles',
  'loopStage',
  'skuTriageFilter',
]);

export function validateImportedState(raw: unknown): ValidationResult | ValidationError {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) {
    return { ok: false, error: 'Imported JSON must be an object.' };
  }
  const obj = raw as Record<string, unknown>;
  const isLegacy = !('meta' in obj);

  for (const key of Object.keys(obj)) {
    if (!ALLOWED_TOP_LEVEL_KEYS.has(key) && !(isLegacy && LEGACY_UI_KEYS.has(key))) {
      return { ok: false, error: `Unknown top-level key: "${key}"` };
    }
  }

  for (const key of REQUIRED_ARRAY_KEYS) {
    if (key in obj && !Array.isArray(obj[key])) {
      return { ok: false, error: `Field "${key}" must be an array.` };
    }
  }

  const base = cloneData(SYNTHETIC_STATE);
  for (const key of Object.keys(obj)) {
    if (ALLOWED_TOP_LEVEL_KEYS.has(key)) {
      (base as unknown as Record<string, unknown>)[key] = cloneData(obj[key]);
    }
  }
  if (isLegacy) {
    base.meta = {
      synthetic: false,
      schemaVersion: '1.0.0',
      label: 'Imported local snapshot (legacy v13 format)',
    };
  }
  return { ok: true, state: base };
}

export function loadOsState(): OsState {
  try {
    const raw = localStorage.getItem(DATA_STORAGE_KEY);
    if (!raw) return cloneData(SYNTHETIC_STATE);
    const parsed: unknown = JSON.parse(raw);
    const validated = validateImportedState(parsed);
    if (validated.ok) return validated.state;
  } catch {
    // Fall through to synthetic baseline on corrupt storage.
  }
  return cloneData(SYNTHETIC_STATE);
}

export function saveOsState(state: OsState): void {
  try {
    localStorage.setItem(DATA_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Storage quota or privacy mode; non-fatal.
  }
}

export function loadUiState(): UiState {
  const defaults = createInitialUiState();
  try {
    const raw = localStorage.getItem(UI_STORAGE_KEY);
    if (!raw) return defaults;
    const parsed = JSON.parse(raw) as Partial<UiState>;
    return { ...defaults, ...parsed };
  } catch {
    return defaults;
  }
}

export function saveUiState(ui: UiState): void {
  try {
    localStorage.setItem(UI_STORAGE_KEY, JSON.stringify(ui));
  } catch {
    // Non-fatal.
  }
}

export function serializeOsState(state: OsState): string {
  return JSON.stringify(state, null, 2);
}

export function parseImportedJson(text: string): ValidationResult | ValidationError {
  try {
    const parsed: unknown = JSON.parse(text);
    return validateImportedState(parsed);
  } catch {
    return { ok: false, error: 'File is not valid JSON.' };
  }
}
