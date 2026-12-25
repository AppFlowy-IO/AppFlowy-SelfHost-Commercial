'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const waitForCloudRelease = require('./wait-for-cloud-release.cjs');

const payload = {
  source: 'cloud', source_repository: 'AppFlowy-IO/AppFlowy-Docker-CI', tag: '0.23.1',
  source_url: 'https://github.com/AppFlowy-IO/AppFlowy-Docker-CI/actions/runs/123',
};
const published = {
  id: 123, path: '.github/workflows/self_host_cloud_docker.yml', head_branch: 'main',
  event: 'workflow_dispatch', display_title: 'Build Self-Hosted 0.23.1 - Push ☁️🔐🤖🔍🔌📜💾 latest',
  status: 'completed', conclusion: 'success',
};

function fixture(...runs) {
  const calls = [];
  const request = async (url, options) => {
    calls.push([url, options]);
    const result = runs.length > 1 ? runs.shift() : runs[0];
    if (result instanceof Error) throw result;
    if (typeof result === 'number') return new Response(null, { status: result });
    return Response.json(result);
  };
  const wait = (event = payload) => waitForCloudRelease({
    request, payload: event, core: { info() {} }, delay: async () => {},
  });
  return { calls, wait };
}

test('waits only for the exact publishing run, including when latest was not requested', async () => {
  const run = { ...published, display_title: 'Build Self-Hosted 0.23.1 - Push ☁️' };
  const f = fixture({ ...run, status: 'in_progress', conclusion: null }, run);
  await f.wait();
  assert.equal(f.calls.length, 2);
  for (const [url, options] of f.calls) {
    assert.equal(url, 'https://api.github.com/repos/AppFlowy-IO/AppFlowy-Docker-CI/actions/runs/123');
    assert.equal(new Headers(options.headers).has('authorization'), false);
    assert.equal(options.redirect, 'error');
  }
});

test('retries transient failures and never treats an unavailable run as success', async () => {
  const transient = fixture(new Error('connection reset'), 502, published);
  await transient.wait();
  assert.equal(transient.calls.length, 3);
  for (const status of [401, 403, 404, 429, 503]) {
    const f = fixture(status);
    await assert.rejects(f.wait(), new RegExp(`HTTP ${status}`));
    assert.equal(f.calls.length, status === 503 ? 4 : 1);
  }
});

test('rejects a different version, workflow, test build or run even when it succeeded', async () => {
  for (const override of [
    { display_title: 'Build Self-Hosted 0.23.10 - Push ☁️ latest' },
    { display_title: 'Build Self-Hosted 0.23.1 - Push ☁️ (test only)' },
    { path: '.github/workflows/admin_frontend_docker.yml' }, { id: 124 }, { head_branch: 'other' },
  ]) {
    await assert.rejects(fixture({ ...published, ...override }).wait(), /does not match/);
  }
});

test('a missing or unrelated publisher cannot trigger an API request', async () => {
  const f = fixture(published);
  for (const override of [
    { source_url: '' }, { source_url: 'https://github.com/other/repo/actions/runs/123' },
    { source_repository: 'other/repo' }, { tag: '0.23.1_test' },
  ]) {
    await assert.rejects(f.wait({ ...payload, ...override }), /Expected a Cloud release/);
  }
  assert.equal(f.calls.length, 0);
});

test('unsuccessful and unfinished runs cannot open an image update', async () => {
  for (const conclusion of ['cancelled', 'failure', 'timed_out', 'skipped', null]) {
    const f = fixture({ ...published, conclusion });
    await assert.rejects(f.wait(), /Docker CI finished/);
    assert.equal(f.calls.length, 1);
  }
  const f = fixture({ ...published, status: 'in_progress', conclusion: null });
  await assert.rejects(f.wait(), /Timed out/);
  assert.equal(f.calls.length, 31);
});
