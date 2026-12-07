"""Benchmark: zoom-frame paint cost with a large network.

Builds an EGS graph with many bus nodes, then times synchronous repaints
of one zoom step under different viewer/item configurations.

Run with the development venv (offscreen):

    python tests/bench_zoom_paint.py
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

from PySide6 import QtWidgets  # noqa: E402


def build(cache_mode):
    """Fresh EGS graph with N bus nodes; items created with cache_mode."""
    import NodeGraphQt6.qgraphics.node_abstract as na
    import NodeGraphQt6.qgraphics.node_base as nb
    import NodeGraphQt6.qgraphics.pipe as pp
    import NodeGraphQt6.qgraphics.port as pt
    for mod in (na, nb, pp, pt):
        mod.ITEM_CACHE_MODE = cache_mode

    from test_egs_roundtrip import build_graph
    graph = build_graph()
    n_existing = len(graph.all_nodes())
    n_buses = 150
    for i in range(n_buses):
        graph.add_bus()
    nodes = graph.all_nodes()[n_existing:]
    for i, node in enumerate(nodes):
        node.set_pos((i % 15) * 120.0, (i // 15) * 90.0)
    return graph


def bench(graph, label, frames=15):
    from PySide6 import QtCore
    app = QtWidgets.QApplication.instance()
    viewer = graph._viewer
    viewer.show()
    viewer.resize(850, 800)
    viewer.reset_zoom()
    for _ in range(30):
        app.processEvents()

    # keep zoom small so all nodes stay visible (worst case)
    step = 1.0 + 0.01
    viewer._set_viewer_pan(0, 0) if False else None
    t0 = time.perf_counter()
    for _ in range(frames):
        viewer.scale(step, step, None)
        viewer.viewport().repaint()
        app.processEvents()
    dt = (time.perf_counter() - t0) / frames * 1000
    print(f'{label:60s} {dt:7.1f} ms/frame  '
          f'(zoom {viewer.get_zoom():+.1f})')


def main():
    modes = [
        ('FullViewportUpdate',
         QtWidgets.QGraphicsView.ViewportUpdateMode.FullViewportUpdate),
        ('BoundingRectViewportUpdate',
         QtWidgets.QGraphicsView.ViewportUpdateMode.BoundingRectViewportUpdate),
        ('MinimalViewportUpdate',
         QtWidgets.QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate),
    ]
    caches = [
        ('DeviceCoordinateCache (current)',
         QtWidgets.QGraphicsItem.CacheMode.DeviceCoordinateCache),
        ('ItemCoordinateCache',
         QtWidgets.QGraphicsItem.CacheMode.ItemCoordinateCache),
        ('NoCache',
         QtWidgets.QGraphicsItem.CacheMode.NoCache),
    ]
    for cache_label, cache_mode in caches:
        graph = build(cache_mode)
        try:
            for mode_label, mode in modes:
                graph._viewer.setViewportUpdateMode(mode)
                bench(graph, f'{cache_label} + {mode_label}')
        finally:
            pass


if __name__ == '__main__':
    main()
