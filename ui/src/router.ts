import type { ScreenId, UiState } from './types/domain';

const VALID_SCREENS = new Set<ScreenId>([
  'command',
  'decisions',
  'catalog',
  'pipeline',
  'workforce',
  'personas',
  'storefront',
  'financials',
  'memory',
  'loop',
  'curriculum',
  'listing',
]);

export interface ParsedRoute {
  screen: ScreenId;
  param1?: string;
  param2?: string;
}

export function parseHash(hash: string): ParsedRoute {
  const cleaned = hash.replace(/^#\/?/, '').trim();
  if (!cleaned) return { screen: 'command' };
  const parts = cleaned.split('/').map((p) => decodeURIComponent(p));
  const first = parts[0] as ScreenId;
  if (!VALID_SCREENS.has(first)) return { screen: 'command' };
  return {
    screen: first,
    param1: parts[1] || undefined,
    param2: parts[2] || undefined,
  };
}

export function buildHash(route: ParsedRoute): string {
  const segs = [route.screen];
  if (route.param1) segs.push(encodeURIComponent(route.param1));
  if (route.param2) segs.push(encodeURIComponent(route.param2));
  return `#/${segs.join('/')}`;
}

export function applyRouteToUi(
  route: ParsedRoute,
  ui: UiState,
  defaultSkuId?: string | null,
): void {
  // Resolve hidden legacy deep links onto their parent screens.
  if (route.screen === 'loop') {
    ui.activeScreen = 'decisions';
    ui.decisionsSubTab = 'log';
    return;
  }
  if (route.screen === 'curriculum') {
    ui.activeScreen = 'pipeline';
    ui.pipelineSubTab = 'studio';
    return;
  }
  if (route.screen === 'listing') {
    ui.activeScreen = 'catalog';
    ui.catalogDetailTab = 'diff';
    ui.selectedCatalogSkuId = route.param1 ?? defaultSkuId ?? ui.selectedCatalogSkuId;
    return;
  }

  ui.activeScreen = route.screen;

  if (route.screen === 'command') {
    ui.selectedPillarId = route.param1 === 'pillar' ? (route.param2 ?? null) : null;
  } else if (route.screen === 'workforce') {
    ui.selectedAgentId = route.param1 ?? null;
    ui.selectedRespId = route.param2 ?? null;
  } else if (route.screen === 'catalog') {
    ui.selectedCatalogSkuId = route.param1 ?? null;
    if (route.param2 === 'diff' || route.param2 === 'triage') {
      ui.catalogDetailTab = route.param2;
    }
  } else if (route.screen === 'decisions') {
    if (route.param1 === 'log' || route.param1 === 'pending') {
      ui.decisionsSubTab = route.param1;
    }
  } else if (route.screen === 'pipeline') {
    if (route.param1 === 'studio') {
      ui.pipelineSubTab = 'studio';
      ui.selectedDiscoveryId = null;
      ui.selectedPipelineStage = null;
      ui.selectedPipelineItemId = null;
    } else if (route.param1 === 'discovery' && route.param2) {
      ui.pipelineSubTab = 'board';
      ui.selectedDiscoveryId = route.param2;
      ui.selectedPipelineStage = null;
      ui.selectedPipelineItemId = null;
    } else if (route.param1 === 'stage' && route.param2) {
      const stageNum = parseInt(route.param2, 10);
      ui.pipelineSubTab = 'board';
      ui.selectedDiscoveryId = null;
      ui.selectedPipelineStage = stageNum >= 1 && stageNum <= 6 ? stageNum : null;
      ui.selectedPipelineItemId = null;
    } else if (route.param1 && /^stage-[1-6]$/.test(route.param1)) {
      ui.pipelineSubTab = 'board';
      ui.selectedDiscoveryId = null;
      ui.selectedPipelineStage = parseInt(route.param1.slice(6), 10);
      ui.selectedPipelineItemId = route.param2 ?? null;
    } else {
      ui.pipelineSubTab = 'board';
      ui.selectedDiscoveryId = null;
      ui.selectedPipelineStage = null;
      ui.selectedPipelineItemId = null;
    }
  }
}

export function routeFromUi(ui: UiState): ParsedRoute {
  if (ui.activeScreen === 'command' && ui.selectedPillarId) {
    return {
      screen: 'command',
      param1: 'pillar',
      param2: ui.selectedPillarId,
    };
  }
  if (ui.activeScreen === 'workforce' && ui.selectedAgentId) {
    return {
      screen: 'workforce',
      param1: ui.selectedAgentId,
      param2: ui.selectedRespId ?? undefined,
    };
  }
  if (ui.activeScreen === 'catalog' && ui.selectedCatalogSkuId) {
    return {
      screen: 'catalog',
      param1: ui.selectedCatalogSkuId,
      param2: ui.catalogDetailTab === 'diff' ? 'diff' : undefined,
    };
  }
  if (ui.activeScreen === 'decisions' && ui.decisionsSubTab === 'log') {
    return { screen: 'decisions', param1: 'log' };
  }
  if (ui.activeScreen === 'pipeline') {
    if (ui.pipelineSubTab === 'studio') {
      return { screen: 'pipeline', param1: 'studio' };
    }
    if (ui.selectedDiscoveryId) {
      return { screen: 'pipeline', param1: 'discovery', param2: ui.selectedDiscoveryId };
    }
    if (ui.selectedPipelineStage !== null) {
      return {
        screen: 'pipeline',
        param1: `stage-${ui.selectedPipelineStage}`,
        param2: ui.selectedPipelineItemId ?? undefined,
      };
    }
  }
  return { screen: ui.activeScreen };
}
