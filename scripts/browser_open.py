"""Open the fixed local app URL or the bundled demo in the host browser."""
import os
from pathlib import Path
import shutil
import subprocess
import webbrowser


def open_local(target):
    if os.environ.get('WSL_DISTRO_NAME') or os.environ.get('WSL_INTEROP'):
        try:
            if shutil.which('wslview'):
                if subprocess.run(['wslview', str(target)]).returncode == 0:
                    return True
            if shutil.which('rundll32.exe'):
                windows_target = (subprocess.check_output(['wslpath', '-w', str(target)], text=True).strip()
                                  if isinstance(target, Path) else target)
                subprocess.Popen(['rundll32.exe', 'url.dll,FileProtocolHandler', windows_target])
                return True
        except (OSError, subprocess.CalledProcessError):
            pass
    return webbrowser.open(target.as_uri() if isinstance(target, Path) else target)
