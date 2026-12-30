import React, { useMemo, useState } from 'react';
import crosswalkData from '../data/crosswalks.json';

interface CrosswalkRow {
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

export default function CrosswalkExplorer() {
  const rows = crosswalkData.controls as CrosswalkRow[];
  const [query, setQuery] = useState<string>('');

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter((r) => Object.values(r).some((v) => String(v).toLowerCase().includes(q)));
  }, [rows, query]);

  const oscalRoot = (crosswalkData.oscal as {
    'assessment-results'?: {
      results?: Array<{ title?: string; description?: string; findings?: Array<{ title?: string }> }>;
    };
  })['assessment-results']?.results ?? [];

  return (
    <div className="not-content">
      <div className="sl-workbench-controls">
        <div className="sl-field" style={{ flex: '1 1 260px' }}>
          <label htmlFor="cw-search-input">Search ITGC Control, Framework Reference, or 3LoD Owner</label>
          <input
            id="cw-search-input"
            type="search"
            placeholder="e.g. AC-2, SOC 2 CC6, PCAOB AS 2201, SoD..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div style={{ fontSize: '0.85rem' }}>
          Showing <strong>{filtered.length}</strong> of {rows.length} mapped ITGC controls
        </div>
      </div>

      <div className="sl-table-region" role="region" aria-label="ITGC Compliance Crosswalk" tabIndex={0}>
        <table className="sl-data-table">
          <caption>Crosswalk linking automated DuckDB procedures across PCAOB, SOC 2, ISO 27001, and NIST 800-53.</caption>
          <thead>
            <tr>
              <th scope="col">Control</th>
              <th scope="col">Domain</th>
              <th scope="col">PCAOB AS 2201</th>
              <th scope="col">AICPA SOC 2</th>
              <th scope="col">ISO/IEC 27001:2022</th>
              <th scope="col">NIST SP 800-53r5</th>
              <th scope="col">Shared Responsibility Owner</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((row) => (
              <tr key={row.control_id}>
                <th scope="row">
                  <code>{row.control_id}</code>
                </th>
                <td>{row.domain}</td>
                <td>{row.pcaob_as2201_ref}</td>
                <td>{row.aicpa_soc2_tsc}</td>
                <td>{row.iso_27001_2022_annex_a}</td>
                <td>{row.nist_sp800_53_rev5}</td>
                <td>{row.shared_responsibility_owner}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="sl-panel">
        <h3 style={{ marginTop: 0 }}>NIST OSCAL Assessment Results Artifact</h3>
        <p style={{ fontSize: '0.85rem' }}>
          Source: <code>crosswalks/oscal_assessment_results.json</code> ({oscalRoot.length} assessment result set)
        </p>
        {oscalRoot.map((res, idx) => (
          <div key={idx} style={{ marginTop: '0.5rem' }}>
            <strong>{res.title ?? `Assessment Run ${idx + 1}`}</strong>
            {res.description ? <p style={{ fontSize: '0.85rem', margin: '0.25rem 0' }}>{res.description}</p> : null}
            {Array.isArray(res.findings) ? (
              <p style={{ fontSize: '0.8rem', opacity: 0.85 }}>
                Recorded findings: <code>{res.findings.length}</code>
              </p>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  );
}
