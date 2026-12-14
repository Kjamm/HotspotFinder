"""Stage the Windows checkout on Linux storage without moving user data."""
import hashlib
from pathlib import Path
import shutil
import tempfile


def stage(source: Path, home: Path) -> Path:
    """Use one persistent Linux workspace per Windows checkout, including ZIPs."""
    identity = hashlib.sha256(str(source).encode()).hexdigest()[:16]
    root = home / '.local/share/hotspotfinder/windows' / identity
    root.mkdir(mode=0o700, parents=True, exist_ok=True)

    # Before staging was introduced, existing databases and tool registrations
    # were in the Windows checkout. Keep their original paths and never copy a
    # live SQLite database. Fresh installs create these directories on Linux.
    for name in ('.hotspotfinder', '.engines'):
        link = root / name
        if not link.exists() and not link.is_symlink() and (source / name).is_dir():
            link.symlink_to(source / name, target_is_directory=True)

    # Only mirror app files. Never import .venv, node_modules, Git or user state.
    entries = ['backend', 'scripts', 'examples', 'third_party', 'requirements-runtime.txt']
    if (source / 'frontend/dist/index.html').is_file():
        entries.append('frontend/dist')
    else:
        entries.extend(['frontend/src', 'frontend/package.json', 'frontend/package-lock.json',
                        'frontend/index.html', 'frontend/tsconfig.json', 'frontend/vite.config.ts'])
    for entry in entries:
        src, dest = source / entry, root / entry
        if src.is_dir():
            _sync(src, dest)
        else:
            _copy(src, dest)
    return root


def _copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    content = src.read_bytes()
    if dest.is_file() and dest.read_bytes() == content:
        return
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        new = Path(tmp) / 'file'
        new.write_bytes(content)
        new.replace(dest)


def _sync(src, dest):
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name == '__pycache__' or item.is_symlink():
            continue
        target = dest / item.name
        if item.is_dir():
            _sync(item, target)
        elif item.is_file():
            _copy(item, target)
    # Prune obsolete modules and hashed assets only inside mirrored app trees.
    for old in dest.iterdir():
        if not (src / old.name).exists() and old.name != '__pycache__':
            if old.is_dir() and not old.is_symlink():
                shutil.rmtree(old)
            else:
                old.unlink()
