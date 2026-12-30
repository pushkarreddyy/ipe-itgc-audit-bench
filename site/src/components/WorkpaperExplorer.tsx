import React, { useMemo, useState } from 'react';
import casesData from '../data/cases.json';

interface CaseBundle {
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
    three_lines_of_defense: Array<{
      line_of_defense: string;
      designated_owner: string;
      mandate: string;
    }>;
  } | null;
}

export default function WorkpaperExplorer() {
  const cases = casesData as CaseBundle[];
  const [selectedId, setSelectedId] = useState<string>(cases[0]?.case_id ?? '');

  const current = useMemo(
    () => cases.find((c) => c.case_id === selectedId) ?? cases[0],
    [cases, selectedId]
  );

  if (!current) return null;
  const { workpaper: wp, memo } = current;

  return (
    <div className="not-content">
      <div className="sl-workbench-controls">
        <div className="sl-field">
          <label htmlFor="wp-case-select">Select Audit Case / Planted Trap ({cases.length} total)</label>
          <select
            id="wp-case-select"
            value={current.case_id}
            onChange={(e) => setSelectedId(e.target.value)}
          >
            {cases.map((c) => (
              <option key={c.case_id} value={c.case_id}>
                {c.workpaper.control_id} · {c.workpaper.title}
              </option>
            ))}
          </select>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <span
            className="sl-pill"
            data-tone={wp.ipe_tie_out.ipe_verdict === 'VALID_IPE' ? 'ok' : 'bad'}
          >
            {wp.ipe_tie_out.ipe_verdict}
          </span>
          <span
            className="sl-pill"
            data-tone={wp.conclusion.pcaob_rating === 'NO_DEFICIENCY' ? 'ok' : 'warn'}
          >
            {wp.conclusion.pcaob_rating}
          </span>
        </div>
      </div>

      <div className="sl-panel">
        <h3 style={{ marginTop: 0 }}>
          {wp.control_id}: {wp.title} ({wp.scope_period})
        </h3>
        <p style={{ fontSize: '0.9rem' }}>{wp.control_objective}</p>
        <p style={{ fontSize: '0.85rem' }}>
          <strong>DuckDB Tie-Out:</strong> Expected <code>{wp.ipe_tie_out.expected_source_count}</code> rows vs.
          Reported <code>{wp.ipe_tie_out.reported_ipe_count}</code> (variance{' '}
          <code>{wp.ipe_tie_out.count_variance}</code>) · Checksum match:{' '}
          <code>{String(wp.ipe_tie_out.checksum_match)}</code> · Dropped records:{' '}
          <code>{wp.schedules.dropped_record_count}</code> · Exceptions:{' '}
          <code>{wp.schedules.exception_count}</code>
        </p>
        <p style={{ fontSize: '0.85rem' }}>
          <strong>Source Grade:</strong> {wp.ipe_tie_out.source_reliability_grade}
          <br />
          <strong>Conclusion ({wp.conclusion.three_lod_owner}):</strong> {wp.conclusion.rationale}
        </p>
      </div>

      <div className="sl-sql-grid">
        <div className="sl-panel" style={{ margin: 0 }}>
          <h4 style={{ marginTop: 0 }}>Management IPE Extraction ({wp.extraction_parameters.management_ipe_type})</h4>
          <p style={{ fontSize: '0.8rem' }}>{wp.extraction_parameters.summary}</p>
          <pre>
            <code>
              {wp.extraction_parameters.management_sql ??
                wp.extraction_parameters.management_csv_preview ??
                'Manual screenshot / CSV export without SQL query'}
            </code>
          </pre>
        </div>

        <div className="sl-panel" style={{ margin: 0 }}>
          <h4 style={{ marginTop: 0 }}>Authoritative DuckDB Procedure</h4>
          <p style={{ fontSize: '0.8rem' }}>
            Queries identical: <code>{String(wp.extraction_parameters.queries_identical)}</code> · Root cause:{' '}
            <code>{wp.extraction_parameters.root_cause_code}</code>
          </p>
          <pre>
            <code>{wp.extraction_parameters.authoritative_sql ?? '—'}</code>
          </pre>
        </div>
      </div>

      {memo ? (
        <div className="sl-panel">
          <h3 style={{ marginTop: 0 }}>
            GAO Yellow Book CCCER Memo — {memo.pcaob_as2201_classification.display_label}
          </h3>
          <div className="sl-table-region" role="region" aria-label="CCCER Memo Elements" tabIndex={0}>
            <table className="sl-data-table">
              <thead>
                <tr>
                  <th scope="col" style={{ width: '160px' }}>Element</th>
                  <th scope="col">Verified Finding Narrative</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">Condition</th>
                  <td>{memo.cccer.condition}</td>
                </tr>
                <tr>
                  <th scope="row">Criteria</th>
                  <td style={{ whiteSpace: 'pre-line' }}>{memo.cccer.criteria}</td>
                </tr>
                <tr>
                  <th scope="row">Cause</th>
                  <td>{memo.cccer.cause}</td>
                </tr>
                <tr>
                  <th scope="row">Effect</th>
                  <td>{memo.cccer.effect}</td>
                </tr>
                <tr>
                  <th scope="row">Recommendation</th>
                  <td>{memo.cccer.recommendation}</td>
                </tr>
              </tbody>
            </table>
          </div>

          {memo.three_lines_of_defense?.length ? (
            <div style={{ marginTop: '1rem' }}>
              <h4>Three Lines of Defense (3LoD) Ownership</h4>
              <div className="sl-table-region" role="region" aria-label="Three Lines of Defense" tabIndex={0}>
                <table className="sl-data-table">
                  <thead>
                    <tr>
                      <th scope="col">Line</th>
                      <th scope="col">Owner</th>
                      <th scope="col">Mandate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {memo.three_lines_of_defense.map((row) => (
                      <tr key={row.line_of_defense}>
                        <th scope="row">{row.line_of_defense}</th>
                        <td>{row.designated_owner}</td>
                        <td>{row.mandate}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
