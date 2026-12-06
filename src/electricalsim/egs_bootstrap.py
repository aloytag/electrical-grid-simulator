"""Light bootstrap helpers for EGS.

This module is kept import-light (PySide6 + qdarktheme2 + version + config
handling only) so the launcher can show the splash screen before the heavy
application modules (pandapower and friends) are imported.

The application and splash-screen configuration below is moved verbatim from
Electrical_Grid_Simulator.main() and must not be changed.
"""

import os
import sys

from PySide6 import QtCore, QtGui, QtWidgets  # Always import Qt first
import qdarktheme2

from version import VERSION

APP_ID = 'ar.utnfrsf.egs'


def create_app_and_splash(directory):
    """
    Create the QApplication and the splash screen, and apply the theme.

    Returns (app, splash, config, config_file_path).
    """
    from lib.auxiliary import return_config

    # Reading the config file:
    config, config_file_path = return_config(directory)

    qdarktheme2.enable_hi_dpi()
    app = QtWidgets.QApplication(sys.argv)
    app.setDesktopFileName(APP_ID)

    # Better font for flatpak app:
    directory_split = directory.split(sep='/')
    if ('app' in directory_split) and directory_split.index('app')==1:
        font = QtGui.QFont()
        font.setWeight(QtGui.QFont.Weight.Normal)
        font.setFamily('Ubuntu')
        font.setPixelSize(14)
        font.setHintingPreference(QtGui.QFont.HintingPreference.PreferVerticalHinting)
        app.setFont(font)

    icon_splash_svg = os.path.join(directory, 'icons', 'splash_screen.svg')
    with open(icon_splash_svg, 'r') as banner:
        data_splash = banner.read().replace('&lt;VERSION&gt;', VERSION)
        directory_splash2, _ = os.path.split(config_file_path)
        icon_splash_svg2 = os.path.join(directory_splash2, 'egs_splash_screen.svg')
        banner2 = open(icon_splash_svg2, 'w')
        banner2.write(data_splash)
        banner2.close()

        pixmap_splash = QtGui.QPixmap(icon_splash_svg2)
        splash = QtWidgets.QSplashScreen(pixmap_splash)
        splash.setWindowFlag(QtCore.Qt.WindowType.WindowStaysOnTopHint, True)
        splash.setWindowFlag(QtCore.Qt.WindowType.FramelessWindowHint, True)

        splash.show()
        app.processEvents()

    theme = config['general']['theme']
    if theme in ('dark', 'light', 'auto'):
        qdarktheme2.setup_theme(theme, additional_qss="QToolTip { border: 0px; }")

    return app, splash, config, config_file_path
