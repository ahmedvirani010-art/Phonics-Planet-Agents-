import { html, type SafeHtml } from '../../components/ui/html';
import { Pill, SmallPill } from '../../components/ui/pill';
import { EmptyState, FilterChips, KpiTile, ProgressBar, Tabs } from '../../components/ui/primitives';
import type { Agent, OsState, Responsibility, UiState } from '../../types/domain';

function renderResponsibilityPlaybook(agent: Agent, resp: Responsibility): SafeHtml {
  return html`
    <div class="space-y-6">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div class="flex items-center gap-2 text-xs font-semibold mb-1">
            <button type="button" data-action="back-workforce" class="text-ink-2 hover:text-terra">Agent Workforce</button>
            <span class="text-ink-2">/</span>
            <button type="button" data-action="back-agent" class="text-terra hover:underline">← Back to ${agent.name}</button>
          </div>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">${resp.title}</h1>
            ${Pill(resp.gate)}
            ${Pill(resp.cadence, 'stone')}
          </div>
          <p class="text-xs text-ink-2 mt-1">Owned by <b>${agent.name}</b> • Trigger: <b>${resp.trigger}</b></p>
        </div>
        <button type="button" data-action="copy-text" data-value="${resp.prompt}" class="px-3.5 py-2 rounded-lg text-xs font-semibold btn-primary self-start sm:self-auto">Copy Query Prompt</button>
      </div>

      <div class="card p-5 space-y-3 border-t-4 border-t-ink">
        <div class="flex items-center justify-between gap-2">
          <div>
            <h2 class="font-editorial text-lg font-bold">Executable Query / System Prompt</h2>
            <p class="text-xs text-ink-2">Exact instruction executed by ${agent.name} when this responsibility runs.</p>
          </div>
          ${Pill(resp.id, 'stone', 'font-mono')}
        </div>
        <textarea id="respPromptEditor" rows="4" class="w-full p-4 rounded-xl border border-stone bg-cream font-mono text-xs text-ink leading-relaxed focus:outline-none focus:border-terra">${resp.prompt}</textarea>
        <div class="flex items-center justify-between gap-2">
          <span class="text-[11px] text-ink-2">Edit inline and save to persist in local browser state.</span>
          <button type="button" data-action="save-resp-prompt" data-id="${agent.id}|${resp.id}" class="px-3.5 py-1.5 rounded-lg text-xs font-semibold btn-outline">Save Prompt Changes</button>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div class="xl:col-span-6 card p-5 space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="font-editorial text-lg font-bold">Context Injected When Query Runs</h2>
            ${SmallPill(`${resp.context.length} Sources`, 'green')}
          </div>
          <div class="space-y-2">
            ${resp.context.map(
              (c, idx) => html`
                <div class="p-3 rounded-xl border border-stone bg-cream flex items-start gap-2.5 text-xs">
                  <span class="px-1.5 py-0.5 rounded bg-ink text-white font-mono text-[10px] shrink-0">${idx + 1}</span>
                  <span class="text-ink font-medium">${c}</span>
                </div>
              `,
            )}
          </div>
        </div>

        <div class="xl:col-span-6 space-y-4">
          <div class="card p-5 space-y-3 text-xs">
            <h2 class="font-editorial text-lg font-bold">Execution Spec &amp; Related Info</h2>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div class="p-3 rounded-xl bg-cream border border-stone">
                <div class="text-[10px] uppercase tracking-wider font-semibold text-ink-2">Trigger Mechanism</div>
                <div class="font-semibold text-ink mt-1">${resp.trigger}</div>
              </div>
              <div class="p-3 rounded-xl bg-cream border border-stone">
                <div class="text-[10px] uppercase tracking-wider font-semibold text-ink-2">Success KPI / Gate</div>
                <div class="font-semibold text-sage mt-1">${resp.kpi}</div>
              </div>
              <div class="p-3 rounded-xl bg-cream border border-stone sm:col-span-2">
                <div class="text-[10px] uppercase tracking-wider font-semibold text-ink-2">Output Artifact &amp; Handoff</div>
                <div class="font-semibold text-ink mt-1">${resp.output}</div>
              </div>
            </div>
            <div class="pt-1">
              <div class="text-[10px] uppercase tracking-wider font-semibold text-ink-2 mb-1.5">MCP Servers &amp; Tools</div>
              <div class="flex flex-wrap gap-1.5">
                ${resp.tools.map((t) => html`<span class="px-2.5 py-1 rounded-lg bg-surface border border-stone font-medium text-ink">${t}</span>`)}
              </div>
            </div>
          </div>

          <div class="card p-5 space-y-2 text-xs">
            <div class="flex items-center justify-between">
              <h3 class="font-editorial text-base font-bold">Guardrails &amp; Hard Constraints</h3>
              <button type="button" data-action="goto-screen" data-value="memory" class="text-[11px] font-semibold text-terra hover:underline">Master Policy →</button>
            </div>
            <div class="space-y-1.5 text-sage font-medium">
              ${resp.guardrails.map((g) => html`<div>✓ ${g}</div>`)}
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderAgentDetail(agent: Agent, ui: UiState): SafeHtml {
  const activeResp = ui.selectedRespId
    ? agent.responsibilities.find((r) => r.id === ui.selectedRespId)
    : undefined;
  if (activeResp) return renderResponsibilityPlaybook(agent, activeResp);

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <button type="button" data-action="back-workforce" class="text-xs font-semibold text-terra hover:underline mb-1">← Back to Agent Workforce</button>
          <div class="flex flex-wrap items-center gap-2.5">
            <h1 class="font-editorial text-2xl sm:text-3xl font-bold">${agent.name}</h1>
            ${Pill(agent.status, agent.status === 'Active' ? 'green' : 'stone')}
            ${Pill(agent.tier)}
            <span class="text-xs font-semibold text-sage">${agent.qaRate}% QA</span>
          </div>
          <p class="text-xs text-ink-2 mt-1">${agent.domain} • Input: <b>${agent.upstream}</b> → Handoff: <b>${agent.downstream}</b></p>
        </div>
        <div class="flex flex-wrap items-center gap-2 shrink-0">
          <div class="inline-flex bg-surface p-1 rounded-xl border border-stone">
            ${(['L1 Auto', 'L2 Report', 'L3 HITL'] as const).map(
              (t) => html`
                <button type="button" data-action="set-agent-tier" data-id="${agent.id}" data-value="${t}" class="px-2.5 py-1 rounded-lg text-[11px] font-semibold transition ${agent.tier === t ? 'bg-ink text-white' : 'text-ink-2 hover:bg-paper'}">${t}</button>
              `,
            )}
          </div>
          <button type="button" data-action="toggle-agent-status" data-id="${agent.id}" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-outline">${agent.status === 'Active' ? 'Pause' : 'Resume'}</button>
          <button type="button" data-action="run-agent-now" data-id="${agent.id}" class="px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary">Run Check Now</button>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div class="card p-5 space-y-4 border-t-4 border-t-terra">
          <div class="flex items-center justify-between">
            <div>
              <h2 class="font-editorial text-lg font-bold">Current Active Tasks</h2>
              <p class="text-xs text-ink-2">In-flight assignments for ${agent.name}.</p>
            </div>
            ${Pill(`${agent.currentTasks.length} Active`, 'terra')}
          </div>
          <div class="space-y-3">
            ${agent.currentTasks.map(
              (t) => html`
                <div class="p-3.5 rounded-xl border border-stone bg-cream space-y-2 text-xs">
                  <div class="flex items-center justify-between gap-2">
                    <span class="font-mono text-[11px] text-ink-2">${t.id} • Due ${t.due}</span>
                    <div class="flex items-center gap-1.5">
                      ${SmallPill(t.priority)}
                      ${SmallPill(t.status, 'stone')}
                    </div>
                  </div>
                  <div class="font-semibold text-ink">${t.title}</div>
                  <div class="flex items-center gap-2.5">
                    <div class="flex-1">${ProgressBar(t.progress, 'bg-terra')}</div>
                    <span class="font-semibold text-ink w-9 text-right">${t.progress}%</span>
                    <button type="button" data-action="advance-agent-task" data-id="${agent.id}|${t.id}" class="px-2 py-0.5 rounded-md text-[10px] font-semibold btn-outline">+10%</button>
                  </div>
                </div>
              `,
            )}
          </div>
        </div>

        <div class="card p-5 space-y-4 border-t-4 border-t-sage">
          <div class="flex items-center justify-between">
            <div>
              <h2 class="font-editorial text-lg font-bold">Future &amp; Scheduled Tasks</h2>
              <p class="text-xs text-ink-2">Upcoming work triggered by phase gates or calendars.</p>
            </div>
            ${Pill(`${agent.futureTasks.length} Upcoming`, 'green')}
          </div>
          <div class="space-y-3">
            ${agent.futureTasks.length > 0
              ? agent.futureTasks.map(
                  (t) => html`
                    <div class="p-3.5 rounded-xl border border-stone bg-cream space-y-2 text-xs">
                      <div class="flex items-center justify-between gap-2">
                        <span class="font-mono text-[11px] text-ink-2">${t.id}</span>
                        ${SmallPill(`Target: ${t.window}`, 'stone')}
                      </div>
                      <div class="font-semibold text-ink">${t.title}</div>
                      <div class="flex items-center justify-between gap-2 pt-1">
                        <span class="text-[11px] text-ink-2">Trigger: ${t.trigger}</span>
                        <button type="button" data-action="promote-future-task" data-id="${agent.id}|${t.id}" class="px-2.5 py-1 rounded-md text-[10px] font-semibold btn-outline shrink-0">Move to Current →</button>
                      </div>
                    </div>
                  `,
                )
              : EmptyState('All future tasks promoted to active!')}
          </div>
        </div>
      </div>

      <div class="card p-5 space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="font-editorial text-xl font-bold">Complete List of Responsibilities</h2>
            <p class="text-xs text-ink-2">Click any responsibility to inspect its executable prompt, context, tools, guardrails, and KPIs.</p>
          </div>
          ${Pill(`${agent.responsibilities.length} Defined`, 'stone')}
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          ${agent.responsibilities.map(
            (r) => html`
              <button type="button" data-action="open-resp" data-id="${r.id}" class="text-left p-4 rounded-xl border border-stone bg-cream hover:border-terra hover:bg-surface transition flex flex-col justify-between gap-3 group">
                <div class="space-y-2">
                  <div class="flex items-center justify-between gap-2">
                    <span class="font-mono text-[10px] text-ink-2">${r.id}</span>
                    ${SmallPill(r.gate)}
                  </div>
                  <div class="font-editorial text-base font-bold text-ink group-hover:text-terra transition">${r.title}</div>
                  <div class="text-[11px] text-ink-2 line-clamp-2">${r.prompt}</div>
                </div>
                <div class="pt-2.5 border-t border-stone-2 flex items-center justify-between text-[11px]">
                  <span class="text-ink-2">${r.cadence} • ${r.context.length} context</span>
                  <span class="font-semibold text-terra">Prompt &amp; Context →</span>
                </div>
              </button>
            `,
          )}
        </div>
      </div>

      <div class="card p-5 space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="font-editorial text-base font-bold">Recent Runs &amp; Connected MCPs</h3>
          <div class="flex flex-wrap gap-1.5">
            ${agent.mcps.map((m) => html`<span class="px-2 py-0.5 rounded-md bg-cream border border-stone text-[11px] font-medium text-ink-2">${m}</span>`)}
          </div>
        </div>
        <div class="divide-y divide-subtle text-xs">
          ${agent.logs.map(
            (l) => html`
              <div class="py-2.5 flex items-center justify-between gap-3">
                <span class="text-ink"><b class="text-sage mr-1.5">✓</b>${l.text}</span>
                <span class="text-[11px] text-ink-2 shrink-0">${l.time}</span>
              </div>
            `,
          )}
        </div>
      </div>
    </div>
  `;
}

export function renderAgentWorkforce(data: OsState, ui: UiState): SafeHtml {
  if (ui.selectedAgentId) {
    const opened = data.agents.find((a) => a.id === ui.selectedAgentId);
    if (opened) return renderAgentDetail(opened, ui);
  }

  const q1Count = data.queues.filter((q) => q.queue === 1).length;
  const activeAgents = data.agents.filter((a) => a.status === 'Active').length;
  const avgQa =
    data.agents.length > 0
      ? Math.round(data.agents.reduce((s, a) => s + a.qaRate, 0) / data.agents.length)
      : 0;
  const totalHoursSaved = data.agents
    .reduce((s, a) => s + (a.status === 'Active' ? a.hoursSaved : 0), 0)
    .toFixed(1);
  const activeAutos = data.automations.filter((a) => a.status === 'Active').length;

  const chief = data.agents.find((a) => a.role === 'Orchestrator');
  const specialists = data.agents.filter((a) => a.role !== 'Orchestrator');

  const rosterView = html`
    <div class="space-y-5">
      ${chief
        ? html`
            <button type="button" data-action="open-agent" data-id="${chief.id}" class="w-full text-left card p-5 border-l-4 border-l-ink hover:border-terra transition group">
              <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div class="space-y-1">
                  <div class="flex flex-wrap items-center gap-2">
                    <span class="w-2.5 h-2.5 rounded-full ${chief.status === 'Active' ? 'bg-sage' : 'bg-stone-thumb'}"></span>
                    <span class="font-editorial text-xl font-bold text-ink group-hover:text-terra transition">${chief.name}</span>
                    <span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-ink text-white">ORCHESTRATOR HUB</span>
                    ${SmallPill(chief.tier)}
                    <span class="text-xs font-semibold text-sage">${chief.qaRate}% QA</span>
                  </div>
                  <p class="text-xs text-ink-2">${chief.domain}</p>
                </div>
                <div class="flex flex-wrap items-center gap-3 shrink-0 text-xs">
                  <span class="px-2.5 py-1 rounded-lg bg-cream border border-stone font-medium">${chief.currentTasks.length} Current • ${chief.futureTasks.length} Future</span>
                  <span class="px-2.5 py-1 rounded-lg bg-cream border border-stone font-medium">${chief.responsibilities.length} Responsibilities</span>
                  <span class="px-3 py-1.5 rounded-lg font-semibold btn-primary">Open Agent Page →</span>
                </div>
              </div>
            </button>
          `
        : ''}

      <div class="px-1 text-xs font-semibold uppercase tracking-wider text-ink-2">
        ${specialists.length} Specialist Agents — Click any agent to inspect tasks, responsibilities &amp; prompts
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        ${specialists.map(
          (a) => html`
            <button type="button" data-action="open-agent" data-id="${a.id}" class="text-left card p-5 hover:border-terra transition flex flex-col justify-between gap-4 group">
              <div class="space-y-2.5">
                <div class="flex items-center justify-between gap-2">
                  <div class="flex items-center gap-2 min-w-0">
                    <span class="w-2 h-2 rounded-full shrink-0 ${a.status === 'Active' ? 'bg-sage' : 'bg-stone-thumb'}"></span>
                    <span class="font-editorial text-base font-bold text-ink group-hover:text-terra transition leading-snug">${a.name}</span>
                  </div>
                  ${SmallPill(a.tier)}
                </div>
                <p class="text-xs text-ink-2 leading-relaxed">${a.domain}</p>
                <div class="p-3 rounded-xl bg-cream border border-stone space-y-1.5 text-xs">
                  <div class="flex items-center justify-between">
                    <span class="text-[10px] uppercase tracking-wider font-semibold text-ink-2">Current Focus</span>
                    <span class="text-[11px] font-semibold text-terra">${a.progress}%</span>
                  </div>
                  <div class="font-semibold text-ink truncate">${a.task}</div>
                  ${ProgressBar(a.progress, 'bg-terra')}
                </div>
              </div>
              <div class="pt-3 border-t border-subtle flex items-center justify-between text-[11px]">
                <span class="text-ink-2"><b>${a.currentTasks.length}</b> active • <b>${a.futureTasks.length}</b> future • <b>${a.responsibilities.length}</b> duties</span>
                <span class="font-semibold text-terra">Open →</span>
              </div>
            </button>
          `,
        )}
      </div>
    </div>
  `;

  const agentNames = ['All', ...specialists.map((a) => a.name)];
  const filteredQueues =
    ui.queueAgentFilter === 'All'
      ? data.queues
      : data.queues.filter((q) => q.agent === ui.queueAgentFilter);

  const queueMeta = [
    { num: 1 as const, title: `Queue 1: Active (${q1Count}/2 WIP CAP)`, accent: 'border-t-4 border-t-terra' },
    { num: 2 as const, title: 'Queue 2: Next in Line', accent: 'border-t-4 border-t-sage' },
    { num: 3 as const, title: 'Queue 3: Backlog', accent: 'border-t-4 border-t-amber' },
    { num: 4 as const, title: 'Queue 4: On Hold / Deferred', accent: 'border-t-4 border-t-stone-thumb' },
  ];

  const queuesView = html`
    <div class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        ${FilterChips(agentNames, ui.queueAgentFilter, 'filter-queue-agent', 'terra')}
        <button type="button" data-action="open-add-queue-modal" class="px-3.5 py-1.5 rounded-lg text-xs font-semibold btn-primary">+ Add Queue Task</button>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        ${queueMeta.map((qm) => {
          const items = filteredQueues.filter((q) => q.queue === qm.num);
          return html`
            <div class="card ${qm.accent} p-4 flex flex-col gap-3">
              <div class="flex items-center justify-between">
                <h3 class="font-semibold text-xs text-ink">${qm.title}</h3>
                <span class="text-[11px] font-semibold text-ink-2">${items.length}</span>
              </div>
              <div class="space-y-2.5 flex-1">
                ${items.length > 0
                  ? items.map(
                      (item) => html`
                        <div class="p-3 rounded-xl border border-stone bg-cream space-y-2">
                          <div class="flex items-center justify-between gap-1.5">
                            ${SmallPill(item.priority)}
                            <span class="text-[10px] text-ink-2">${item.stage}</span>
                          </div>
                          <div class="font-semibold text-xs leading-snug">${item.title}</div>
                          <div class="flex items-center justify-between text-[11px] text-ink-2">
                            <span>${item.agent}</span>
                            <span class="font-semibold text-ink">${item.progress}%</span>
                          </div>
                          ${ProgressBar(item.progress, 'bg-sage')}
                          <div class="flex items-center gap-1.5 pt-1">
                            ${item.queue > 1 ? html`<button type="button" data-action="move-queue" data-id="${item.id}" data-value="-1" class="px-2 py-1 rounded-md text-[10px] font-medium btn-outline">← Promote</button>` : ''}
                            ${item.queue < 4 ? html`<button type="button" data-action="move-queue" data-id="${item.id}" data-value="1" class="px-2 py-1 rounded-md text-[10px] font-medium btn-outline">Demote →</button>` : ''}
                          </div>
                        </div>
                      `,
                    )
                  : EmptyState('No tasks in this queue')}
              </div>
            </div>
          `;
        })}
      </div>
    </div>
  `;

  const automationsView = html`
    <div class="card p-5 space-y-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h2 class="font-editorial text-lg font-bold">Automations &amp; Lifecycle Hooks</h2>
          <p class="text-xs text-ink-2">Scheduled runs, deterministic hooks, and workflow pipelines.</p>
        </div>
        ${Pill(`${activeAutos}/${data.automations.length} Enabled`, 'green')}
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="border-b border-stone text-ink-2 uppercase tracking-wider text-[11px]">
              <th class="py-2.5 pr-3">Automation</th>
              <th class="py-2.5 px-2">Primitive</th>
              <th class="py-2.5 px-2">Cadence</th>
              <th class="py-2.5 px-2">Owner Agent</th>
              <th class="py-2.5 px-2">Payoff</th>
              <th class="py-2.5 pl-2 text-right">Control</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-subtle">
            ${data.automations.map(
              (a) => html`
                <tr class="hover:bg-cream">
                  <td class="py-3 pr-3">
                    <div class="font-semibold text-ink">${a.name}</div>
                    <div class="text-[11px] text-ink-2">${a.id} • Last: ${a.lastRun}</div>
                  </td>
                  <td class="py-3 px-2">${SmallPill(a.primitive, a.primitive.includes('Hook') ? 'green' : a.primitive.includes('/') ? 'terra' : 'stone')}</td>
                  <td class="py-3 px-2 text-ink-2">${a.schedule}</td>
                  <td class="py-3 px-2 font-medium text-ink">${a.agent}</td>
                  <td class="py-3 px-2 text-ink-2">${a.payoff}</td>
                  <td class="py-3 pl-2 text-right whitespace-nowrap">
                    <button type="button" data-action="run-auto" data-id="${a.id}" class="px-2.5 py-1 rounded-md text-[11px] font-medium btn-outline mr-1">Run</button>
                    <button type="button" data-action="toggle-auto" data-id="${a.id}" class="px-2.5 py-1 rounded-md text-[11px] font-semibold ${a.status === 'Active' ? 'pill-green' : 'pill-stone'}">${a.status}</button>
                  </td>
                </tr>
              `,
            )}
          </tbody>
        </table>
      </div>
    </div>
  `;

  return html`
    <div class="space-y-6">
      <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-4">
        <div>
          <div class="text-xs text-ink-2">Organisation • Phase 1 Lean Operating Model</div>
          <h1 class="font-editorial text-2xl sm:text-3xl font-bold mt-0.5">Workforce &amp; System</h1>
        </div>
        ${Tabs(
          [
            { id: 'roster', label: `1. Agent Roster (${activeAgents}/${data.agents.length})` },
            { id: 'queues', label: `2. Controlled Queues (${q1Count}/2 WIP)` },
            { id: 'automations', label: `3. Automations (${activeAutos})` },
            { id: 'memory', label: '4. Memory & GitHub' },
          ],
          ui.workforceSubTab,
          'set-wf-subtab',
          'dark',
        )}
      </div>

      ${ui.workforceSubTab === 'memory'
        ? renderMemory(data, ui)
        : html`
            <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
              ${KpiTile({ label: 'Active Workforce', value: html`${activeAgents}<span class="text-sm font-sans font-normal text-ink-2"> / ${data.agents.length} online</span>` })}
              ${KpiTile({ label: 'Queue 1 WIP Cap', value: html`<span class="${q1Count >= 2 ? 'text-terra' : 'text-sage'}">${q1Count} / 2</span> <span class="text-xs font-sans font-semibold">${q1Count >= 2 ? 'AT CAP' : 'OPEN'}</span>` })}
              ${KpiTile({ label: 'Avg QA Pass Rate', value: html`<span class="text-sage">${avgQa}%</span>` })}
              ${KpiTile({ label: 'Owner Time Saved', value: html`${totalHoursSaved} <span class="text-sm font-sans font-normal text-ink-2">hrs/wk</span>` })}
            </div>

            ${ui.workforceSubTab === 'queues'
              ? queuesView
              : ui.workforceSubTab === 'automations'
                ? automationsView
                : rosterView}
          `}
    </div>
  `;
}
