"""Smooth mouse-wheel zoom for the node graph (NodeGraphQt6 fork).

Pins the animated zoom behavior: a wheel event starts a short zoom
animation anchored at the cursor, accumulates deltas while the animation
is running, and never exceeds the ZOOM_MIN/ZOOM_MAX limits.

Run with the development venv:

    python tests/test_smooth_zoom.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)

# Headless-safe: must be set before Qt is imported.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402

ZOOM_MIN = -0.95
ZOOM_MAX = 2.0


def _bootstrap():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    return app


def _make_viewer():
    from NodeGraphQt6.widgets.viewer import NodeViewer
    viewer = NodeViewer()
    viewer.resize(850, 800)
    viewer.show()
    return viewer


def _wheel(viewer, dy=120, pos=None):
    if pos is None:
        pos = QtCore.QPointF(viewer.width() / 2, viewer.height() / 2)
    event = QtGui.QWheelEvent(
        pos, pos, QtCore.QPoint(0, dy), QtCore.QPoint(0, dy),
        QtCore.Qt.MouseButton.NoButton, QtCore.Qt.KeyboardModifier.NoModifier,
        QtCore.Qt.ScrollPhase.ScrollUpdate, False)
    viewer.wheelEvent(event)


def _pump(app, ms):
    end = QtCore.QDateTime.currentMSecsSinceEpoch() + ms
    while QtCore.QDateTime.currentMSecsSinceEpoch() < end:
        app.processEvents()


def test_wheel_zoom_is_animated():
    """One wheel notch zooms smoothly: animation runs, then settles at the
    accumulated target scale."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        start_zoom = viewer.get_zoom()
        _wheel(viewer)
        assert viewer._zoom_anim is not None, 'wheelEvent did not start an animation'
        assert (viewer._zoom_anim.state() ==
                QtCore.QAbstractAnimation.State.Running), (
            'zoom animation is not running right after the wheel event')
        _pump(app, 400)
        assert (viewer._zoom_anim.state() !=
                QtCore.QAbstractAnimation.State.Running), (
            'zoom animation never finished')
        expected = 1.001 ** 120 - 1.0
        zoom = viewer.get_zoom()
        assert abs(zoom - expected) < 0.02, (
            f'final zoom {zoom} != expected {expected:.3f} '
            f'(start {start_zoom})')
    finally:
        viewer.close()


def test_wheel_zoom_accumulates_while_running():
    """Two quick wheel notches accumulate into one smooth, larger zoom."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        _wheel(viewer)
        _wheel(viewer)
        _pump(app, 400)
        expected = 1.001 ** 240 - 1.0
        zoom = viewer.get_zoom()
        assert abs(zoom - expected) < 0.03, (
            f'final zoom {zoom} != expected {expected:.3f}')
    finally:
        viewer.close()


def test_wheel_zoom_respects_limits():
    """Zooming in past ZOOM_MAX clamps instead of growing unbounded."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        for _ in range(30):
            _wheel(viewer)
            _pump(app, 30)
        _pump(app, 400)
        zoom = viewer.get_zoom()
        assert zoom <= ZOOM_MAX + 0.01, (
            f'zoom {zoom} exceeded ZOOM_MAX {ZOOM_MAX}')
    finally:
        viewer.close()


def test_zoom_anchors_at_cursor():
    """The scene point under the cursor stays under the cursor while
    zooming (cursor-anchored zoom, no per-notch drift)."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        cursor = QtCore.QPointF(213, 167)
        for _ in range(3):
            _wheel(viewer, pos=cursor)
            _pump(app, 30)
        _pump(app, 400)
        scene_before = viewer.mapToScene(cursor.toPoint())
        _wheel(viewer, pos=cursor)
        _pump(app, 400)
        scene_after = viewer.mapToScene(cursor.toPoint())
        drift_px = ((scene_after - scene_before).manhattanLength()
                    * viewer.viewportTransform().m11())
        assert drift_px < 1.0, (
            f'cursor anchor drifted {drift_px:.2f} px; zoom is not '
            f'cursor-anchored ({scene_before} -> {scene_after})')
    finally:
        viewer.close()


def test_zoom_anchors_at_cursor_when_panned():
    """Cursor anchoring holds with a panned view (scene larger than the
    viewport): this is where a stale view transform makes the snapshot
    mapping drift."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        viewer._scene_range = QtCore.QRectF(0, 0, 3000, 3000)
        viewer._update_scene()
        viewer.centerOn(1500, 1400)
        for _ in range(10):
            app.processEvents()
        cursor = QtCore.QPointF(425, 400)
        scene_before = viewer.mapToScene(cursor.toPoint())
        for _ in range(2):
            _wheel(viewer, pos=cursor)
            _pump(app, 30)
        _pump(app, 400)
        scene_after = viewer.mapToScene(cursor.toPoint())
        drift_px = ((scene_after - scene_before).manhattanLength()
                    * viewer.viewportTransform().m11())
        assert drift_px < 1.0, (
            f'cursor anchor drifted {drift_px:.2f} px on a panned '
            f'view ({scene_before} -> {scene_after})')
    finally:
        viewer.close()


def test_final_zoom_matches_wheel_delta_exactly():
    """The settled zoom equals the full wheel delta: the animation's
    final tick must not leave a residual deficit (which showed as the
    content snapping back at the end of the gesture)."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        viewer.reset_zoom()
        _pump(app, 50)
        m0 = viewer.viewportTransform().m11()
        _wheel(viewer)
        _pump(app, 400)
        m1 = viewer.viewportTransform().m11()
        ratio = m1 / m0
        assert abs(ratio - 1.001 ** 120) < 0.001, (
            f'zoom ratio {ratio:.5f} != {1.001 ** 120:.5f} '
            f'(deficit {(1 - ratio / 1.001 ** 120) * 100:.2f}%)')
    finally:
        viewer.close()


def test_discrete_zoom_when_paints_are_slow():
    """When measured paint cost exceeds the budget, zoom applies the
    whole step discretely (no animation, no snapshot); with a low cost
    it recovers the animated mode (hysteresis)."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        viewer.reset_zoom()
        _pump(app, 50)
        k0 = viewer.viewportTransform().m11()
        viewer._paint_ema_ms = 50.0  # simulate slow paints
        _wheel(viewer)
        _pump(app, 30)
        assert viewer._zoom_anim is None, (
            'zoom should not animate when paints are slow')
        ratio = viewer.viewportTransform().m11() / k0
        assert abs(ratio - 1.001 ** 120) < 0.001, (
            f'discrete zoom ratio {ratio:.5f} != {1.001 ** 120:.5f}')
        viewer._paint_ema_ms = 4.0  # below the recovery threshold
        _wheel(viewer)
        _pump(app, 30)
        assert viewer._zoom_anim is not None, (
            'animated mode did not recover after paint cost dropped')
    finally:
        viewer.close()


def test_touchpad_small_deltas_zoom_gradually():
    """Small continuous deltas (touchpad-style) zoom gradually and settle."""
    app = _bootstrap()
    viewer = _make_viewer()
    try:
        for _ in range(10):
            _wheel(viewer, dy=12)
            _pump(app, 16)
        _pump(app, 400)
        expected = 1.001 ** 120 - 1.0
        zoom = viewer.get_zoom()
        assert abs(zoom - expected) < 0.03, (
            f'final zoom {zoom} != expected {expected:.3f}')
    finally:
        viewer.close()


if __name__ == '__main__':
    failures = 0
    for name, fn in sorted(
            list(globals().items()), key=lambda kv: kv[0]):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                print(f'PASS {name}')
            except AssertionError as exc:
                failures += 1
                print(f'FAIL {name}: {exc}')
    sys.exit(1 if failures else 0)
