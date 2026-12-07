"""Fast refresh of the Data model tables (large networks).

Pins: refresh_data_model_tables reuses the existing table widgets
(no widget teardown/rebuild) and updates each model in place; display
strings match str() of the underlying DataFrame cells.

Run with the development venv:

    python tests/test_data_model_refresh.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)

# Headless-safe: must be set before Qt is imported.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6 import QtCore, QtWidgets  # noqa: E402


def _bootstrap():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    return app


def _pump(app, ms):
    end = QtCore.QDateTime.currentMSecsSinceEpoch() + ms
    while QtCore.QDateTime.currentMSecsSinceEpoch() < end:
        app.processEvents()


def _fill_initial(main_window, graph, TableWidgetWithMenu):
    from Electrical_Grid_Simulator import DATA_MODEL_TABLES
    for attr, name in DATA_MODEL_TABLES:
        layout = getattr(main_window, f'layout_{name}')
        if not layout.count():
            layout.addWidget(
                __import__('lib.table_widget', fromlist=['TableWidgetWithMenu'])
                .TableWidgetWithMenu(
                    getattr(graph.net, attr).copy(deep=True), graph))


def test_refresh_reuses_table_widgets():
    """refresh_data_model_tables keeps the same 23 table widgets and
    updates their models in place."""
    from test_egs_roundtrip import build_graph
    from Electrical_Grid_Simulator import refresh_data_model_tables
    import pandapower as pp

    graph = build_graph()
    app = QtWidgets.QApplication.instance()
    mw = graph.main_window
    _fill_initial(mw, graph, None)
    _pump(app, 30)

    pp.create_bus(graph.net, vn_kv=13.2, name='extra_bus')
    widgets_before = [
        getattr(mw, f'layout_{name}').itemAt(0).widget()
        for _, name in __import__('Electrical_Grid_Simulator',
                                  fromlist=['DATA_MODEL_TABLES'])
        .DATA_MODEL_TABLES]
    ids_before = {id(w) for w in widgets_before}

    refresh_data_model_tables(mw, graph)
    _pump(app, 30)

    widgets_after = [
        getattr(mw, f'layout_{name}').itemAt(0).widget()
        for _, name in __import__('Electrical_Grid_Simulator',
                                  fromlist=['DATA_MODEL_TABLES'])
        .DATA_MODEL_TABLES]
    assert {id(w) for w in widgets_after} == ids_before, (
        'table widgets were destroyed and recreated on refresh')
    bus_table = widgets_after[0]
    assert bus_table.model.rowCount(None) == len(graph.net.bus), (
        'bus table was not updated in place')
    mw.close()


def test_model_display_matches_dataframe():
    """TableModel serves str() of every cell, same as the old .iloc
    path."""
    from lib.table_widget import TableModel
    import pandas as pd
    _bootstrap()
    df = pd.DataFrame({
        'a': [1.5, 2.25, 10**7], 'b': ['x', 'y', None],
        'c': [True, False, float('nan')]})
    model = TableModel(df)
    for r in range(3):
        for c in range(3):
            expected = str(df.iloc[r, c])
            got = model.data(model.index(r, c),
                             QtCore.Qt.ItemDataRole.DisplayRole)
            assert got == expected, (
                f'display ({r},{c}): {got!r} != {expected!r}')
    # non-display roles stay empty, as before
    assert model.data(model.index(0, 0),
                      QtCore.Qt.ItemDataRole.BackgroundRole) is None


def test_update_data_in_place():
    """TableModel.update_data swaps the DataFrame and resets the model
    without rebuilding the widget."""
    from lib.table_widget import TableModel
    import pandas as pd
    _bootstrap()
    df1 = pd.DataFrame({'a': [1, 2]})
    df2 = pd.DataFrame({'a': [1, 2, 3, 4], 'b': ['x', 'y', 'z', 'w']})
    model = TableModel(df1)
    assert model.rowCount(None) == 2
    model.update_data(df2)
    assert model.rowCount(None) == 4
    assert model.columnCount(None) == 2
    assert model.data(model.index(3, 1),
                      QtCore.Qt.ItemDataRole.DisplayRole) == 'w'


if __name__ == '__main__':
    # test_refresh_reuses_table_widgets must run first: build_graph()
    # creates the QApplication singleton; the unit tests reuse it.
    failures = 0
    for fn in (test_refresh_reuses_table_widgets,
               test_model_display_matches_dataframe,
               test_update_data_in_place):
        try:
            fn()
            print(f'PASS {fn.__name__}')
        except AssertionError as exc:
            failures += 1
            print(f'FAIL {fn.__name__}: {exc}')
    sys.exit(1 if failures else 0)
