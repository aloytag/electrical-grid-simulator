"""Tests for the thin EGS launcher (fast splash screen).

The `egs` entry point must show the splash screen before importing the heavy
application modules. The launcher module itself therefore has to stay light.

Run with the development venv:

    /home/usuario/.venv-main/bin/python tests/test_egs_launcher.py
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')

# The launcher must not pull the heavy modules at import time:
LIGHT_PROBE = (
    "import sys;"
    f"sys.path.insert(0, {SRC!r});"
    "import egs_launcher;"
    "heavy = [m for m in ('pandapower', 'Electrical_Grid_Simulator',"
    " 'lib.electricalGraph', 'ui.dialogs') if m in sys.modules];"
    "print('HEAVY:', heavy)"
)


def test_launcher_module_is_light():
    """Importing the launcher must not import the heavy modules."""
    result = subprocess.run([sys.executable, '-c', LIGHT_PROBE],
                            capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stderr
    heavy_line = [line for line in result.stdout.splitlines()
                  if line.startswith('HEAVY:')][-1]
    assert heavy_line == 'HEAVY: []', (
        'heavy modules imported by the launcher: ' + heavy_line)


def test_full_boot_smoke():
    """The launcher must boot the full application and enter the event loop.

    The subprocess is killed after a grace period via subprocess's own
    timeout (portable: no external 'timeout' binary). Staying alive means
    the application reached the Qt event loop without crashing. An early
    exit means a boot failure.
    """
    boot = (
        "import sys;"
        f"sys.path.insert(0, {SRC!r});"
        "from egs_launcher import main;"
        "main()"
    )
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
    try:
        result = subprocess.run([sys.executable, '-c', boot],
                                capture_output=True, text=True, timeout=45,
                                env=env)
    except subprocess.TimeoutExpired:
        # Still running when the grace period ended: the application
        # reached the Qt event loop without crashing. Expected outcome.
        return
    raise AssertionError(
        f'application did not stay alive until the subprocess timeout '
        f'(returncode {result.returncode}):\n{result.stderr}')


if __name__ == '__main__':
    test_launcher_module_is_light()
    test_full_boot_smoke()
    print('OK')
