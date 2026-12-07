"""Diagnostic: frame-by-frame motion of the animated wheel zoom.

Builds an EGS graph with many bus nodes, drives real wheel events and
logs, for every rendered frame, the view scale and the screen position
of fixed scene points. Prints the sequences so non-monotonic motion
(the 'erratic' zoom report) can be located precisely.

Run with the development venv (offscreen):

    python tests/diag_zoom_motion.py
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


def main():
    from test_egs_roundtrip import build_graph
    graph = build_graph()
    n_existing = len(graph.all_nodes())
    for _ in range(60):
        graph.add_bus()
    nodes = graph.all_nodes()[n_existing:]
    for i, node in enumerate(nodes):
        node.set_pos((i % 10) * 120.0, (i // 10) * 90.0)

    app = QtWidgets.QApplication.instance()
    viewer = graph._viewer
    viewer.show()
    viewer.resize(850, 800)
    viewer.reset_zoom()
    for _ in range(30):
        app.processEvents()

    # Fixed scene points to track on screen (scene coords).
    anchors = [QtCore.QPointF(300, 300), QtCore.QPointF(600, 450)]
    log = []

    def wheel(dy=120):
        pos = QtCore.QPointF(viewer.width() / 2, viewer.height() / 2)
        viewer.wheelEvent(QtGui.QWheelEvent(
            pos, pos, QtCore.QPoint(0, dy), QtCore.QPoint(0, dy),
            QtCore.Qt.MouseButton.NoButton,
            QtCore.Qt.KeyboardModifier.NoModifier,
            QtCore.Qt.ScrollPhase.ScrollUpdate, False))

    # Log on every snapshot paint and every live paint (via scene cols).
    def log_frame(tag):
        t = viewer.transform()
        pts = ' '.join(
            f'({t.map(p).x():7.2f},{t.map(p).y():7.2f})' for p in anchors)
        log.append(f'{tag} m11={t.m11():.5f} {pts}')

    orig_snap = viewer._paint_zoom_snapshot

    def snap_logged():
        log_frame('SNAP')
        orig_snap()
    viewer._paint_zoom_snapshot = snap_logged

    orig_bg = type(viewer.scene()).drawBackground

    def bg_logged(scene, painter, rect):
        log_frame('LIVE')
        orig_bg(scene, painter, rect)
    type(viewer.scene()).drawBackground = bg_logged

    # Continuous gesture: 6 notches, 60 ms apart.
    t0 = time.perf_counter()
    next_wheel = 0
    for i in range(6):
        while time.perf_counter() - t0 < i * 0.06:
            app.processEvents()
        wheel()
    end = time.perf_counter() + 0.4
    while time.perf_counter() < end:
        app.processEvents()

    type(viewer.scene()).drawBackground = orig_bg

    prev_m11 = prev_pts = None
    for line in log:
        m11 = float(line.split('m11=')[1].split()[0])
        pts = line.split(') ', 1)[-1]
        drift = ''
        if prev_m11 is not None:
            if m11 < prev_m11:
                drift += ' SCALE-BACK'
            if pts != prev_pts and m11 == prev_m11:
                drift += ' POS-JUMP'
        print(line + drift)
        prev_m11, prev_pts = m11, pts
    print(f'{len(log)} frames logged')


if __name__ == '__main__':
    main()
