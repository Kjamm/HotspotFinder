from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from hotspotfinder import app, store


@pytest.fixture
def startup(tmp_path, monkeypatch):
    monkeypatch.setattr(store, 'DATA', tmp_path)
    monkeypatch.delenv('HOTSPOT_NO_WORKER', raising=False)
    monkeypatch.delenv('HOTSPOT_AUTO_INSTALL', raising=False)
    # Exercise the actual API lifespan without downloading engines in tests.
    monkeypatch.setattr(app.subprocess, 'Popen', Mock())

    def launch():
        with TestClient(app.app, headers={'X-Hotspot-Client': 'local-ui'}) as client:
            assert client.get('/api/health').is_success
            return client.get('/api/jobs').json()
    return launch


def test_first_launch_queues_once_and_preserves_demo(startup):
    jobs = startup()
    assert len(jobs) == 2
    assert {j['engine'] for j in jobs} == {'evoef', 'saambe3d'}
    assert all(j['payload']['install'] and j['status'] == 'queued' for j in jobs)
    assert startup() == jobs
    demo = app.open_demo()
    assert len(app.results(demo['id'])['jobs']) == 107
    assert startup() == jobs
    assert store.claim()['engine'] == 'evoef'
    # A validation queued after the two installs can run before SAAMBE-3D.
    check = store.enqueue(demo['id'], 'evoef', {'validation': True}, 'check')
    assert store.claim()['id'] == check
    assert store.claim()['engine'] == 'saambe3d'


def test_startup_respects_saved_settings_and_opt_out(startup, monkeypatch):
    monkeypatch.setenv('HOTSPOT_AUTO_INSTALL', '0')
    assert startup() == []
    manual = {'id': 'evoef', 'status': 'needs_validation', 'executable': '/custom/evoef'}
    store.save('engine', 'evoef', manual)
    monkeypatch.delenv('HOTSPOT_AUTO_INSTALL')
    assert [j['engine'] for j in startup()] == ['saambe3d']
    assert store.get('engine', 'evoef') == manual


def test_failed_or_user_cancelled_setup_waits_for_manual_retry(startup):
    first, second = startup()
    store.cancel_job(first['id'])
    store.update_job(second['id'], status='failed', error='offline')
    assert len(startup()) == 2
    assert store.claim() is None
    assert app.retry(second['id'])['jobs'] == [store.claim()['id']]


def test_interrupted_startup_install_can_restart(startup):
    startup()
    current = store.claim()
    store.update_job(current['id'], status='cancelled')
    jobs = startup()
    assert len(jobs) == 3
    assert {j['engine'] for j in jobs if j['status'] == 'queued'} == {'evoef', 'saambe3d'}
