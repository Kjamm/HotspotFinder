#!/usr/bin/env python3
"""Bootstrap the local application, with a dependency-free saved demo as fallback."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / '.venv/bin/python'
FRONTEND = ROOT / 'frontend'
DEMO = ROOT / 'HotspotFinder-Demo.html'


def works(command):
    try:
        return subprocess.run(command, capture_output=True).returncode == 0
    except OSError:
        return False


def install_missing_packages(build_ui, need_python):
    if not sys.platform.startswith('linux') or not shutil.which('apt-get'):
        return
    missing = []
    if need_python and not works([sys.executable, '-c', 'import venv, ensurepip']):
        missing.append('python3-venv')
    if build_ui:
        if not shutil.which('node'):
            missing.append('nodejs')
        npm = shutil.which('npm')
        if not npm or (os.environ.get('WSL_DISTRO_NAME') and npm.startswith('/mnt/')):
            missing.append('npm')
    if os.environ.get('HOTSPOT_AUTO_INSTALL') != '0':
        if not shutil.which('git'):
            missing.append('git')
        if not (shutil.which('g++') or shutil.which('clang++')):
            missing.append('build-essential')
    if not missing:
        return
    print('필요한 Ubuntu 패키지를 설치합니다. sudo 암호가 필요할 수 있습니다.', *missing, flush=True)
    apt = ([] if os.geteuid() == 0 else ['sudo']) + [
        'apt-get', '-o', 'Acquire::Retries=0', '-o', 'Acquire::http::Timeout=10',
        '-o', 'Acquire::https::Timeout=10',
    ]
    try:
        subprocess.run([*apt, 'update'], check=True)
        subprocess.run([*apt, 'install', '--no-remove', '-y', *missing], check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        # Previously prepared app files can still be usable without Git or a compiler.
        print('시스템 패키지 설치를 완료하지 못했습니다.', error, flush=True)


def build_frontend():
    env = dict(os.environ, npm_config_fetch_retries='1', npm_config_fetch_timeout='30000')
    # Older Ubuntu releases may ship a Node version below Vite's minimum.
    supported = ['node', '-e', 'const v=+process.versions.node.split(".")[0];process.exit(v===18||v===20||v>=22?0:1)']
    if not works(supported):
        runtime = ROOT / '.hotspotfinder' / 'node'
        binary = runtime / 'node_modules/.bin'
        if not works([str(binary / 'node'), *supported[1:]]):
            subprocess.run(['npm', 'install', '--prefix', str(runtime), '--no-save',
                            '--no-package-lock', 'node@22'], check=True, env=env)
        env['PATH'] = str(binary) + os.pathsep + env.get('PATH', '')
    subprocess.run(['npm', 'ci', '--no-audit', '--no-fund'], cwd=FRONTEND, env=env, check=True)
    subprocess.run(['npm', 'run', 'build'], cwd=FRONTEND, env=env, check=True)


def prepare():
    build_ui = not (FRONTEND / 'dist/index.html').is_file()
    need_python = not works([str(PYTHON), '-c', 'import fastapi, uvicorn, Bio, numpy, multipart'])
    if need_python or build_ui:
        install_missing_packages(build_ui, need_python)
    if need_python:
        print('앱 실행 환경을 준비하고 있습니다.', flush=True)
        if not works([str(PYTHON), '-m', 'pip', '--version']):
            subprocess.run([sys.executable, '-m', 'venv', str(ROOT / '.venv')], check=True)
        subprocess.run([str(PYTHON), '-m', 'pip', 'install', '--retries', '1', '--timeout', '15',
                        '-r', 'requirements-runtime.txt'], check=True)
    if build_ui:
        build_frontend()


def offline_demo():
    from browser_open import open_local
    print('저장된 1JDH 시연을 엽니다. 직접 열려면 아래 파일을 더블클릭하세요.', DEMO, sep='\n', flush=True)
    if not open_local(DEMO):
        return 1
    return 0


def main():
    os.chdir(ROOT)
    if '--demo' in sys.argv or sys.platform == 'win32':
        return offline_demo()
    try:
        if ('--windows-launcher' in sys.argv and '--staged' not in sys.argv
                and os.environ.get('WSL_DISTRO_NAME')):
            from windows_runtime import stage
            local = stage(ROOT, Path.home())
            print('Ubuntu workspace:', local, flush=True)
            os.execv(sys.executable, [sys.executable, str(local / 'scripts/launch.py'),
                                      '--staged', *sys.argv[1:]])
        prepare()
    except (OSError, subprocess.CalledProcessError) as error:
        print('앱 준비 실패', error, flush=True)
        if '--windows-launcher' in sys.argv:
            # The parent CMD can open the HTML even if WSL interop is unavailable.
            return 20
        return offline_demo()
    os.execv(str(PYTHON), [str(PYTHON), str(ROOT / 'scripts/run.py'), '--open'])


if __name__ == '__main__':
    sys.exit(main())
