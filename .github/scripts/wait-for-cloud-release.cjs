'use strict';

const { setTimeout: sleep } = require('node:timers/promises');
const RUN_URL = /^https:\/\/github\.com\/AppFlowy-IO\/AppFlowy-Docker-CI\/actions\/runs\/([1-9]\d*)$/;

// The publisher sends its own run URL. A later build, even for the same tag,
// cannot certify the manifests from this notification.
module.exports = async function waitForCloudRelease({ core, payload, delay = sleep, request = fetch }) {
  const { source, source_repository: publisher, source_url: url, tag } = payload;
  const owner = 'AppFlowy-IO';
  const repo = 'AppFlowy-Docker-CI';
  const runId = Number(RUN_URL.exec(url)?.[1]);
  if (source !== 'cloud' || publisher !== `${owner}/${repo}` || !Number.isSafeInteger(runId) ||
      typeof tag !== 'string' || !tag || tag.endsWith('_test')) {
    throw new Error('Expected a Cloud release tag and the publishing Docker CI run URL.');
  }

  // This run is public. Keep the credential for cross-repository writes out of verification.
  const endpoint = `https://api.github.com/repos/${owner}/${repo}/actions/runs/${runId}`;
  let retries = 3;
  // Check immediately, then every ten seconds for up to five minutes.
  for (let poll = 0; poll <= 30; poll++) {
    if (poll) await delay(10000);
    let response;
    try {
      response = await request(endpoint, {
        headers: { Accept: 'application/vnd.github+json' },
        redirect: 'error', signal: AbortSignal.timeout(30000),
      });
    } catch (error) {
      if (retries === 0) throw error;
      retries--;
      continue;
    }
    if (!response.ok) {
      if (response.status >= 500 && retries > 0) {
        retries--;
        continue;
      }
      throw new Error(`Cannot verify Docker CI run ${runId} (HTTP ${response.status}). See ${url}`);
    }
    const run = await response.json();
    // self_host_cloud_docker.yml puts the input tag in the run name, including
    // for test builds that would publish only a suffixed tag.
    if (run.id !== runId || run.path !== '.github/workflows/self_host_cloud_docker.yml' ||
        run.event !== 'workflow_dispatch' || run.head_branch !== 'main' ||
        !run.display_title.startsWith(`Build Self-Hosted ${tag} - Push `) ||
        run.display_title.includes('(test only)')) {
      throw new Error(`Docker CI run ${runId} does not match the Cloud release for ${tag}.`);
    }
    core.info(`Cloud ${tag} at ${url}: ${run.conclusion || run.status}`);
    if (run.status !== 'completed') continue;
    if (run.conclusion !== 'success') {
      throw new Error(`Docker CI finished with ${run.conclusion}. See ${url}`);
    }
    return;
  }
  throw new Error(`Timed out waiting for the Cloud release. See ${url}`);
};
