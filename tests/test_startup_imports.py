"""Startup smoke test for EGS.

The application module must be importable without pulling in heavyweight,
lazily-loaded dependencies (matplotlib, pynput, desktop_notifier,
fuzzysearch), to keep application start-up fast.

Run with the development venv:

    /home/usuario/.venv-main/bin/python tests/test_startup_imports.py

(The stable release installed in the venv is not used: the project's
src/electricalsim directory is put first on sys.path inside the probe.)
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')

HEAVY_MODULES = ('pynput', 'desktop_notifier', 'fuzzysearch')
# Note: matplotlib is also imported at start-up, but transitively by
# pandapower (pandapower.auxiliary -> lightsim2grid -> grid2op), which EGS
# cannot avoid; EGS's own matplotlib imports are lazy (ui/dialogs.py).

PROBE = (
    "import sys;"
    f"sys.path.insert(0, {SRC!r});"
    "import Electrical_Grid_Simulator;"
    "print('VERSION:', Electrical_Grid_Simulator.VERSION);"
    f"heavy = [m for m in {HEAVY_MODULES!r} if m in sys.modules];"
    "print('HEAVY:', heavy)"
)


def test_startup_does_not_import_heavy_modules():
    """Importing the app module must not import the lazily-loaded modules."""
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
    result = subprocess.run([sys.executable, '-c', PROBE],
                            capture_output=True, text=True, timeout=300, env=env)
    assert result.returncode == 0, result.stderr
    assert '.dev' in result.stdout, (
        'probe did not run the dev version from src/:\n' + result.stdout)
    heavy_line = [line for line in result.stdout.splitlines()
                  if line.startswith('HEAVY:')][-1]
    assert heavy_line == 'HEAVY: []', (
        'heavy modules imported at start-up: ' + heavy_line)


if __name__ == '__main__':
    test_startup_does_not_import_heavy_modules()
    print('OK')
