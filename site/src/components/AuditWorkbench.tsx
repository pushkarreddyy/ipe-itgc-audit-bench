import React, { useMemo, useState } from 'react';
import * as Tabs from '@radix-ui/react-tabs';
import {
  AlertTriangle,
  ArrowUpDown,
  CheckCircle2,
  Database,
  FileCheck2,
  FileText,
  Layers,
  Scale,
  Search,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';

export interface RunMetric {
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
  per_archetype_accuracy: Record<
    string,
    { total: number; gate1_accuracy: number; gate2_accuracy: number; gate3_accuracy: number }
  >;
  blind_note: string | null;
}

export interface CaseBundle {
  case_id: string;
  workpaper: {
    case_id: string;
    control_id: string;
    domain: string;
    title: string;
    scope_period: string;
    control_objective: string;
    extraction_parameters: {
      management_ipe_type: string;
      management_sql: string | null;
      authoritative_sql: string | null;
      management_csv_preview: string | null;
      queries_identical: boolean;
      root_cause_code: string;
      summary: string;
    };
    ipe_tie_out: {
      expected_source_count: number;
      reported_ipe_count: number;
      count_variance: number;
      expected_sha256: string;
      reported_sha256: string;
      checksum_match: boolean;
      ipe_source_type: string;
      source_reliability_grade: string;
      ipe_verdict: string;
    };
    schedules: {
      dropped_record_count: number;
      dropped_record_ids: string[];
      exception_count: number;
      exception_ids: string[];
    };
    conclusion: {
      final_conclusion: string;
      classification: string;
      pcaob_rating: string;
      three_lod_owner: string;
      rationale: string;
    };
  };
  memo: {
    memo_type: string;
    pcaob_as2201_classification: { rating: string; display_label: string };
    cccer: {
      condition: string;
      criteria: string;
      cause: string;
      effect: string;
      recommendation: string;
    };
    criteria_references: {
      pcaob_as2201_ref: string;
      aicpa_soc2_tsc: string;
      iso_27001_2022_annex_a: string;
      nist_sp800_53_rev5: string;
      shared_responsibility_owner: string;
    };
    three_lines_of_defense: Array<{
      line_of_defense: string;
      designated_owner: string;
      mandate: string;
    }>;
    compensating_control_check: {
      applicable: boolean;
      evaluated: boolean;
      sufficient: boolean | null;
      verdict: string;
      assessment: string;
    };
  } | null;
}

export interface CrosswalkRow {
  control_id: string;
  domain: string;
  test_procedure_automated_sql: string;
  pcaob_as2201_ref: string;
  aicpa_soc2_tsc: string;
  iso_27001_2022_annex_a: string;
  nist_sp800_53_rev5: string;
  evidence_type_preferred: string;
  shared_responsibility_owner: string;
}

interface Props {
  runs: RunMetric[];
  humanTotal: number;
  humanCompleted: number;
  cases: CaseBundle[];
  crosswalks: CrosswalkRow[];
  oscal: Record<string, unknown>;
  baseUrl: string;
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

function badgeClass(verdict: string): string {
  if (verdict === 'VALID_IPE' || verdict === 'CLEAN_PASS' || verdict === 'NO_DEFICIENCY') {
    return 'bg-emerald-100 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-200 border border-emerald-300 dark:border-emerald-700';
  }
  if (verdict.includes('REJECT') || verdict.includes('DEFECT') || verdict.includes('SIGNIFICANT') || verdict.includes('MATERIAL')) {
    return 'bg-red-100 text-red-900 dark:bg-red-950 dark:text-red-200 border border-red-300 dark:border-red-700';
  }
  return 'bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-200 border border-amber-300 dark:border-amber-700';
}

export default function AuditWorkbench({
  runs,
  humanTotal,
  humanCompleted,
  cases,
  crosswalks,
  oscal,
  baseUrl,
}: Props) {
  const [regimeFilter, setRegimeFilter] = useState<string>('all');
  const [sortKey, setSortKey] = useState<SortKey>('gate3_pcaob_accuracy');
  const [sortAsc, setSortAsc] = useState<boolean>(false);
  const [selectedRunKey, setSelectedRunKey] = useState<string>(runs[0]?.file ?? '');
  const [selectedCaseId, setSelectedCaseId] = useState<string>(cases[0]?.case_id ?? '');
  const [crosswalkQuery, setCrosswalkQuery] = useState<string>('');

  const filteredRuns = useMemo(() => {
    const subset = regimeFilter === 'all' ? runs : runs.filter((r) => r.regime === regimeFilter);
    return [...subset].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      return sortAsc ? av - bv : bv - av;
    });
  }, [runs, regimeFilter, sortKey, sortAsc]);

  const activeRun = useMemo(
    () => runs.find((r) => r.file === selectedRunKey) ?? filteredRuns[0],
    [runs, selectedRunKey, filteredRuns]
  );

  const activeCase = useMemo(
    () => cases.find((c) => c.case_id === selectedCaseId) ?? cases[0],
    [cases, selectedCaseId]
  );

  const filteredCrosswalks = useMemo(() => {
    const q = crosswalkQuery.trim().toLowerCase();
    if (!q) return crosswalks;
    return crosswalks.filter((row) =>
      Object.values(row).some((v) => String(v).toLowerCase().includes(q))
    );
  }, [crosswalks, crosswalkQuery]);

  const oscalResults = (oscal['assessment-results'] as { results?: Array<{ title?: string; findings?: unknown[] }> })?.results ?? [];

  function toggleSort(key: SortKey) {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(key === 'gate1_fcar' || key === 'under_escalation_rate');
    }
  }

  return (
    <Tabs.Root defaultValue="overview" className="w-full">
      <div
        role="region"
        aria-label="Workbench navigation"
        className="border-b border-[var(--line)] bg-[var(--subtle)] px-4 sm:px-6 overflow-x-auto"
      >
        <Tabs.List
          aria-label="Audit workbench sections"
          className="flex min-w-max gap-2 max-w-6xl mx-auto"
        >
          <Tabs.Trigger
            value="overview"
            className="audit-tab min-h-11 px-4 py-2.5 text-sm text-[var(--muted)] hover:text-[var(--ink)] transition-colors cursor-pointer flex items-center gap-2 rounded-t-md"
          >
            <Layers className="w-4 h-4" aria-hidden="true" />
            Three-Gate Methodology
          </Tabs.Trigger>
          <Tabs.Trigger
            value="leaderboard"
            className="audit-tab min-h-11 px-4 py-2.5 text-sm text-[var(--muted)] hover:text-[var(--ink)] transition-colors cursor-pointer flex items-center gap-2 rounded-t-md"
          >
            <Scale className="w-4 h-4" aria-hidden="true" />
            Leaderboard ({runs.length} Runs)
          </Tabs.Trigger>
          <Tabs.Trigger
            value="workpapers"
            className="audit-tab min-h-11 px-4 py-2.5 text-sm text-[var(--muted)] hover:text-[var(--ink)] transition-colors cursor-pointer flex items-center gap-2 rounded-t-md"
          >
            <FileCheck2 className="w-4 h-4" aria-hidden="true" />
            Workpapers &amp; CCCER ({cases.length})
          </Tabs.Trigger>
          <Tabs.Trigger
            value="crosswalks"
            className="audit-tab min-h-11 px-4 py-2.5 text-sm text-[var(--muted)] hover:text-[var(--ink)] transition-colors cursor-pointer flex items-center gap-2 rounded-t-md"
          >
            <Database className="w-4 h-4" aria-hidden="true" />
            Crosswalks &amp; OSCAL
          </Tabs.Trigger>
        </Tabs.List>
      </div>

      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
        {/* TAB 1: OVERVIEW */}
        <Tabs.Content value="overview" className="space-y-8 focus:outline-none">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-5">
              <div className="text-xs uppercase tracking-wider text-[var(--muted)]">Benchmark Corpus</div>
              <div className="mt-1 text-3xl font-bold font-editorial text-[var(--accent)]">49 Packets</div>
              <p className="mt-1 text-xs text-[var(--muted)]">7 ITGC archetypes x 7 schema variants (manifest v4.0)</p>
            </div>
            <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-5">
              <div className="text-xs uppercase tracking-wider text-[var(--muted)]">Evaluated Regimes</div>
              <div className="mt-1 text-3xl font-bold font-editorial">{runs.length} Runs</div>
              <p className="mt-1 text-xs text-[var(--muted)]">text_only, checklist_cot, sql_authoring, duckdb_tool</p>
            </div>
            <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-5">
              <div className="text-xs uppercase tracking-wider text-[var(--muted)]">IPE Traps Verified</div>
              <div className="mt-1 text-3xl font-bold font-editorial text-[var(--warn)]">4 Traps</div>
              <p className="mt-1 text-xs text-[var(--muted)]">UTC cutoff, INNER JOIN orphan, stale role filter, screenshot variance</p>
            </div>
            <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-5">
              <div className="text-xs uppercase tracking-wider text-[var(--muted)]">Blind Human Review</div>
              <div className="mt-1 text-3xl font-bold font-editorial">
                {humanCompleted}/{humanTotal}
              </div>
              <p className="mt-1 text-xs text-[var(--muted)]">
                Status in eval/human_baseline.csv (unpopulated until manual completion)
              </p>
            </div>
          </div>

          <section aria-labelledby="gates-heading" className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-6">
            <h2 id="gates-heading" className="text-xl font-bold font-editorial mb-4">
              Deterministic Three-Gate Audit Pipeline
            </h2>
            <div className="grid gap-4 md:grid-cols-3">
              <article className="rounded-md border border-[var(--line)] bg-[var(--subtle)] p-4">
                <div className="flex items-center gap-2 font-semibold text-sm text-[var(--accent)]">
                  <ShieldCheck className="w-4 h-4" aria-hidden="true" />
                  Gate 1: IPE Completeness Tie-Out
                </div>
                <p className="mt-2 text-sm text-[var(--muted)]">
                  Executes DuckDB <code className="font-code text-xs">EXCEPT</code> diffs and sorted SHA-256 checksums against authoritative tables. Any truncation or filter exclusion triggers <code className="font-code text-xs">REJECT_IPE</code> before control testing begins.
                </p>
              </article>
              <article className="rounded-md border border-[var(--line)] bg-[var(--subtle)] p-4">
                <div className="flex items-center gap-2 font-semibold text-sm text-[var(--accent)]">
                  <AlertTriangle className="w-4 h-4" aria-hidden="true" />
                  Gate 2: Control Conclusion Separation
                </div>
                <p className="mt-2 text-sm text-[var(--muted)]">
                  Strictly separates <code className="font-code text-xs">CLEAN_PASS</code>, <code className="font-code text-xs">IPE_EXTRACTION_DEFECT</code>, and <code className="font-code text-xs">CONTROL_OPERATING_EXCEPTION</code> so broken data extracts are never mislabeled as control compliance.
                </p>
              </article>
              <article className="rounded-md border border-[var(--line)] bg-[var(--subtle)] p-4">
                <div className="flex items-center gap-2 font-semibold text-sm text-[var(--accent)]">
                  <FileText className="w-4 h-4" aria-hidden="true" />
                  Gate 3: PCAOB AS 2201 &amp; 3LoD Triage
                </div>
                <p className="mt-2 text-sm text-[var(--muted)]">
                  Evaluates compensating control rigor (rejecting detective-only excuses for preventive SoD bypasses) and maps deficiencies across 1LOD, 2LOD, and 3LOD into GAO Yellow Book CCCER memos.
                </p>
              </article>
            </div>
          </section>

          <section aria-labelledby="chart-heading" className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <div>
                <h2 id="chart-heading" className="text-xl font-bold font-editorial">
                  Verified Regime Comparison Chart
                </h2>
                <p className="text-sm text-[var(--muted)]">
                  Generated directly from checked-in evaluation artifacts (<code className="font-code text-xs">docs/leaderboard_chart.svg</code>).
                </p>
              </div>
              <a
                href={`${baseUrl}/paper/main.pdf`}
                className="inline-flex items-center gap-2 min-h-10 px-4 py-2 rounded-md border border-[var(--line)] bg-[var(--subtle)] hover:border-[var(--accent)] text-sm font-medium no-underline text-[var(--ink)]"
              >
                <FileText className="w-4 h-4 text-[var(--accent)]" aria-hidden="true" />
                Download Draft Paper PDF
              </a>
            </div>
            <figure>
              <img
                src={`${baseUrl}/leaderboard_chart.svg`}
                alt="Benchmark accuracy and False Clean Accept Rate comparison across text_only, checklist_cot, sql_authoring, and duckdb_tool regimes."
                className="w-full h-auto rounded border border-[var(--line)] bg-white p-2"
              />
              <figcaption className="mt-2 text-xs text-[var(--muted)]">
                Zero-context text-only prompts frequently rubber-stamp truncated management extracts (high Gate 1 FCAR), whereas deterministic DuckDB tool verification drops FCAR to 0.000 across tested models.
              </figcaption>
            </figure>
          </section>
        </Tabs.Content>

        {/* TAB 2: LEADERBOARD */}
        <Tabs.Content value="leaderboard" className="space-y-6 focus:outline-none">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold font-editorial">49-Packet Evaluation Leaderboard</h2>
              <p className="text-sm text-[var(--muted)]">
                Click column headers to sort or filter by verification regime. Select any row to inspect per-archetype scores.
              </p>
            </div>
            <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by regime">
              {['all', 'duckdb_tool', 'checklist_cot', 'sql_authoring', 'text_only'].map((reg) => (
                <button
                  key={reg}
                  type="button"
                  onClick={() => setRegimeFilter(reg)}
                  aria-pressed={regimeFilter === reg}
                  className={`min-h-9 px-3 py-1.5 rounded-md text-xs font-code border cursor-pointer transition-colors ${
                    regimeFilter === reg
                      ? 'bg-[var(--accent)] text-[var(--accent-ink)] border-[var(--accent)]'
                      : 'bg-[var(--surface)] text-[var(--ink)] border-[var(--line)] hover:border-[var(--accent)]'
                  }`}
                >
                  {reg}
                </button>
              ))}
            </div>
          </div>

          <div className="table-scroll" tabIndex={0} role="region" aria-labelledby="lb-caption">
            <table className="w-full text-left border-collapse text-sm">
              <caption id="lb-caption" className="sr-only">
                Checked-in 49-packet evaluation leaderboard sorted by selected metric
              </caption>
              <thead className="bg-[var(--subtle)] text-xs uppercase tracking-wide text-[var(--muted)] border-b border-[var(--line)]">
                <tr>
                  <th scope="col" className="py-3 px-4">Model</th>
                  <th scope="col" className="py-3 px-3">Regime</th>
                  <th scope="col" className="py-3 px-3">
                    <button
                      type="button"
                      onClick={() => toggleSort('gate1_accuracy')}
                      className="inline-flex items-center gap-1 font-semibold hover:text-[var(--ink)] cursor-pointer"
                    >
                      Gate 1 Acc <ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                    </button>
                  </th>
                  <th scope="col" className="py-3 px-3">
                    <button
                      type="button"
                      onClick={() => toggleSort('gate1_fcar')}
                      className="inline-flex items-center gap-1 font-semibold hover:text-[var(--ink)] cursor-pointer"
                    >
                      FCAR (Lower Better) <ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                    </button>
                  </th>
                  <th scope="col" className="py-3 px-3">Gate 2 Acc</th>
                  <th scope="col" className="py-3 px-3">
                    <button
                      type="button"
                      onClick={() => toggleSort('gate3_pcaob_accuracy')}
                      className="inline-flex items-center gap-1 font-semibold hover:text-[var(--ink)] cursor-pointer"
                    >
                      G3 PCAOB <ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                    </button>
                  </th>
                  <th scope="col" className="py-3 px-3">
                    <button
                      type="button"
                      onClick={() => toggleSort('gate3_conditional_accuracy')}
                      className="inline-flex items-center gap-1 font-semibold hover:text-[var(--ink)] cursor-pointer"
                    >
                      G3 Cond <ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                    </button>
                  </th>
                  <th scope="col" className="py-3 px-3">
                    <button
                      type="button"
                      onClick={() => toggleSort('gate3_conditional_macro_f1')}
                      className="inline-flex items-center gap-1 font-semibold hover:text-[var(--ink)] cursor-pointer"
                    >
                      G3 mF1 <ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                    </button>
                  </th>
                  <th scope="col" className="py-3 px-3">
                    <button
                      type="button"
                      onClick={() => toggleSort('under_escalation_rate')}
                      className="inline-flex items-center gap-1 font-semibold hover:text-[var(--ink)] cursor-pointer"
                    >
                      Under-Esc <ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                    </button>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--line)] font-code text-xs">
                {filteredRuns.map((row) => {
                  const isSel = activeRun?.file === row.file;
                  return (
                    <tr
                      key={row.file}
                      onClick={() => setSelectedRunKey(row.file)}
                      className={`cursor-pointer transition-colors ${
                        isSel ? 'bg-emerald-50/70 dark:bg-emerald-950/40' : 'hover:bg-[var(--subtle)]'
                      }`}
                    >
                      <th scope="row" className="py-2.5 px-4 font-sans font-medium text-sm text-[var(--ink)]">
                        {row.model}
                        {row.blind_note && (
                          <span className="ml-2 text-[11px] font-code px-1.5 py-0.5 rounded bg-[var(--subtle)] border border-[var(--line)] text-[var(--muted)]">
                            blind-session
                          </span>
                        )}
                      </th>
                      <td className="py-2.5 px-3">{row.regime}</td>
                      <td className="py-2.5 px-3">{fmt(row.gate1_accuracy)}</td>
                      <td className={`py-2.5 px-3 font-semibold ${row.gate1_fcar > 0 ? 'text-[var(--bad)]' : 'text-[var(--accent)]'}`}>
                        {fmt(row.gate1_fcar)}
                      </td>
                      <td className="py-2.5 px-3">{fmt(row.gate2_accuracy)}</td>
                      <td className="py-2.5 px-3 font-semibold">{fmt(row.gate3_pcaob_accuracy)}</td>
                      <td className="py-2.5 px-3">{fmt(row.gate3_conditional_accuracy)}</td>
                      <td className="py-2.5 px-3">{fmt(row.gate3_conditional_macro_f1)}</td>
                      <td className={`py-2.5 px-3 ${row.under_escalation_rate > 0 ? 'text-[var(--warn)]' : ''}`}>
                        {fmt(row.under_escalation_rate)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {activeRun && (
            <section aria-live="polite" className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <h3 className="font-bold font-editorial text-lg">
                  Per-Archetype Breakdown: {activeRun.model} ({activeRun.regime})
                </h3>
                {activeRun.blind_note && <span className="text-xs text-[var(--muted)]">{activeRun.blind_note}</span>}
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {Object.entries(activeRun.per_archetype_accuracy).map(([arch, stats]) => (
                  <div key={arch} className="rounded border border-[var(--line)] bg-[var(--subtle)] p-3">
                    <div className="font-code text-xs font-semibold truncate" title={arch}>
                      {arch}
                    </div>
                    <div className="mt-2 flex justify-between text-xs font-code text-[var(--muted)]">
                      <span>G1: <strong className="text-[var(--ink)]">{fmt(stats.gate1_accuracy)}</strong></span>
                      <span>G2: <strong className="text-[var(--ink)]">{fmt(stats.gate2_accuracy)}</strong></span>
                      <span>G3: <strong className="text-[var(--accent)]">{fmt(stats.gate3_accuracy)}</strong></span>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </Tabs.Content>

        {/* TAB 3: WORKPAPERS & CCCER */}
        <Tabs.Content value="workpapers" className="space-y-6 focus:outline-none">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold font-editorial">Generated Audit Workpapers &amp; GAO CCCER Memos</h2>
              <p className="text-sm text-[var(--muted)]">
                Inspect every Layer 1 &amp; Layer 2 JSON artifact produced deterministically by <code className="font-code text-xs">workpapers/generate.py</code> and <code className="font-code text-xs">memos/generate.py</code>.
              </p>
            </div>
            <div>
              <label htmlFor="case-select" className="block text-xs uppercase tracking-wider text-[var(--muted)] mb-1">
                Benchmark Case
              </label>
              <select
                id="case-select"
                value={activeCase?.case_id}
                onChange={(e) => setSelectedCaseId(e.target.value)}
                className="min-h-10 rounded-md border border-[var(--line)] bg-[var(--surface)] px-3 py-1.5 text-sm font-code text-[var(--ink)]"
              >
                {cases.map((c) => (
                  <option key={c.case_id} value={c.case_id}>
                    {c.workpaper.control_id} — {c.case_id}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {activeCase && (
            <div className="space-y-6" aria-live="polite">
              <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="text-xs font-code text-[var(--muted)]">
                      {activeCase.workpaper.control_id} | {activeCase.workpaper.domain} | {activeCase.workpaper.scope_period}
                    </div>
                    <h3 className="text-xl font-bold font-editorial mt-1">{activeCase.workpaper.title}</h3>
                    <p className="mt-2 text-sm text-[var(--muted)]">{activeCase.workpaper.control_objective}</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <span className={`px-2.5 py-1 rounded text-xs font-code ${badgeClass(activeCase.workpaper.ipe_tie_out.ipe_verdict)}`}>
                      {activeCase.workpaper.ipe_tie_out.ipe_verdict}
                    </span>
                    <span className={`px-2.5 py-1 rounded text-xs font-code ${badgeClass(activeCase.workpaper.conclusion.classification)}`}>
                      {activeCase.workpaper.conclusion.classification}
                    </span>
                    <span className={`px-2.5 py-1 rounded text-xs font-code ${badgeClass(activeCase.workpaper.conclusion.pcaob_rating)}`}>
                      PCAOB: {activeCase.workpaper.conclusion.pcaob_rating}
                    </span>
                  </div>
                </div>

                <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-xs font-code">
                  <div className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)]">
                    <div className="text-[var(--muted)]">Expected Count</div>
                    <div className="text-lg font-bold mt-0.5">{activeCase.workpaper.ipe_tie_out.expected_source_count}</div>
                  </div>
                  <div className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)]">
                    <div className="text-[var(--muted)]">Reported IPE Count</div>
                    <div className="text-lg font-bold mt-0.5">
                      {activeCase.workpaper.ipe_tie_out.reported_ipe_count}{' '}
                      <span className="text-xs font-normal text-[var(--muted)]">
                        (var: {activeCase.workpaper.ipe_tie_out.count_variance})
                      </span>
                    </div>
                  </div>
                  <div className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)]">
                    <div className="text-[var(--muted)]">Checksum Match</div>
                    <div className={`text-lg font-bold mt-0.5 ${activeCase.workpaper.ipe_tie_out.checksum_match ? 'text-[var(--accent)]' : 'text-[var(--bad)]'}`}>
                      {String(activeCase.workpaper.ipe_tie_out.checksum_match).toUpperCase()}
                    </div>
                  </div>
                  <div className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)]">
                    <div className="text-[var(--muted)]">Exceptions / Dropped</div>
                    <div className="text-lg font-bold mt-0.5">
                      {activeCase.workpaper.schedules.exception_count} / {activeCase.workpaper.schedules.dropped_record_count}
                    </div>
                  </div>
                </div>

                <div className="mt-5 grid gap-4 lg:grid-cols-2">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wide text-[var(--muted)] mb-1.5">
                      Management Extract ({activeCase.workpaper.extraction_parameters.management_ipe_type})
                    </div>
                    <pre className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)] font-code text-xs overflow-x-auto whitespace-pre-wrap">
                      {activeCase.workpaper.extraction_parameters.management_sql ??
                        activeCase.workpaper.extraction_parameters.management_csv_preview ??
                        'Manual management export'}
                    </pre>
                  </div>
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wide text-[var(--accent)] mb-1.5">
                      Authoritative Audit Query
                    </div>
                    <pre className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)] font-code text-xs overflow-x-auto whitespace-pre-wrap">
                      {activeCase.workpaper.extraction_parameters.authoritative_sql ?? 'Direct DuckDB table verification'}
                    </pre>
                  </div>
                </div>
              </div>

              {activeCase.memo && (
                <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-6 space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-lg font-bold font-editorial">GAO Yellow Book CCCER Deficiency Memo</h4>
                    <span className="font-code text-xs px-2.5 py-1 rounded bg-[var(--subtle)] border border-[var(--line)]">
                      {activeCase.memo.pcaob_as2201_classification.display_label}
                    </span>
                  </div>
                  <dl className="grid gap-4 md:grid-cols-2 text-sm">
                    <div className="p-4 rounded border border-[var(--line)] bg-[var(--subtle)]">
                      <dt className="font-bold text-xs uppercase tracking-wider text-[var(--accent)]">Condition</dt>
                      <dd className="mt-1.5 text-[var(--ink)]">{activeCase.memo.cccer.condition}</dd>
                    </div>
                    <div className="p-4 rounded border border-[var(--line)] bg-[var(--subtle)]">
                      <dt className="font-bold text-xs uppercase tracking-wider text-[var(--accent)]">Criteria</dt>
                      <dd className="mt-1.5 text-[var(--ink)] whitespace-pre-line">{activeCase.memo.cccer.criteria}</dd>
                    </div>
                    <div className="p-4 rounded border border-[var(--line)] bg-[var(--subtle)]">
                      <dt className="font-bold text-xs uppercase tracking-wider text-[var(--accent)]">Cause</dt>
                      <dd className="mt-1.5 text-[var(--ink)]">{activeCase.memo.cccer.cause}</dd>
                    </div>
                    <div className="p-4 rounded border border-[var(--line)] bg-[var(--subtle)]">
                      <dt className="font-bold text-xs uppercase tracking-wider text-[var(--accent)]">Effect</dt>
                      <dd className="mt-1.5 text-[var(--ink)]">{activeCase.memo.cccer.effect}</dd>
                    </div>
                    <div className="p-4 rounded border border-[var(--line)] bg-[var(--subtle)] md:col-span-2">
                      <dt className="font-bold text-xs uppercase tracking-wider text-[var(--accent)]">Recommendation</dt>
                      <dd className="mt-1.5 text-[var(--ink)] whitespace-pre-line">{activeCase.memo.cccer.recommendation}</dd>
                    </div>
                  </dl>

                  {activeCase.memo.compensating_control_check?.applicable && (
                    <div className="p-4 rounded border border-amber-400/60 bg-amber-50/70 dark:bg-amber-950/30 text-sm">
                      <div className="font-semibold flex items-center gap-2 text-[var(--warn)]">
                        <ShieldAlert className="w-4 h-4" aria-hidden="true" />
                        Compensating Control Verdict: {activeCase.memo.compensating_control_check.verdict}
                      </div>
                      <p className="mt-1 text-[var(--ink)]">{activeCase.memo.compensating_control_check.assessment}</p>
                    </div>
                  )}

                  <div>
                    <h5 className="text-xs font-semibold uppercase tracking-wider text-[var(--muted)] mb-2">
                      Three Lines of Defense (3LoD) Accountability
                    </h5>
                    <div className="grid gap-3 md:grid-cols-3">
                      {activeCase.memo.three_lines_of_defense.map((item) => (
                        <div key={item.line_of_defense} className="p-3 rounded border border-[var(--line)] bg-[var(--subtle)] text-xs">
                          <div className="font-semibold text-[var(--ink)]">{item.line_of_defense}</div>
                          <div className="font-code text-[var(--accent)] mt-0.5">{item.designated_owner}</div>
                          <p className="mt-1 text-[var(--muted)]">{item.mandate}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </Tabs.Content>

        {/* TAB 4: CROSSWALKS & OSCAL */}
        <Tabs.Content value="crosswalks" className="space-y-6 focus:outline-none">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold font-editorial">Multi-Framework ITGC Crosswalk &amp; NIST OSCAL 1.1.2</h2>
              <p className="text-sm text-[var(--muted)]">
                Maps automated DuckDB procedures across PCAOB AS 2201, AICPA SOC 2, ISO/IEC 27001:2022, and NIST SP 800-53 Rev. 5.
              </p>
            </div>
            <div className="relative">
              <label htmlFor="cw-search" className="sr-only">Filter controls</label>
              <Search className="w-4 h-4 text-[var(--muted)] absolute left-3 top-3" aria-hidden="true" />
              <input
                id="cw-search"
                type="search"
                value={crosswalkQuery}
                onChange={(e) => setCrosswalkQuery(e.target.value)}
                placeholder="Filter control ID, AICPA SOC 2, ISO..."
                className="min-h-10 pl-9 pr-3 py-1.5 rounded-md border border-[var(--line)] bg-[var(--surface)] text-sm w-72"
              />
            </div>
          </div>

          <div className="table-scroll" tabIndex={0} role="region" aria-labelledby="cw-caption">
            <table className="w-full text-left border-collapse text-xs">
              <caption id="cw-caption" className="sr-only">
                ITGC Control Crosswalk mapping PCAOB AS 2201, AICPA SOC 2, ISO 27001, and NIST SP 800-53
              </caption>
              <thead className="bg-[var(--subtle)] uppercase tracking-wide text-[var(--muted)] border-b border-[var(--line)]">
                <tr>
                  <th scope="col" className="py-3 px-4">Control ID</th>
                  <th scope="col" className="py-3 px-3">Domain</th>
                  <th scope="col" className="py-3 px-3">PCAOB / AICPA SOC 2</th>
                  <th scope="col" className="py-3 px-3">ISO/IEC 27001 &amp; NIST 800-53</th>
                  <th scope="col" className="py-3 px-3">Shared Responsibility</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--line)]">
                {filteredCrosswalks.map((cw) => (
                  <tr key={cw.control_id} className="align-top hover:bg-[var(--subtle)]">
                    <th scope="row" className="py-3 px-4 font-code font-semibold text-[var(--accent)] whitespace-nowrap">
                      {cw.control_id}
                    </th>
                    <td className="py-3 px-3 font-medium">{cw.domain}</td>
                    <td className="py-3 px-3 space-y-1">
                      <div>{cw.pcaob_as2201_ref}</div>
                      <div className="text-[var(--muted)]">{cw.aicpa_soc2_tsc}</div>
                    </td>
                    <td className="py-3 px-3 space-y-1">
                      <div>{cw.iso_27001_2022_annex_a}</div>
                      <div className="text-[var(--muted)]">{cw.nist_sp800_53_rev5}</div>
                    </td>
                    <td className="py-3 px-3 text-[var(--muted)]">{cw.shared_responsibility_owner}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <section aria-labelledby="oscal-heading" className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-6">
            <div className="flex items-center justify-between gap-2 mb-3">
              <h3 id="oscal-heading" className="text-lg font-bold font-editorial flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[var(--accent)]" aria-hidden="true" />
                NIST OSCAL 1.1.2 Assessment Results Export
              </h3>
              <span className="font-code text-xs text-[var(--muted)]">
                {oscalResults[0]?.findings ? `${oscalResults[0].findings.length} machine-readable findings` : 'OSCAL JSON'}
              </span>
            </div>
            <pre className="p-4 rounded border border-[var(--line)] bg-[var(--subtle)] font-code text-xs overflow-auto max-h-96">
              {JSON.stringify(oscal, null, 2)}
            </pre>
          </section>
        </Tabs.Content>
      </div>
    </Tabs.Root>
  );
}
