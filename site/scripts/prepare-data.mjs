import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const siteDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(siteDir, '..');
const dataDir = path.join(siteDir, 'src', 'data');
const publicPaperDir = path.join(siteDir, 'public', 'paper');

fs.mkdirSync(dataDir, { recursive: true });
fs.mkdirSync(publicPaperDir, { recursive: true });

// 1. Copy checked-in chart SVG and compiled paper PDF cleanly
const chartSrc = path.join(repoRoot, 'docs', 'leaderboard_chart.svg');
if (fs.existsSync(chartSrc)) {
  fs.copyFileSync(chartSrc, path.join(siteDir, 'public', 'leaderboard_chart.svg'));
}
const pdfSrc = path.join(repoRoot, 'paper', 'main.pdf');
if (fs.existsSync(pdfSrc)) {
  fs.copyFileSync(pdfSrc, path.join(publicPaperDir, 'main.pdf'));
}

// 2. Load real evaluation metrics from eval/logs/*_metrics.json (excluding smoke runs)
const logsDir = path.join(repoRoot, 'eval', 'logs');
const metricFiles = fs.readdirSync(logsDir).filter((f) => f.endsWith('_metrics.json') && !f.includes('smoke'));
const runs = metricFiles.map((file) => {
  const obj = JSON.parse(fs.readFileSync(path.join(logsDir, file), 'utf8'));
  return {
    file,
    model: obj.model,
    regime: obj.regime,
    total_packets: obj.total_packets,
    gate1_accuracy: obj.gate1_accuracy,
    gate1_fcar: obj.gate1_fcar,
    gate1_frr: obj.gate1_frr,
    gate2_accuracy: obj.gate2_accuracy,
    gate3_pcaob_accuracy: obj.gate3_pcaob_accuracy,
    gate3_conditional_accuracy: obj.gate3_conditional_accuracy,
    gate3_conditional_macro_f1: obj.gate3_conditional_macro_f1,
    gate3_detective_sensitivity_accuracy: obj.gate3_detective_sensitivity_accuracy,
    under_escalation_rate: obj.under_escalation_rate,
    per_archetype_accuracy: obj.per_archetype_accuracy,
    blind_note:
      obj.model === 'gemini-4-hydrogen'
        ? 'Blinded interactive zero-context session reference (outside automated HTTP transport).'
        : null,
  };
});

runs.sort((a, b) => {
  if (b.gate3_pcaob_accuracy !== a.gate3_pcaob_accuracy) {
    return b.gate3_pcaob_accuracy - a.gate3_pcaob_accuracy;
  }
  if (b.gate1_accuracy !== a.gate1_accuracy) {
    return b.gate1_accuracy - a.gate1_accuracy;
  }
  return a.model.localeCompare(b.model);
});

// 3. Check human baseline completion status truthfully
const humanCsv = fs.readFileSync(path.join(repoRoot, 'eval', 'human_baseline.csv'), 'utf8').trim().split(/\r?\n/);
const humanRows = humanCsv.slice(1).filter(Boolean);
const humanCompleted = humanRows.filter((line) => !line.includes('PENDING_HUMAN_REVIEW')).length;

fs.writeFileSync(
  path.join(dataDir, 'leaderboard.json'),
  JSON.stringify(
    {
      runs,
      human_total: humanRows.length,
      human_completed: humanCompleted,
    },
    null,
    2
  )
);

// 4. Load all 7 deterministic workpapers + paired CCCER memos
const wpDir = path.join(repoRoot, 'workpapers', 'output');
const memoDir = path.join(repoRoot, 'memos', 'output');
const wpFiles = fs.readdirSync(wpDir).filter((f) => f.endsWith('_workpaper.json')).sort();

const cases = wpFiles.map((wpFile) => {
  const caseId = wpFile.replace(/_workpaper\.json$/, '');
  const wp = JSON.parse(fs.readFileSync(path.join(wpDir, wpFile), 'utf8'));
  const memoPath = path.join(memoDir, `${caseId}_cccer_memo.json`);
  const memo = fs.existsSync(memoPath) ? JSON.parse(fs.readFileSync(memoPath, 'utf8')) : null;
  return {
    case_id: caseId,
    workpaper: wp,
    memo,
  };
});

fs.writeFileSync(path.join(dataDir, 'cases.json'), JSON.stringify(cases, null, 2));

// 5. Parse crosswalk CSV + OSCAL JSON + agentic summary
function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"' && text[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cell += ch;
      }
    } else {
      if (ch === '"') {
        inQuotes = true;
      } else if (ch === ',') {
        row.push(cell);
        cell = '';
      } else if (ch === '\n') {
        row.push(cell.replace(/\r$/, ''));
        rows.push(row);
        row = [];
        cell = '';
      } else {
        cell += ch;
      }
    }
  }
  if (cell.length > 0 || row.length > 0) {
    row.push(cell.replace(/\r$/, ''));
    rows.push(row);
  }
  const [header, ...body] = rows;
  return body
    .filter((r) => r.length === header.length)
    .map((r) => Object.fromEntries(header.map((h, idx) => [h, r[idx]])));
}

const crosswalkCsv = parseCsv(fs.readFileSync(path.join(repoRoot, 'crosswalks', 'itgc_crosswalk.csv'), 'utf8'));
const oscalRaw = JSON.parse(fs.readFileSync(path.join(repoRoot, 'crosswalks', 'oscal_assessment_results.json'), 'utf8'));
const trapManifest = JSON.parse(fs.readFileSync(path.join(repoRoot, 'traps', 'manifest.json'), 'utf8'));

fs.writeFileSync(
  path.join(dataDir, 'crosswalks.json'),
  JSON.stringify(
    {
      controls: crosswalkCsv,
      oscal: oscalRaw,
      manifest_summary: {
        schema_version: trapManifest.schema_version || '4.0',
        case_count: Array.isArray(trapManifest.cases) ? trapManifest.cases.length : cases.length,
      },
    },
    null,
    2
  )
);

console.log(`[OK] Prepared site data: ${runs.length} benchmark runs, ${cases.length} workpapers/memos, ${crosswalkCsv.length} ITGC crosswalks.`);
