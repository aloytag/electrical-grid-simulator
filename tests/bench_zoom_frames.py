"""Benchmark: paint cost per frame of the animated wheel zoom.

Builds an EGS graph with many bus nodes, then drives real wheel events
through NodeViewer._animate_zoom and times the event-loop frames while
the animation is running.

Run with the development venv (offscreen):

    python tests/bench_zoom_frames.py
"""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)

# Headless-safe: must be set before Qt is imported.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402


def main(n_buses=150):
    from test_egs_roundtrip import build_graph
    graph = build_graph()
    n_existing = len(graph.all_nodes())
    for _ in range(n_buses):
        graph.add_bus()
    nodes = graph.all_nodes()[n_existing:]
    for i, node in enumerate(nodes):
        node.set_pos((i % 15) * 120.0, (i // 15) * 90.0)

    app = QtWidgets.QApplication.instance()
    viewer = graph._viewer
    viewer.show()
    viewer.resize(850, 800)
    viewer.reset_zoom()
    for _ in range(30):
        app.processEvents()

    paint_count = [0]
    orig = viewer._paint_zoom_snapshot

    def counted():
        paint_count[0] += 1
        orig()
    viewer._paint_zoom_snapshot = counted

    def wheel(dy=120):
        pos = QtCore.QPointF(viewer.width() / 2, viewer.height() / 2)
        viewer.wheelEvent(QtGui.QWheelEvent(
            pos, pos, QtCore.QPoint(0, dy), QtCore.QPoint(0, dy),
            QtCore.Qt.MouseButton.NoButton,
            QtCore.Qt.KeyboardModifier.NoModifier,
            QtCore.Qt.ScrollPhase.ScrollUpdate, False))

    frames = paint_count[0]
    t0 = time.perf_counter()
    wheel()
    while (viewer._zoom_anim is not None
           and viewer._zoom_anim.state()
           == QtCore.QAbstractAnimation.State.Running):
        app.processEvents()
    dt = (time.perf_counter() - t0) * 1000
    frames = paint_count[0] - frames
    print(f'{n_buses} nodes: {frames} snapshot paints, '
          f'{dt / max(frames, 1):.2f} ms/paint, gesture total {dt:.0f} ms, '
          f'final zoom {viewer.get_zoom():+.2f}')


if __name__ == '__main__':
    for n in (20, 150, 400):
        main(n)
