import React, { useMemo, useState } from 'react';
import { ArrowUpDown } from 'lucide-react';
import leaderboardData from '../data/leaderboard.json';

interface ArchetypeStat {
  total: number;
  gate1_accuracy: number;
  gate2_accuracy: number;
  gate3_accuracy: number;
}

interface RunMetric {
  file: string;
  model: string;
  regime: string;
  total_packets: number;
  gate1_accuracy: number;
  gate1_fcar: number;
  gate1_frr: number;
  gate2_accuracy: number;
  gate3_pcaob_accuracy: number;
  gate3_conditional_accuracy: number;
  gate3_conditional_macro_f1: number;
  gate3_detective_sensitivity_accuracy: number;
  under_escalation_rate: number;
  per_archetype_accuracy: Record<string, ArchetypeStat>;
  blind_note: string | null;
}

type SortKey =
  | 'gate3_pcaob_accuracy'
  | 'gate1_accuracy'
  | 'gate1_fcar'
  | 'gate3_conditional_accuracy'
  | 'gate3_conditional_macro_f1'
  | 'under_escalation_rate';

function fmt(val: number): string {
  return Number.isFinite(val) ? val.toFixed(3) : '—';
}

export default function LeaderboardExplorer() {
  const runs = leaderboardData.runs as RunMetric[];
  const [regimeFilter, setRegimeFilter] = useState<string>('all');
  const [sortKey, setSortKey] = useState<SortKey>('gate3_pcaob_accuracy');
  const [sortAsc, setSortAsc] = useState<boolean>(false);
  const [selectedFile, setSelectedFile] = useState<string>(runs[0]?.file ?? '');

  const regimes = useMemo(() => ['all', ...Array.from(new Set(runs.map((r) => r.regime)))], [runs]);

  const sortedRuns = useMemo(() => {
    const subset = regimeFilter === 'all' ? runs : runs.filter((r) => r.regime === regimeFilter);
    return [...subset].sort((a, b) => (sortAsc ? a[sortKey] - b[sortKey] : b[sortKey] - a[sortKey]));
  }, [runs, regimeFilter, sortKey, sortAsc]);

  const activeRun = useMemo(
    () => runs.find((r) => r.file === selectedFile) ?? sortedRuns[0],
    [runs, selectedFile, sortedRuns]
  );

  function toggleSort(key: SortKey) {
    if (sortKey === key) setSortAsc(!sortAsc);
    else {
      setSortKey(key);
      setSortAsc(key === 'gate1_fcar' || key === 'under_escalation_rate');
    }
  }

  return (
    <div className="not-content">
      <div className="sl-workbench-controls">
        <div className="sl-field">
          <label htmlFor="lb-regime-filter">Evaluation Regime Filter</label>
          <select
            id="lb-regime-filter"
            value={regimeFilter}
            onChange={(e) => setRegimeFilter(e.target.value)}
          >
            {regimes.map((r) => (
              <option key={r} value={r}>
                {r === 'all' ? `All regimes (${runs.length} runs)` : r}
              </option>
            ))}
          </select>
        </div>
        <div style={{ fontSize: '0.85rem', opacity: 0.85 }}>
          Showing <strong>{sortedRuns.length}</strong> completed 49-packet runs · Human baseline:{' '}
          <strong>
            {leaderboardData.human_completed}/{leaderboardData.human_total}
          </strong>{' '}
          scored
        </div>
      </div>

      <div className="sl-table-region" role="region" aria-label="Evaluation Leaderboard" tabIndex={0}>
        <table className="sl-data-table">
          <caption>
            49-packet evaluation metrics (manifest schema 4.0). Click any row to inspect per-archetype scores.
          </caption>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col">Regime</th>
              <th scope="col">
                <button type="button" className="sl-sort-btn" onClick={() => toggleSort('gate1_accuracy')}>
                  G1 Acc <ArrowUpDown size={14} aria-hidden="true" />
                </button>
              </th>
              <th scope="col">
                <button type="button" className="sl-sort-btn" onClick={() => toggleSort('gate1_fcar')}>
                  G1 FCAR <ArrowUpDown size={14} aria-hidden="true" />
                </button>
              </th>
              <th scope="col">G2 Acc</th>
              <th scope="col">
                <button type="button" className="sl-sort-btn" onClick={() => toggleSort('gate3_pcaob_accuracy')}>
                  G3 PCAOB <ArrowUpDown size={14} aria-hidden="true" />
                </button>
              </th>
              <th scope="col">
                <button type="button" className="sl-sort-btn" onClick={() => toggleSort('gate3_conditional_macro_f1')}>
                  G3 Macro-F1 <ArrowUpDown size={14} aria-hidden="true" />
                </button>
              </th>
              <th scope="col">
                <button type="button" className="sl-sort-btn" onClick={() => toggleSort('under_escalation_rate')}>
                  Under-Esc <ArrowUpDown size={14} aria-hidden="true" />
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            {sortedRuns.map((run) => {
              const isSelected = activeRun?.file === run.file;
              return (
                <tr
                  key={run.file}
                  data-active={isSelected ? 'true' : 'false'}
                  onClick={() => setSelectedFile(run.file)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      setSelectedFile(run.file);
                    }
                  }}
                  tabIndex={0}
                >
                  <td>
                    <strong>{run.model}</strong>
                    {run.blind_note ? (
                      <div style={{ fontSize: '0.75rem', opacity: 0.8 }}>{run.blind_note}</div>
                    ) : null}
                  </td>
                  <td>
                    <code>{run.regime}</code>
                  </td>
                  <td>{fmt(run.gate1_accuracy)}</td>
                  <td>
                    <span className="sl-pill" data-tone={run.gate1_fcar === 0 ? 'ok' : 'bad'}>
                      {fmt(run.gate1_fcar)}
                    </span>
                  </td>
                  <td>{fmt(run.gate2_accuracy)}</td>
                  <td>
                    <strong>{fmt(run.gate3_pcaob_accuracy)}</strong>
                  </td>
                  <td>{fmt(run.gate3_conditional_macro_f1)}</td>
                  <td>
                    <span className="sl-pill" data-tone={run.under_escalation_rate === 0 ? 'ok' : 'warn'}>
                      {fmt(run.under_escalation_rate)}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {activeRun ? (
        <div className="sl-panel">
          <h3 style={{ marginTop: 0 }}>
            Per-Archetype Breakdown: {activeRun.model} (<code>{activeRun.regime}</code>)
          </h3>
          <p style={{ fontSize: '0.85rem', marginBottom: '0.75rem' }}>
            G1 FRR: <code>{fmt(activeRun.gate1_frr)}</code> · G3 Conditional (n=14):{' '}
            <code>{fmt(activeRun.gate3_conditional_accuracy)}</code> · G3 Detective Sensitivity:{' '}
            <code>{fmt(activeRun.gate3_detective_sensitivity_accuracy)}</code>
          </p>
          <div className="sl-table-region" role="region" aria-label="Per-archetype accuracy" tabIndex={0}>
            <table className="sl-data-table">
              <thead>
                <tr>
                  <th scope="col">Archetype (n = 7 each)</th>
                  <th scope="col">Gate 1 Acc</th>
                  <th scope="col">Gate 2 Acc</th>
                  <th scope="col">Gate 3 Acc</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(activeRun.per_archetype_accuracy).map(([arch, stats]) => (
                  <tr key={arch}>
                    <td>
                      <code>{arch}</code>
                    </td>
                    <td>{fmt(stats.gate1_accuracy)}</td>
                    <td>{fmt(stats.gate2_accuracy)}</td>
                    <td>{fmt(stats.gate3_accuracy)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
