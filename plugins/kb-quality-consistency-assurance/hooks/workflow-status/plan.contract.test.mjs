import test from 'node:test';
import assert from 'node:assert/strict';
import { scanRuns, durationSeconds } from './plan.js';

const dir = '.iap_kbm/demo/runs/R1';
function fixture(overrides = {}) {
  const files = {
    'run.yaml': 'schema_version: 1.0.0\nrun_id: R1\nplugin: demo\nplugin_version: 1.0.0\npathmap_version: 1.0.0\nworkspace_root: /tmp\ncreated_at: 2026-12-13T00:00:00Z\nstatus: DONE\nmeta: {}',
    'plan.yaml': 'schema_version: 1.0.0\nrun_id: R1\ntasks:\n- id: T1\n  gate: G0\ngates:\n- id: G0',
    'ledger.yaml': 'schema_version: 1.0.0\ntasks:\n  T1:\n    status: DONE',
    'gates.yaml': 'G0:\n  status: APPROVED',
    ...overrides,
  };
  return {
    list: async p => [{ kind: 'dir', name: p === '.iap_kbm' ? 'demo' : 'R1' }],
    read: async p => {
      const name = p.slice(dir.length + 1);
      if (files[name] == null) throw new Error('missing file');
      return files[name];
    },
    stat: async () => ({ mtimeMs: 1 }),
  };
}
test('canonical DONE run is visible without optional usage', async () => {
  const result = await scanRuns(fixture());
  assert.equal(result.runs.length, 1);
  assert.equal(result.runs[0].status, 'DONE');
  assert.equal(result.runs[0].tasks[0].tokensUsed, null);
  assert.deepEqual(result.diagnostics, []);
});
test('gate mapping instead of list produces visible diagnostic', async () => {
  const result = await scanRuns(fixture({'plan.yaml': 'schema_version: 1.0.0\nrun_id: R1\ntasks: []\ngates:\n  G0: {}'}));
  assert.equal(result.runs.length, 0);
  assert.equal(result.diagnostics[0].file, 'plan.yaml');
});
test('missing required gates file is not silently ignored', async () => {
  const result = await scanRuns(fixture({'gates.yaml': null}));
  assert.equal(result.runs.length, 0);
  assert.equal(result.diagnostics[0].file, 'gates.yaml');
});
test('review duration remains observable', () => {
  assert.equal(durationSeconds({firstStartedAt: '2026-12-13T00:00:00Z', status: 'IN_REVIEW'}, Date.parse('2026-12-13T00:01:00Z')), 60);
});

test('active state or approval journal prevents displaying mixed state', async () => {
  for (const name of ['.state-journal.json', '.approval-intent.json']) {
    const fs = fixture();
    const list = fs.list;
    fs.list = async p => p === dir ? [{name, kind:'file'}] : list(p);
    const result = await scanRuns(fs);
    assert.equal(result.runs.length, 0);
    assert.match(result.diagnostics[0].message, /transaccional/);
  }
});
test('changing operational records are rejected after bounded retries', async () => {
  const fs = fixture();
  const read = fs.read;
  let revision = 0;
  fs.read = async p => {
    const value = await read(p);
    return p.endsWith('/plan.yaml') ? value + '\\nrevision: ' + (++revision) : value;
  };
  const result = await scanRuns(fs);
  assert.equal(result.runs.length, 0);
  assert.match(result.diagnostics[0].message, /transaccional/);
});
