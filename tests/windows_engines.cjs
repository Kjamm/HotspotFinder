const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { setTimeout: wait } = require('node:timers/promises');

const engines = ['evoef', 'saambe3d'];
const attempt = process.argv[2];
const snapshot = path.join(process.env.RUNNER_TEMP, 'hotspot-engine-jobs.json');

async function get(resource) {
  const response = await fetch('http://127.0.0.1:8765/api/' + resource, {
    signal: AbortSignal.timeout(30000),
  });
  assert.ok(response.ok, resource + ' returned ' + response.status);
  return response.json();
}

async function main() {
  // Observe the jobs created by normal app startup. Never trigger an install or validation here.
  const deadline = Date.now() + 20 * 60 * 1000;
  let jobs, lastStatus;
  while (true) {
    jobs = (await get('jobs')).filter(j => engines.includes(j.engine) &&
      (j.payload.install || j.payload.validation));
    const status = jobs.map(j =>
      [j.engine, j.payload.install ? 'install' : 'validation', j.status].join(' ')
    ).join(', ');
    if (status !== lastStatus) console.log(attempt, status);
    lastStatus = status;
    if (attempt === 'restart' || Date.now() >= deadline ||
        jobs.every(j => !['queued', 'running'].includes(j.status))) break;
    await wait(3000);
  }

  for (const job of jobs.filter(j => j.status !== 'succeeded')) {
    const log = await get('jobs/' + job.id + '/logs');
    console.error(job.engine, job.status, job.error);
    for (const line of log.text.split(/\r?\n/).slice(-24)) console.error('  | ' + line);
  }
  const configs = await get('engines');
  const ids = {};
  for (const name of engines) {
    const own = jobs.filter(j => j.engine === name);
    const install = own.find(j => j.payload.install);
    const check = own.find(j => j.payload.validation);
    const config = configs.find(c => c.id === name);
    assert.equal(install?.payload.startup, true, name + ' missing startup install');
    assert.equal(install.status, 'succeeded', name + ' installation');
    assert.equal(check?.status, 'succeeded', name + ' functional validation');
    assert.equal(own.length, 2, name + ' unexpected extra jobs');
    assert.deepEqual(install.result.validation_jobs, [check.id]);
    assert.equal(config.status, 'ready');
    assert.equal(config.validation.kind, 'functional_smoke_test');
    assert.equal(config.validation.job_id, check.id);
    ids[name] = [install.id, check.id];
    console.log(name, 'ready after', Math.round(check.updated - install.created), 'seconds from queueing');
  }
  if (attempt === 'first') {
    fs.writeFileSync(snapshot, JSON.stringify(ids));
  } else {
    assert.equal(attempt, 'restart');
    assert.deepEqual(ids, JSON.parse(fs.readFileSync(snapshot, 'utf8')));
    console.log('Restart reused both installations and validations.');
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
