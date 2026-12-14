import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

from hotspotfinder import app, store

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def launcher(monkeypatch):
    monkeypatch.delenv('WSL_DISTRO_NAME', raising=False)
    monkeypatch.syspath_prepend(str(ROOT / 'scripts'))
    import launch
    monkeypatch.setattr(launch.os, 'chdir', Mock())
    monkeypatch.setattr(launch.os, 'execv', Mock(side_effect=AssertionError('unexpected server start')))
    return launch


def test_missing_ubuntu_packages_only(launcher, monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'linux')
    monkeypatch.setattr(launcher.os, 'geteuid', lambda: 1000)
    monkeypatch.delenv('HOTSPOT_AUTO_INSTALL', raising=False)
    monkeypatch.setattr(launcher.shutil, 'which', lambda name: '/usr/bin/' + name if name in ('apt-get', 'git') else None)
    monkeypatch.setattr(launcher, 'works', lambda command: 'pip' in command)
    run = Mock()
    monkeypatch.setattr(subprocess, 'run', run)
    launcher.install_missing_packages(True, True)
    update, install = [call.args[0] for call in run.call_args_list]
    assert update[:2] == ['sudo', 'apt-get'] and update[-1] == 'update'
    assert set(install[install.index('-y') + 1:]) == {'python3-venv', 'nodejs', 'npm', 'build-essential'}
    assert '--no-remove' in install


@pytest.mark.parametrize('failure', [FileNotFoundError('npm'), subprocess.CalledProcessError(1, 'pip')])
def test_failed_bootstrap_opens_bundled_file(launcher, monkeypatch, failure):
    import browser_open
    opened = Mock(return_value=True)
    monkeypatch.setattr(browser_open, 'open_local', opened)
    monkeypatch.setattr(launcher, 'prepare', Mock(side_effect=failure))
    monkeypatch.setattr(sys, 'argv', ['launch.py'])
    assert launcher.main() == 0
    opened.assert_called_once_with(ROOT / 'HotspotFinder-Demo.html')


def test_windows_wrapper_handles_fallback_when_linux_setup_fails(launcher, monkeypatch):
    import browser_open
    opened = Mock()
    monkeypatch.setattr(browser_open, 'open_local', opened)
    monkeypatch.setattr(launcher, 'prepare', Mock(side_effect=FileNotFoundError('npm')))
    monkeypatch.setattr(sys, 'argv', ['launch.py', '--windows-launcher'])
    assert launcher.main() == 20
    opened.assert_not_called()


def test_prepared_checkout_does_not_download(launcher, tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, 'FRONTEND', tmp_path)
    (tmp_path / 'dist').mkdir()
    (tmp_path / 'dist/index.html').touch()
    monkeypatch.setattr(launcher, 'works', lambda command: True)
    monkeypatch.setattr(subprocess, 'run', Mock(side_effect=AssertionError('unexpected download')))
    launcher.prepare()


def test_offline_snapshot_matches_saved_analysis(client):
    page = (ROOT / 'HotspotFinder-Demo.html').read_text(encoding='utf-8')
    raw = page.split('<script id="snapshot" type="application/json">')[1].split('</script>')[0]
    saved = json.loads(raw)
    demo_id = app.open_demo()['id']
    rows = {r['number']: r for r in app.results(demo_id)['rows'] if r['scores']}
    assert len(saved['rows']) == len(rows) == 53
    assert {r['number'] for r in saved['rows']} == rows.keys()
    assert {p[0] for p in saved['trace']} == {'A', 'B'}
    for item in saved['rows']:
        row = rows[item['number']]
        assert item['values'] == [row['scores'][e]['value'] for e in ('foldx', 'evoef', 'saambe3d')]
        assert item['consensus'] == row['consensus']
    assert store.claim() is None


def test_bundled_ui_skips_node_and_npm_on_first_launch(launcher, monkeypatch):
    import re
    bundle = ROOT / 'frontend/dist'
    assets = re.findall(r'(?:src|href)="/(assets/[^"]+)"', (bundle / 'index.html').read_text())
    assert assets and all((bundle / name).is_file() for name in assets)
    monkeypatch.setattr(launcher, 'works', lambda _: False)
    apt, run = Mock(), Mock()
    monkeypatch.setattr(launcher, 'install_missing_packages', apt)
    monkeypatch.setattr(launcher, 'build_frontend', Mock(side_effect=AssertionError('UI build')))
    monkeypatch.setattr(subprocess, 'run', run)
    launcher.prepare()
    apt.assert_called_once_with(False, True)
    assert run.call_args.args[0][-1] == 'requirements-runtime.txt'


def test_windows_runtime_refresh_preserves_state_and_excludes_host_dependencies(launcher, tmp_path):
    from windows_runtime import stage

    source, home = tmp_path / 'Windows Desktop', tmp_path / 'Ubuntu'
    def write(path, text='original'):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    for file in ('requirements-runtime.txt', 'backend/app.py', 'scripts/run.py', 'examples/demo',
                 'third_party/sources.json', 'frontend/dist/index.html', 'frontend/dist/assets/old.js',
                 'frontend/node_modules/bad', '.venv/bad', '.git/config', 'backend/__pycache__/bad'):
        write(source / file)
    first = stage(source, home)
    assert home in first.parents
    for file in ('frontend/node_modules', '.venv', '.git', 'backend/__pycache__'):
        assert not (first / file).exists()
    persistent = ['.venv/bin/python', '.hotspotfinder/state.sqlite',
                  '.hotspotfinder/installations/example', '.engines/local']
    for file in persistent:
        write(first / file)
    (source / 'frontend/dist/assets/old.js').unlink()
    write(source / 'frontend/dist/assets/new.js')
    write(source / 'frontend/dist/index.html', 'new')
    write(source / 'backend/app.py', 'new')
    assert stage(source, home) == first
    assert not (first / 'frontend/dist/assets/old.js').exists()
    assert (first / 'frontend/dist/assets/new.js').is_file()
    assert (first / 'frontend/dist/index.html').read_text() == 'new'
    assert (first / 'backend/app.py').read_text() == 'new'
    assert all((first / file).read_text() == 'original' for file in persistent)


def test_windows_runtime_reuses_existing_windows_data(launcher, tmp_path):
    from windows_runtime import stage
    source = tmp_path / 'checkout'
    for folder in ['.hotspotfinder', '.engines', 'backend', 'scripts', 'third_party',
                   'examples', 'frontend/dist']:
        (source / folder).mkdir(parents=True)
    (source / 'requirements-runtime.txt').touch()
    (source / 'frontend/dist/index.html').touch()
    local = stage(source, tmp_path / 'home')
    for folder in ['.hotspotfinder', '.engines']:
        assert (local / folder).samefile(source / folder)
