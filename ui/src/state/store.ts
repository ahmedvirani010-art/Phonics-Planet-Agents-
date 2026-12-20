import type { AppSnapshot, OsState, UiState } from '../types/domain';
import { SYNTHETIC_STATE, createInitialUiState } from '../data/fixtures';
import { cloneData, loadOsState, loadUiState, saveOsState, saveUiState } from './persistence';

export type Listener = (snapshot: AppSnapshot) => void;

export interface Store {
  getSnapshot(): AppSnapshot;
  getData(): OsState;
  getUi(): UiState;
  getDirtyCount(): number;
  markClean(): void;
  updateData(updater: (draft: OsState) => void): void;
  updateUi(updater: (draft: UiState) => void): void;
  replaceData(next: OsState): void;
  resetAll(): void;
  subscribe(listener: Listener): () => void;
}

export function createStore(initialData?: OsState, initialUi?: UiState): Store {
  let data: OsState = initialData ? cloneData(initialData) : loadOsState();
  let ui: UiState = initialUi ? cloneData(initialUi) : loadUiState();
  let dirtyCount = 0;
  const listeners = new Set<Listener>();

  const notify = (): void => {
    const snap: AppSnapshot = { data, ui };
    listeners.forEach((fn) => fn(snap));
  };

  return {
    getSnapshot: () => ({ data, ui }),
    getData: () => data,
    getUi: () => ui,
    getDirtyCount: () => dirtyCount,
    markClean() {
      dirtyCount = 0;
      notify();
    },
    updateData(updater) {
      updater(data);
      dirtyCount += 1;
      saveOsState(data);
      notify();
    },
    updateUi(updater) {
      updater(ui);
      saveUiState(ui);
      notify();
    },
    replaceData(next) {
      data = cloneData(next);
      dirtyCount = 0;
      saveOsState(data);
      // Keep UI selections valid against the newly imported dataset.
      ui.selectedDecisionId = data.decisions[0]?.id ?? null;
      ui.selectedPersonaId = data.personas[0]?.id ?? null;
      ui.selectedUnitId = data.curriculumUnits[0]?.id ?? null;
      ui.selectedCatalogSkuId = null;
      ui.selectedAgentId = null;
      ui.selectedRespId = null;
      saveUiState(ui);
      notify();
    },
    resetAll() {
      data = cloneData(SYNTHETIC_STATE);
      ui = createInitialUiState();
      dirtyCount = 0;
      saveOsState(data);
      saveUiState(ui);
      notify();
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}
