import React, { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import { api } from '../api/client';
import {
  formatTimestamp,
  statusColorClass,
  type AgentId,
  type CommandMode,
  type SystemStatus,
} from '../types';

interface SettingsModalProps {
  actor: AgentId;
  status: SystemStatus;
  onClose: () => void;
  onChangeMode: (mode: CommandMode) => Promise<void>;
  onSimulateDrive: (state: 'none' | 'read_only' | 'unavailable' | 'conflict') => Promise<void>;
  onResetDemo: () => Promise<void>;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({
  actor,
  status,
  onClose,
  onChangeMode,
  onSimulateDrive,
  onResetDemo,
}) => {
  const [auditEntries, setAuditEntries] = useState<
    Array<{ timestamp: string; agent_id: string; action: string; resource: string; allowed: boolean; reason: string }>
  >([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .getAuditLog(actor)
      .then((res) => setAuditEntries(res.entries))
      .catch(() => setAuditEntries([]));
  }, [actor]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30 p-4" onClick={onClose}>
      <div
        className="w-full max-w-2xl bg-white border border-slate-200 rounded-lg shadow-xl max-h-[88vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Settings & Integration Status</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Architectural boundaries, Google Drive synchronization, repository schema contracts, and governance audit log.
            </p>
          </div>
          <button
            type="button"
            aria-label="Close settings"
            onClick={onClose}
            className="p-1 text-slate-400 hover:text-slate-900 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-6 text-xs">
          {/* Mode Switch */}
          <section className="space-y-2.5">
            <div className="flex items-center justify-between">
              <div>
                <h4 className="font-semibold text-slate-900">Operating mode</h4>
                <p className="text-slate-500 mt-0.5">
                  Strict separation between Synthetic Demonstration Mode and Connected Production Mode.
                </p>
              </div>
              <div className="flex items-center bg-slate-100 p-0.5 rounded-md">
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await onChangeMode('demonstration');
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className={`px-3 py-1 font-medium rounded cursor-pointer ${
                    status.mode === 'demonstration' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
                  }`}
                >
                  Demonstration
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await onChangeMode('production');
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className={`px-3 py-1 font-medium rounded cursor-pointer ${
                    status.mode === 'production' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
                  }`}
                >
                  Production
                </button>
              </div>
            </div>
          </section>

          {/* Integration Status Matrix */}
          <section className="border border-slate-200 rounded-lg divide-y divide-slate-200">
            <div className="p-3.5 flex items-start justify-between gap-4">
              <div>
                <div className="font-medium text-slate-900">Google Drive authoritative memory</div>
                <p className="text-slate-500 mt-0.5">{status.drive_message}</p>
                <p className="text-slate-400 mt-0.5 font-mono text-[11px]">
                  Last verified: {formatTimestamp(status.last_verified_at)}
                </p>
              </div>
              <span className={`font-semibold whitespace-nowrap ${statusColorClass(status.drive_sync_status)}`}>
                {status.drive_sync_status}
              </span>
            </div>

            <div className="p-3.5 flex items-start justify-between gap-4">
              <div>
                <div className="font-medium text-slate-900">AI agent execution gateway</div>
                <p className="text-slate-500 mt-0.5">{status.agent_execution_message}</p>
              </div>
              <span className="font-medium text-amber-700 whitespace-nowrap">
                {status.agent_execution_connected ? 'Connected' : 'Not connected'}
              </span>
            </div>

            <div className="p-3.5 flex items-start justify-between gap-4">
              <div>
                <div className="font-medium text-slate-900">Repository JSON Schema & governance validation</div>
                <p className="text-slate-500 mt-0.5">
                  Loaded {status.schemas_loaded.length} Draft 2020-12 schemas from `/schemas/`.
                </p>
              </div>
              <span
                className={`font-semibold whitespace-nowrap ${
                  status.repo_validation_errors.length === 0 ? 'text-emerald-700' : 'text-red-700'
                }`}
              >
                {status.repo_validation_errors.length === 0
                  ? 'All valid'
                  : `${status.repo_validation_errors.length} errors`}
              </span>
            </div>
          </section>

          {/* Drive safeguard verification controls (Demo mode only) */}
          {status.mode === 'demonstration' && (
            <section className="space-y-2">
              <h4 className="font-semibold text-slate-900">Demonstration safeguards & Drive state test</h4>
              <p className="text-slate-500">
                Verify how the interface blocks unverified writes when Google Drive is read-only, unavailable, or in conflict.
              </p>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                {(
                  [
                    ['none', 'Synced (normal)'],
                    ['read_only', 'Simulate Read-only'],
                    ['unavailable', 'Simulate Unavailable'],
                    ['conflict', 'Simulate Conflict'],
                  ] as const
                ).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    disabled={busy}
                    onClick={async () => {
                      setBusy(true);
                      try {
                        await onSimulateDrive(key);
                      } finally {
                        setBusy(false);
                      }
                    }}
                    className="px-3 py-1.5 border border-slate-200 rounded-md text-slate-700 hover:bg-slate-50 cursor-pointer"
                  >
                    {label}
                  </button>
                ))}
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await onResetDemo();
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="ml-auto px-3 py-1.5 border border-slate-300 rounded-md font-medium text-slate-900 hover:bg-slate-50 cursor-pointer"
                >
                  Reset demonstration data
                </button>
              </div>
            </section>
          )}

          {/* Server-side Governance Audit Trail */}
          <section className="space-y-2">
            <h4 className="font-semibold text-slate-900">Recent backend authority checks ({auditEntries.length})</h4>
            {auditEntries.length === 0 ? (
              <p className="text-slate-400">No authority checks recorded in this session yet.</p>
            ) : (
              <div className="border border-slate-200 rounded-lg divide-y divide-slate-200 max-h-44 overflow-y-auto">
                {auditEntries.slice(0, 12).map((entry, idx) => (
                  <div key={idx} className="px-3 py-2 flex items-baseline justify-between gap-3">
                    <div className="min-w-0">
                      <span className={`font-medium mr-2 ${entry.allowed ? 'text-emerald-700' : 'text-red-700'}`}>
                        {entry.allowed ? 'ALLOW' : 'DENY'}
                      </span>
                      <span className="font-mono text-slate-700">{entry.agent_id}</span>
                      <span className="text-slate-500"> → {entry.action}: {entry.reason}</span>
                    </div>
                    <span className="font-mono text-[11px] text-slate-400 shrink-0">
                      {formatTimestamp(entry.timestamp)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
};
