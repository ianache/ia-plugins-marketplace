import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { scanRuns } from './plan.js';

test('Architecture Design CLI generated run is discoverable', async () => {
  assert.ok(process.env.MOD_WORKSPACE, 'MOD_WORKSPACE is required');
  const root = process.env.MOD_WORKSPACE;
  const adapter = {
    list: async p => (await fs.readdir(path.join(root,p), {withFileTypes:true})).map(e => ({name:e.name,kind:e.isDirectory()?'dir':'file'})),
    read: p => fs.readFile(path.join(root,p),'utf8'),
    stat: p => fs.stat(path.join(root,p)),
  };
  const result = await scanRuns(adapter);
  assert.deepEqual(result.diagnostics, []);
  assert.equal(result.runs.length, 1);
  assert.equal(result.runs[0].key, 'architecture-design/MOD-E2E');
  assert.equal(result.runs[0].status, 'IN_PROGRESS');
  assert.ok(result.runs[0].tasks.length > 0);
  assert.ok(result.runs[0].gates.some(g => g.id === 'G0' && g.status === 'PENDING'));
});
