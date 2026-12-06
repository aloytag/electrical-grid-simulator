"""Smoke test for the ui.dialogs factory functions.

The dialog factories load their widgets from .ui files through the shared
_load_dialog_file() helper; this exercises several of them offscreen,
including dialogs with internal wiring (bus_dialog) and the animated
choose-dialogs.

Run with any Python environment that has the project dependencies (e.g.
the development venv):

    python tests/test_dialogs.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)

# Headless-safe: must be set before Qt is imported.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6 import QtWidgets  # noqa: E402

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_dialog_factories():
    import ui.dialogs as dialogs

    try:
        # Modal parameter dialog with internal wiring:
        bus = dialogs.bus_dialog()
        assert bus.min_vm_pu is not None
        assert bus.max_vm_pu is not None
        bus.min_vm_pu.setValue(0.95)  # wiring: max_vm_pu must respect the new minimum
        assert bus.max_vm_pu.minimum() == 0.95

        line = dialogs.line_dialog()
        assert line is not None

        # Absolute paths must be accepted as-is by _load_dialog_file
        # (the dual-mode contract: bare names resolve against the ui
        # directory, absolute paths are used verbatim):
        abs_dialog = dialogs._load_dialog_file(
            os.path.join(os.path.join(SRC, 'ui'), 'line_dialog.ui'))
        assert abs_dialog is not None

        # Animated choose-dialogs (they need a parent window exposing
        # 'centralwidget' for the slide-in animation, like the real main window):
        parent = QtWidgets.QMainWindow()
        parent.centralwidget = QtWidgets.QWidget(parent)
        choose_line = dialogs.choose_line_dialog(parent)
        assert choose_line is not None
        choose_trafo = dialogs.choose_transformer_dialog(parent)
        assert choose_trafo is not None
    except Exception:
        # Tear down the shared module-level QApplication only on the
        # failure path, so a future pytest run sharing it is not affected:
        app.quit()
        raise


if __name__ == '__main__':
    test_dialog_factories()
    print('OK')
