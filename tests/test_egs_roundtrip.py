"""Round-trip test for EGS .egs session files (feature P4 safety net).

Builds a GUI-mode graph offscreen, adds buses, saves a session, mutates the
graph, re-opens the saved session and asserts the state is restored. The
.egs file is a pickle of {'graph_dict', 'pandapower_net'}; this pins the
format and the open_session path (including its migration shims running
without error on current files).

Run with the development venv:

    python tests/test_egs_roundtrip.py
"""

import os
import pickle
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)

# Headless-safe: must be set before Qt is imported.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6 import QtCore, QtWidgets  # noqa: E402


_boot_cache = None


def _bootstrap():
    """Create the QApplication and config once per process."""
    global _boot_cache
    if _boot_cache is None:
        from egs_bootstrap import create_app_and_splash
        app, splash, config, config_file_path = create_app_and_splash(
            os.path.abspath(SRC))
        splash.close()
        _boot_cache = (app, config, config_file_path)
    return _boot_cache


def build_graph():
    """Create a GUI-mode ElectricalGraph with the real main window UI."""
    # The app chdirs to the package dir in main(); hotkeys.json stores
    # module paths relative to it and deserialize resolves them against CWD.
    os.chdir(SRC)

    app, config, config_file_path = _bootstrap()

    from PySide6.QtUiTools import QUiLoader
    from lib.auxiliary import QMainWindow2
    ui_file_ = QtCore.QFile(os.path.join(SRC, 'ui', 'main_window.ui'))
    ui_file_.open(QtCore.QIODeviceBase.OpenModeFlag.ReadOnly)
    main_window = QMainWindow2(QUiLoader().load(ui_file_))

    from lib.electricalGraph import ElectricalGraph
    graph = ElectricalGraph(config, config_file_path,
                            main_window=main_window,
                            extensions_dict={})
    return graph


def test_egs_roundtrip():
    from unittest.mock import patch

    import lib.electricalGraph as eg

    graph = build_graph()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            session_path = os.path.join(tmp, 'roundtrip.egs')

            # Build state: three buses with positions and one voltage tweak:
            for _ in range(3):
                graph.add_bus()
            assert len(graph.net.bus) == 3
            bus_node = graph.all_nodes()[0]
            bus_node.set_pos(120, 90)
            graph.net.bus.at[0, 'vm_pu'] = 1.03

            # save_session() with a pre-set path writes without any dialog:
            graph.saved_file_path = session_path
            graph.save_session()
            assert os.path.exists(session_path)

            with open(session_path, 'rb') as f:
                data = pickle.load(f)
            assert set(data.keys()) == {'graph_dict', 'pandapower_net'}
            assert len(data['graph_dict']['nodes']) == 3

            # Mutate the live state, then restore from the file:
            graph.add_bus()
            assert len(graph.net.bus) == 4
            graph.net.bus.at[0, 'vm_pu'] = 1.10

            # Stub the blocking dialogs open_session() raises:
            with patch.object(QtWidgets.QFileDialog, 'getOpenFileName',
                              return_value=(session_path, '')), \
                 patch.object(QtWidgets.QMessageBox, 'warning',
                              return_value=QtWidgets.QMessageBox.Yes), \
                 patch.object(eg, 'simulate_ESC_key', lambda: None):
                graph.open_session()

            # Restored state:
            assert graph.saved_file_path == session_path
            assert len(graph.net.bus) == 3
            assert float(graph.net.bus.at[0, 'vm_pu']) == 1.03
            restored = [n for n in graph.all_nodes()
                        if n.type_.startswith('BusNode')]
            assert len(restored) == 3
            pos = restored[0].pos() if callable(restored[0].pos) else restored[0].pos
            assert abs(pos[0] - 120) < 1e-6 and abs(pos[1] - 90) < 1e-6

            # Saving the restored state again must be a valid pickle too:
            graph.save_session()
            with open(session_path, 'rb') as f:
                data2 = pickle.load(f)
            assert set(data2.keys()) == {'graph_dict', 'pandapower_net'}
    finally:
        # Keep the shared QApplication usable for other test modules.
        pass


if __name__ == '__main__':
    test_egs_roundtrip()
    print('OK')
