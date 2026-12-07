"""Animated fade-in when switching QToolBox pages (Graph / Data model).

Pins the add_page_fade helper: the incoming page fades in with a short
opacity animation and ends with NO graphics effect left installed (so
the page renders normally afterwards).

Run with the development venv:

    python tests/test_toolbox_fade.py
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


def test_fade_starts_and_cleans_up():
    """A page fade-in installs an opacity effect, animates it, and
    removes the effect when finished."""
    from lib.auxiliary import add_page_fade
    app = _bootstrap()
    box = QtWidgets.QToolBox()
    page_a, page_b = QtWidgets.QLabel('graph'), QtWidgets.QLabel('tables')
    box.addItem(page_a, 'Graph')
    box.addItem(page_b, 'Data model')
    box.resize(400, 300)
    box.show()
    box.setCurrentIndex(1)
    _pump(app, 50)
    _page_x_final = box.widget(1).x()

    add_page_fade(box.widget(1))
    _pump(app, 40)
    effect = box.widget(1).graphicsEffect()
    assert effect is not None, 'fade did not install an opacity effect'
    assert effect.opacity() < 1.0, 'fade should start below full opacity'
    assert box.widget(1).x() > _page_x_final, (
        'page should slide in from the right during the fade')

    _pump(app, 600)
    assert box.widget(1).graphicsEffect() is None, (
        'opacity effect was not removed after the fade finished')
    assert box.widget(1).pos().x() == _page_x_final, (
        'page did not settle at its layout position after the fade')
    assert box.widget(1).isVisible()
    box.deleteLater()


def test_rapid_page_switch_does_not_stack_effects():
    """Switching pages again mid-fade must restart cleanly with a single
    effect, not stack several."""
    from lib.auxiliary import add_page_fade
    app = _bootstrap()
    box = QtWidgets.QToolBox()
    page_a, page_b = QtWidgets.QLabel('graph'), QtWidgets.QLabel('tables')
    box.addItem(page_a, 'Graph')
    box.addItem(page_b, 'Data model')
    box.show()
    _pump(app, 50)

    add_page_fade(box.widget(0))
    _pump(app, 50)
    add_page_fade(box.widget(0))
    _pump(app, 600)
    assert box.widget(0).graphicsEffect() is None, (
        'rapid re-fade left an effect installed')
    box.deleteLater()


def test_main_window_toolbox_page_change_fades():
    """The wiring pattern used in main(): a currentChanged callback that
    fades the incoming page. (The real connection lives in main(), which
    the offscreen build_graph() helper does not run.)"""
    from lib.auxiliary import add_page_fade
    app = _bootstrap()
    box = QtWidgets.QToolBox()
    page_a, page_b = QtWidgets.QLabel('graph'), QtWidgets.QLabel('tables')
    box.addItem(page_a, 'Graph')
    box.addItem(page_b, 'Data model')
    box.show()
    _pump(app, 50)

    def page_changed_on_toolbox(index):
        add_page_fade(box.widget(index))

    box.currentChanged.connect(page_changed_on_toolbox)

    box.setCurrentIndex(1)
    _pump(app, 40)
    assert box.widget(1).graphicsEffect() is not None, (
        'Data model page change did not start the fade animation')
    _pump(app, 600)
    assert box.widget(1).graphicsEffect() is None, (
        'fade effect was not removed after finishing')

    box.setCurrentIndex(0)
    _pump(app, 40)
    assert box.widget(0).graphicsEffect() is not None, (
        'Graph page change did not start the fade animation')
    _pump(app, 600)
    assert box.widget(0).graphicsEffect() is None, (
        'Graph page fade left an effect installed')
    box.deleteLater()


if __name__ == '__main__':
    # The MainWindow integration test must run first: build_graph()
    # creates the QApplication singleton; the unit tests reuse it.
    failures = 0
    for fn in (test_main_window_toolbox_page_change_fades,
               test_fade_starts_and_cleans_up,
               test_rapid_page_switch_does_not_stack_effects):
        try:
            fn()
            print(f'PASS {fn.__name__}')
        except AssertionError as exc:
            failures += 1
            print(f'FAIL {fn.__name__}: {exc}')
    sys.exit(1 if failures else 0)
