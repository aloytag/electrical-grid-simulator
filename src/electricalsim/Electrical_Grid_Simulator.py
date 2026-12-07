#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import importlib

from PySide6.QtUiTools import QUiLoader
from PySide6 import QtWidgets, QtGui, QtCore
import qtawesome as qta

from lib.electricalGraph import ElectricalGraph
from lib.table_widget import TableWidgetWithMenu
from lib.auxiliary import QVLine, QMainWindow2, \
                          open_egs_website, open_pandapower_documentation,\
                          open_shortcuts, open_components_documentation, \
                          add_page_fade
from lib.calculations import Run_PF
from icons import rc_icons
from version import VERSION

if sys.version_info < (3, 10):
    from importlib_metadata import entry_points
else:
    from importlib.metadata import entry_points

from egs_bootstrap import APP_ID  # noqa: F401  (kept for backwards compatibility)


# (pandapower net attribute, main-window layout name) pairs of the
# data-model tables, in display order:
DATA_MODEL_TABLES = (
    ('bus', 'bus'),
    ('bus_dc', 'bus_dc'),
    ('line', 'line'),
    ('dcline', 'dcline'),
    ('impedance', 'impedance'),
    ('trafo', 'trafo'),
    ('trafo3w', 'trafo3w'),
    ('gen', 'gen'),
    ('sgen', 'sgen'),
    ('asymmetric_sgen', 'asgen'),
    ('ext_grid', 'ext_grid'),
    ('load', 'load'),
    ('asymmetric_load', 'aload'),
    ('shunt', 'shunt'),
    ('motor', 'motor'),
    ('ward', 'ward'),
    ('xward', 'xward'),
    ('storage', 'storage'),
    ('switch', 'switch'),
    ('svc', 'svc'),
    ('tcsc', 'tcsc'),
    ('ssc', 'ssc'),
    ('vsc', 'vsc'),
)


def build_data_model_tables(main_window, graph):
    """
    Add every data-model table (direct view of the net DataFrames)
    for the first time.
    """
    for net_attr, layout_name in DATA_MODEL_TABLES:
        layout = getattr(main_window, f'layout_{layout_name}')
        layout.addWidget(TableWidgetWithMenu(getattr(graph.net, net_attr), graph))


def refresh_data_model_tables(main_window, graph):
    """
    Update every data-model table from a deep copy of the net DataFrames.
    Existing tables are updated in place: destroying and rebuilding the
    23 table widgets took seconds on large networks.
    """
    for net_attr, layout_name in DATA_MODEL_TABLES:
        layout = getattr(main_window, f'layout_{layout_name}')
        current = layout.itemAt(0).widget() if layout.count() else None
        if current is not None:
            current.update_data(
                getattr(graph.net, net_attr).copy(deep=True))
        else:
            layout.addWidget(
                TableWidgetWithMenu(getattr(graph.net, net_attr).copy(deep=True), graph))


def main(app=None, splash=None, config=None, config_file_path=None):
    """
    Execute the Electrical Grid Simulator (GUI).

    All arguments are optional. When they are not given (e.g. when this
    module is imported and called directly), the application and the splash
    screen are created here, after the heavy imports. egs_launcher.main()
    passes them prebuilt, so the splash screen is already visible while the
    heavy imports run.
    """
    directory = os.path.dirname(__file__)
    os.chdir(directory)

    if app is None:
        # Legacy path: create the application and splash screen here.
        from egs_bootstrap import create_app_and_splash
        app, splash, config, config_file_path = create_app_and_splash(directory)
    
    ui_file = os.path.join(directory, 'ui', 'main_window.ui')
    ui_file_ = QtCore.QFile(ui_file)
    ui_file_.open(QtCore.QIODeviceBase.OpenModeFlag.ReadOnly)
    loader = QUiLoader()
    # main_window = loader.load(ui_file_)
    # window = QMainWindow2(main_window)

    main_window = loader.load(ui_file_)
    window = QMainWindow2(main_window)
    
    icon_path = os.path.join(directory, 'icons', 'app_icon.png')
    window.setWindowIcon(QtGui.QIcon(icon_path))
    window.setWindowTitle('Electrical Grid Simulator')

    # Loading extensions:
    extensions = entry_points(group='electricalsim.extensions')
    extensions_dict = dict()
    for ex in extensions:
        extension_module = importlib.import_module(f'electricalsim_{ex.name}.extension')
        extensions_dict[ex.name] = extension_module
    
    graph = ElectricalGraph(config, config_file_path,
                            main_window=window,
                            extensions_dict=extensions_dict)
    graph.viewer().setRenderHints(QtGui.QPainter.Antialiasing |
                                  QtGui.QPainter.SmoothPixmapTransform |
                                  QtGui.QPainter.TextAntialiasing)
    graph.viewer().setViewportUpdateMode(QtWidgets.QGraphicsView.FullViewportUpdate)
    # graph.viewer().setOptimizationFlag(QtWidgets.QGraphicsView.DontAdjustForAntialiasing, True)
    # graph.scene().setItemIndexMethod(QtWidgets.QGraphicsScene.NoIndex)

    # Toolbar settings------------------------------
    icon_size_toobar = QtCore.QSize(32, 32)
    graph.main_window.toolBar.setIconSize(icon_size_toobar)

    addBus_action = QtGui.QAction('addBus')
    addBus_action.setText('Bus')
    addBus_action.setToolTip('Add a bus')
    addBus_action.triggered.connect(graph.add_bus)
    addBus_action.setIcon(qta.icon('ph.git-commit'))
    graph.main_window.toolBar.addAction(addBus_action)
    
    addBus_dc_action = QtGui.QAction('addBus_dc')
    addBus_dc_action.setText('DC Bus')
    addBus_dc_action.setToolTip('Add a DC bus')
    addBus_dc_action.triggered.connect(graph.add_bus_dc)
    addBus_dc_action.setIcon(qta.icon('ph.circle'))
    graph.main_window.toolBar.addAction(addBus_dc_action)
    
    addLine_action = QtGui.QAction('addLine')
    addLine_action.setObjectName('addLine')
    addLine_action.setText('Line')
    addLine_action.setToolTip('Add a line')
    addLine_action.triggered.connect(graph.add_line)
    addLine_action.setIcon(qta.icon('ph.line-segment'))
    graph.main_window.toolBar.addAction(addLine_action)
    
    addImpedance_action = QtGui.QAction('addImpedance')
    addImpedance_action.setText('Impedance')
    addImpedance_action.setToolTip('Add an impedance')
    addImpedance_action.triggered.connect(graph.add_impedance)
    addImpedance_action.setIcon(qta.icon('mdi6.alpha-z-box-outline'))
    graph.main_window.toolBar.addAction(addImpedance_action)
    
    addTrafo_action = QtGui.QAction('addTrafo')
    addTrafo_action.setObjectName('addTrafo')
    addTrafo_action.setText('Transformer')
    addTrafo_action.setToolTip('Add a transformer')
    addTrafo_action.triggered.connect(graph.add_trafo)
    addTrafo_action.setIcon(qta.icon('ph.intersect'))
    graph.main_window.toolBar.addAction(addTrafo_action)
    
    addGenerator_action = QtGui.QAction('addGenerator')
    addGenerator_action.setObjectName('addGenerator')
    addGenerator_action.setText('Generator')
    addGenerator_action.setToolTip('Add a generator')
    addGenerator_action.triggered.connect(graph.add_generator)
    addGenerator_action.setIcon(qta.icon('mdi6.alpha-g-circle-outline'))
    graph.main_window.toolBar.addAction(addGenerator_action)
    
    addGrid_action = QtGui.QAction('addGrid')
    addGrid_action.setText('External Grid')
    addGrid_action.setToolTip('Add an external grid')
    addGrid_action.triggered.connect(graph.add_external_grid)
    addGrid_action.setIcon(qta.icon('mdi6.grid'))
    graph.main_window.toolBar.addAction(addGrid_action)
    
    addLoad_action = QtGui.QAction('addLoad')
    addLoad_action.setObjectName('addLoad')
    addLoad_action.setText('Load')
    addLoad_action.setToolTip('Add a load')
    addLoad_action.triggered.connect(graph.add_load)
    addLoad_action.setIcon(qta.icon('mdi6.download-circle-outline'))
    graph.main_window.toolBar.addAction(addLoad_action)
    
    addStorage_action = QtGui.QAction('addStorage')
    addStorage_action.setText('Storage')
    addStorage_action.setToolTip('Add a storage system')
    addStorage_action.triggered.connect(graph.add_storage)
    addStorage_action.setIcon(qta.icon('mdi6.battery-medium'))
    graph.main_window.toolBar.addAction(addStorage_action)

    addFACTS_action = QtGui.QAction('addFACTS')
    addFACTS_action.setObjectName('addFACTS')
    addFACTS_action.setText('FACTS')
    addFACTS_action.setToolTip('Add a FACTS device')
    addFACTS_action.triggered.connect(graph.add_facts)
    addFACTS_action.setIcon(qta.icon('ph.flow-arrow'))
    graph.main_window.toolBar.addAction(addFACTS_action)
    
    addSwitch_action = QtGui.QAction('addSwitch')
    addSwitch_action.setText('Switch')
    addSwitch_action.setToolTip('Add a switch')
    addSwitch_action.triggered.connect(graph.add_switch)
    addSwitch_action.setIcon(qta.icon('mdi6.electric-switch'))
    graph.main_window.toolBar.addAction(addSwitch_action)
    # ----------------------------------------------
    
    graph.main_window.layout_graph.addWidget(graph.widget)
      
    build_data_model_tables(graph.main_window, graph)

    graph.main_window.toolBar.setToolButtonStyle(QtCore.Qt.ToolButtonTextUnderIcon)
    
    # Icons for diferent sections on the main window:
    graph.main_window.toolBox.setItemIcon(0, qta.icon('ph.share-network'))  # Graph section
    graph.main_window.toolBox.setItemIcon(1, qta.icon('ph.table'))  # Model data section
    
    # Upper toolbar:
    icon_size = QtCore.QSize(24, 24)
    
    new_session = QtWidgets.QToolButton(graph.main_window)
    new_session.setToolTip('New session (Ctrl+N)')
    new_session.setIconSize(icon_size)
    new_session.setIcon(qta.icon('mdi6.file-plus-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(new_session)
    new_session.clicked.connect(graph.new_session)
    
    open_session = QtWidgets.QToolButton(graph.main_window)
    open_session.setToolTip('Open session (Ctrl+O)')
    open_session.setIconSize(icon_size)
    open_session.setIcon(qta.icon('mdi6.folder-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(open_session)
    open_session.clicked.connect(graph.open_session)
    
    save_session = QtWidgets.QToolButton(graph.main_window)
    save_session.setToolTip('Save session (Ctrl+S)')
    save_session.setIconSize(icon_size)
    save_session.setIcon(qta.icon('mdi6.content-save-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(save_session)
    save_session.clicked.connect(graph.save_session)
    
    save_session_as = QtWidgets.QToolButton(graph.main_window)
    save_session_as.setToolTip('Save session as... (Ctrl+W)')
    save_session_as.setIconSize(icon_size)
    save_session_as.setIcon(qta.icon('mdi6.content-save-edit-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(save_session_as)
    save_session_as.clicked.connect(graph.save_session_as)
    
    # graph.main_window.layout_upper_toolbar.addWidget(QVLine())  # separator
    
    export_net = QtWidgets.QToolButton(graph.main_window)
    export_net.setObjectName('exportBtn')
    export_net.setToolTip('Export pandapower network (Ctrl+E)')
    export_net.setIconSize(icon_size)
    export_net.setIcon(qta.icon('mdi6.database-export-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(export_net)
    export_net.clicked.connect(graph.export_net)
    
    graph.main_window.layout_upper_toolbar.addWidget(QVLine())  # separator
    
    run_pf_btn = QtWidgets.QToolButton(graph.main_window)
    run_pf_btn.setToolTip('Balanced power flow (ACPF / DCPF)')
    run_pf_btn.setIconSize(icon_size)
    run_pf_btn.setIcon(qta.icon('mdi6.play-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(run_pf_btn)
    run_pf_btn.clicked.connect(Run_PF(graph))

    graph.main_window.layout_upper_toolbar.addStretch()

    search_node_btn = QtWidgets.QToolButton(graph.main_window)
    search_node_btn.setObjectName('searchNodeBtn')
    search_node_btn.setToolTip('Find node (Ctrl+F)')
    search_node_btn.setIconSize(icon_size)
    search_node_btn.setIcon(qta.icon('mdi6.map-search-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(search_node_btn)
    search_node_btn.clicked.connect(graph.search_node)

    graph.main_window.layout_upper_toolbar.addWidget(QVLine())  # separator

    extensions_label = QtWidgets.QLabel(graph.main_window)
    extensions_label.setText('Extensions:')
    extensions_combobox = QtWidgets.QComboBox(graph.main_window)
    extensions_combobox.setObjectName('extension_selector')
    extensions_combobox.setMinimumSize(250, 0)
    extension_run_btn = QtWidgets.QToolButton(graph.main_window)
    extension_run_btn.setObjectName('extension_run_btn')
    extension_run_btn.setToolTip('Execute the selected extension')
    extension_run_btn.setIconSize(icon_size)
    extension_run_btn.setIcon(qta.icon('mdi6.puzzle-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(extensions_label)
    graph.main_window.layout_upper_toolbar.addWidget(extensions_combobox)
    graph.main_window.layout_upper_toolbar.addWidget(extension_run_btn)
    extension_run_btn.clicked.connect(graph.execute_extension)
    
    graph.main_window.layout_upper_toolbar.addStretch()
    
    net_settings = QtWidgets.QToolButton(graph.main_window)
    net_settings.setToolTip('Basic network settings')
    net_settings.setObjectName('netSettings')
    net_settings.setIconSize(icon_size)
    net_settings.setIcon(qta.icon('mdi6.grid'))
    graph.main_window.layout_upper_toolbar.addWidget(net_settings)
    net_settings.clicked.connect(graph.net_settings)
    
    edit_settings = QtWidgets.QToolButton(graph.main_window)
    edit_settings.setToolTip('Settings and default parameters')
    edit_settings.setIconSize(icon_size)
    edit_settings.setIcon(qta.icon('mdi6.cog-outline'))
    graph.main_window.layout_upper_toolbar.addWidget(edit_settings)
    edit_settings.clicked.connect(graph.edit_settings)

    graph.main_window.menubar.setStyleSheet('border: 1px solid #d3d3d3')

    # Menubar:
    graph.main_window.menubar = graph.main_window.menuBar()
    file_menu = graph.main_window.menubar.addMenu('File')
    
    new_session_action = QtGui.QAction('newSession')
    new_session_action.setText('New session')
    new_session_action.triggered.connect(graph.new_session)
    new_session_action.setIcon(qta.icon('mdi6.file-plus-outline'))
    new_session_action.setShortcut(QtGui.QKeySequence('Ctrl+N'))
    file_menu.addAction(new_session_action)
    
    open_session_action = QtGui.QAction('openSession')
    open_session_action.setText('Open session')
    open_session_action.triggered.connect(graph.open_session)
    open_session_action.setIcon(qta.icon('mdi6.folder-outline'))
    open_session_action.setShortcut(QtGui.QKeySequence('Ctrl+O'))
    file_menu.addAction(open_session_action)
    
    save_session_action = QtGui.QAction('saveSession')
    save_session_action.setText('Save session')
    save_session_action.triggered.connect(graph.save_session)
    save_session_action.setIcon(qta.icon('mdi6.content-save-outline'))
    save_session_action.setShortcut(QtGui.QKeySequence('Ctrl+S'))
    file_menu.addAction(save_session_action)
    
    save_session_as_action = QtGui.QAction('saveSessionAs')
    save_session_as_action.setText('Save session as...')
    save_session_as_action.triggered.connect(graph.save_session_as)
    save_session_as_action.setIcon(qta.icon('mdi6.content-save-edit-outline'))
    save_session_as_action.setShortcut(QtGui.QKeySequence('Ctrl+Shift+S'))
    file_menu.addAction(save_session_as_action)
    
    file_menu.addSeparator()
    export_net_action = QtGui.QAction('exportNet')
    export_net_action.setText('Export pandapower network')
    export_net_action.triggered.connect(graph.export_net)
    export_net_action.setIcon(qta.icon('mdi6.database-export-outline'))
    export_net_action.setShortcut(QtGui.QKeySequence('Ctrl+E'))
    file_menu.addAction(export_net_action)
    
    component_menu = graph.main_window.menubar.addMenu('Add component')
    component_actions = [addBus_action, addBus_dc_action, addLine_action, addImpedance_action,
                         addTrafo_action, addGenerator_action, addGrid_action,
                         addLoad_action, addStorage_action, addFACTS_action,
                         addSwitch_action]
    for component in component_actions:
        component_menu.addAction(component)
    
    component_menu.addSeparator()

    component_help = QtGui.QAction('componentHelp')
    component_help.setText('Components documentation')
    component_help.triggered.connect(open_components_documentation)
    component_help.setIcon(qta.icon('ph.question'))
    component_menu.addAction(component_help)
        
    settings_menu = graph.main_window.menubar.addMenu('Settings')
    net_settings_action = QtGui.QAction('netSettings')
    net_settings_action.setText('Basic network settings')
    net_settings_action.triggered.connect(graph.net_settings)
    net_settings_action.setIcon(qta.icon('mdi6.grid'))
    settings_menu.addAction(net_settings_action)
    
    settings_menu.addSeparator()
    settings_action = QtGui.QAction('AppSettings')
    settings_action.setText('Settings and default parameters')
    settings_action.triggered.connect(graph.edit_settings)
    settings_action.setIcon(qta.icon('mdi6.cog-outline'))
    settings_menu.addAction(settings_action)
    
    help_menu = graph.main_window.menubar.addMenu('Help')
    about_action = QtGui.QAction('About')
    about_action.setText('About this application')
    about_action.triggered.connect(graph.about)
    about_action.setIcon(qta.icon('mdi6.information-outline'))
    help_menu.addAction(about_action)

    shortcuts_action = QtGui.QAction('Shortcuts')
    shortcuts_action.setText('Shortcuts')
    shortcuts_action.triggered.connect(open_shortcuts)
    shortcuts_action.setIcon(qta.icon('mdi6.keyboard-outline'))
    help_menu.addAction(shortcuts_action)

    updates_action = QtGui.QAction('Check for updates')
    updates_action.setText('Check for updates')
    updates_action.triggered.connect(graph.check_for_updates)
    updates_action.setIcon(qta.icon('mdi6.update'))
    help_menu.addAction(updates_action)

    help_menu.addSeparator()

    egs_website_action = QtGui.QAction('EGS website')
    egs_website_action.setText('EGS website')
    egs_website_action.triggered.connect(open_egs_website)
    egs_website_action.setIcon(qta.icon('mdi6.web'))
    egs_website_action.setShortcut(QtGui.QKeySequence('F1'))
    help_menu.addAction(egs_website_action)

    pandapower_doc_action = QtGui.QAction('Pandapower documentation')
    pandapower_doc_action.setText('Pandapower documentation')
    pandapower_doc_action.triggered.connect(open_pandapower_documentation)
    pandapower_doc_action.setIcon(qta.icon('mdi6.note-text-outline'))
    pandapower_doc_action.setShortcut(QtGui.QKeySequence('Shift+F1'))
    help_menu.addAction(pandapower_doc_action)
        
    def page_changed_on_toolbox(index):
        """
        Update pandapower data tables in the GUI.
        """
        # Start the page fade BEFORE the table refresh: the incoming
        # page appears while still transparent, so the refresh runs
        # behind the animation instead of delaying it.
        add_page_fade(main_window.toolBox.widget(index))

        if index==0:
            main_window.toolBar.setEnabled(True)
            component_menu.setEnabled(True)
        elif index==1:
            main_window.toolBar.setEnabled(False)
            component_menu.setEnabled(False)
            
            refresh_data_model_tables(main_window, graph)

    main_window.toolBox.currentChanged.connect(page_changed_on_toolbox)
    graph.page_changed_on_toolbox = page_changed_on_toolbox

    # Update the extensions list in the UI (combobox selector):
    graph.update_extensions_list()

    # Show main window:
    # main_window.show()
    # window.show()

    splash.raise_()
    splash.activateWindow()
    app.processEvents()

    # splash.finish(window)
    if splash is not None:
        # QtCore.QTimer.singleShot(2000, splash, splash.close)
        # QtCore.QTimer.singleShot(5000, lambda: splash.finish(window))
        QtCore.QTimer.singleShot(2000, lambda: (splash.finish(graph.main_window), graph.main_window.show()))
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
