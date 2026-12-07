# -*- coding: utf-8 -*-

import os
import configparser
import re

from PySide6 import QtWidgets, QtGui, QtCore
import qtawesome as qta
from platformdirs import user_config_dir

from NodeGraphQt6.constants import PortEnum

from version import VERSION

directory = os.path.dirname(__file__)
root_dir, _ = os.path.split(directory)

icon_for_type = {'BusNode.BusNode': 'ph.git-commit',
                 'BusDCNode.BusDCNode': 'ph.circle',
                 'LineNode.LineNode': 'ph.line-segment',
                 'StdLineNode.StdLineNode': 'ph.line-segment',
                 'DCLineNode.DCLineNode': 'ph.line-segment',
                 'ImpedanceNode.ImpedanceNode': 'mdi6.alpha-z-box-outline',
                 'TrafoNode.TrafoNode': 'ph.intersect',
                 'StdTrafoNode.StdTrafoNode': 'ph.intersect',
                 'Trafo3wNode.Trafo3wNode': 'ph.intersect',
                 'StdTrafo3wNode.StdTrafo3wNode': 'ph.intersect',
                 'GenNode.GenNode': 'mdi6.alpha-g-circle-outline',
                 'SGenNode.SGenNode': 'mdi6.alpha-g-circle-outline',
                 'ASGenNode.ASGenNode': 'mdi6.alpha-g-circle-outline',
                 'ExtGridNode.ExtGridNode': 'mdi6.grid',
                 'LoadNode.LoadNode': 'mdi6.download-circle-outline',
                 'ALoadNode.ALoadNode': 'mdi6.download-circle-outline',
                 'ShuntNode.ShuntNode': 'mdi6.download-circle-outline',
                 'MotorNode.MotorNode': 'mdi6.download-circle-outline',
                 'WardNode.WardNode': 'mdi6.download-circle-outline',
                 'XWardNode.XWardNode': 'mdi6.download-circle-outline',
                 'StorageNode.StorageNode': 'mdi6.battery-medium',
                 'SwitchNode.SwitchNode': 'mdi6.electric-switch',
                 'SVCNode.SVCNode': 'ph.flow-arrow',
                 'TCSCNode.TCSCNode': 'ph.flow-arrow',
                 'VSCNode.VSCNode': 'ph.flow-arrow',
                 'SSCNode.SSCNode': 'ph.flow-arrow'}


def natsort(s):
    """
    Function key for natural sorting.

    s: List with strings.
    """
    return [int(t) if t.isdigit() else t.lower() for t in re.split('(\\d+)', s)]


def natsort2(s):
    """
    Function key for natural sorting.

    s: List obtained as enumerate(list with strings).
    """
    return [int(t) if t.isdigit() else t.lower() for t in re.split('(\\d+)', s[1])]


def show_WIP(window_parent):
    """
    Show a warning popup dialog which indicates work in progress,
    so that option is not available yet.
    """
    title = 'Work in progress'
    text_content = 'Sorry, this feature is not available yet.'
    QtWidgets.QMessageBox.warning(window_parent, title, text_content)


def egs_path():
    """
    Returns the EGS installation path (directory).
    """
    return root_dir


class QMainWindow2(QtWidgets.QMainWindow):
    """
    Same as default QMainWindow, but ask for permission before closing.
    """
    def __init__(self, main_window, **kwargs):
        super().__init__(**kwargs)
        # self.main_window = main_window

        # Copio los atributos de main_window a self para que sean accesibles desde esta clase
        for nombre, valor in vars(main_window).items():
            setattr(self, nombre, valor)

        self.addToolBar(QtCore.Qt.LeftToolBarArea, self.toolBar)
        
        
        self.resize(1399, 790)
        # self.setCentralWidget(self.main_window)
        self.setCentralWidget(self.centralwidget)
        
    def closeEvent(self, event):
        # status_msg = self.main_window.statusbar.findChild(QtWidgets.QWidget, 'unsaved_message')
        status_msg = self.statusbar.findChild(QtWidgets.QWidget, 'unsaved_message')
        if not status_msg.isVisible():
            event.accept()
            return
        
        event.ignore()
        
        # box = QtWidgets.QMessageBox(parent=self.main_window)
        box = QtWidgets.QMessageBox(parent=self)
        box.setIcon(QtWidgets.QMessageBox.Question)
        box.setWindowTitle('Exit the application')
        box.setText('Session is unsaved. All the data will be lost when closing the application. '+
                    'Do you want to continue anyway?')
        box.setStandardButtons(QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
        buttonY = box.button(QtWidgets.QMessageBox.Yes)
        buttonN = box.button(QtWidgets.QMessageBox.No)
        box.setDefaultButton(buttonN)
        box.exec()
        button_response = box.clickedButton()

        if button_response==buttonY:
            event.accept()


class QVLine(QtWidgets.QFrame):
    """
    Vertical line for making a vertical separator.
    """
    def __init__(self):
        super(QVLine, self).__init__()
        self.setFrameShape(QtWidgets.QFrame.VLine)
        self.setFrameShadow(QtWidgets.QFrame.Sunken)


class NodeMovedCmd(QtGui.QUndoCommand):
    """
    Node moved command. (MODIFIED VERSION)

    Args:
        node (NodeGraphQt6.NodeObject): node.
        pos (tuple(float, float)): new node position.
        prev_pos (tuple(float, float)): previous node position.
        graph: ElectricalGraph intance.
    """

    def __init__(self, node, pos, prev_pos, graph):
        QtGui.QUndoCommand.__init__(self)
        self.node = node
        self.pos = pos
        self.prev_pos = prev_pos
        self.graph = graph
        if self.node.type_=='BusNode.BusNode':
            self.bus_index = self.node.get_property('bus_index')

    def undo(self):
        self.node.view.xy_pos = self.prev_pos
        self.node.model.pos = self.prev_pos
        if self.node.type_=='BusNode.BusNode':
            self.graph.net.bus.loc[self.bus_index, 'geo'] = f'{{"coordinates":[{self.prev_pos[0]: .2f},{-1*self.prev_pos[1]: .2f}], "type":"Point"}}'

    def redo(self):
        if self.pos == self.prev_pos:
            return
        self.node.view.xy_pos = self.pos
        self.node.model.pos = self.pos
        if self.node.type_=='BusNode.BusNode':
            self.graph.net.bus.loc[self.bus_index, 'geo'] = f'{{"coordinates":[{self.pos[0]: .2f},{-1*self.pos[1]: .2f}], "type":"Point"}}'


class StatusMessageUnsaved(QtWidgets.QWidget):
    """
    Widget for the satusbar.
    Shows a message when the latest changes are unsaved.
    """
    def __init__(self):
        super().__init__()
        
        self.setObjectName('unsaved_message')
        
        layout = QtWidgets.QHBoxLayout()
        icon_widget = qta.IconWidget('mdi6.circle', color='red')
        txt = QtWidgets.QLabel('Unsaved session')
        
        layout.addWidget(icon_widget)
        layout.addWidget(txt)
        
        self.setLayout(layout)


class StatusFileName(QtWidgets.QWidget):
    """
    Widget for the satusbar.
    Shows the file name in the status bar.
    """
    def __init__(self):
        super().__init__()
        
        self.setObjectName('file_name_status')
        
        layout = QtWidgets.QHBoxLayout()
        self.txt = QtWidgets.QLabel('<< UNSAVED FILE >>')

        # layout.addSpacerItem(QtWidgets.QSpacerItem(500, 5, hData=QtWidgets.QSizePolicy.Maximum))
        # layout.addStretch()
        # layout.addSpacerItem(QtWidgets.QSpacerItem(5, 5, hData=QtWidgets.QSizePolicy.Expanding))
        layout.addWidget(self.txt)
        
        self.setLayout(layout)

    def remove_name(self):
        """Remove the file name in the status bar."""
        self.txt.setText('')

    def set_name(self, name: str) -> None:
        """Set the file name in the satus bar."""
        self.txt.setText(name)



class PropertyChangedCmd(QtGui.QUndoCommand):
    """
    MODIFIED VERSION.
    
    Node property changed command.

    Args:
        node (NodeGraphQt6.NodeObject): node.
        name (str): node property name.
        value (object): node property value.
        graph (ElectricalGraph): graph reference.
    """

    def __init__(self, node, name, value):
        QtGui.QUndoCommand.__init__(self)
        
        if name == 'name':
            self.setText('renamed "{}" to "{}"'.format(node.name(), value))
        else:
            self.setText('property "{}:{}"'.format(node.name(), name))
        self.node = node
        self.name = name
        self.old_val = node.get_property(name)
        self.new_val = value
        self.graph = self.node.graph

    def set_node_prop(self, name, value):
        """
        updates the node view and model.
        """
        # set model data.
        model = self.node.model
        model.set_property(name, value)

        # set view data.
        view = self.node.view

        # view widgets.
        if hasattr(view, 'widgets') and name in view.widgets.keys():
            # check if previous value is identical to current value,
            # prevent signals from causing a infinite loop.
            if view.widgets[name].get_value() != value:
                view.widgets[name].set_value(value)

        # view properties.
        if name in view.properties.keys():
            # remap "pos" to "xy_pos" node view has pre-existing pos method.
            if name == 'pos':
                name = 'xy_pos'
            setattr(view, name, value)

    def undo(self):
        if self.old_val != self.new_val:
            self.set_node_prop(self.name, self.old_val)

            # emit property changed signal.
            graph = self.node.graph
            graph.property_changed.emit(self.node, self.name, self.old_val)
            
            # In case of 'name' changed:
            if self.node.type_=='BusNode.BusNode' and self.name=='name':
                bus_index = self.node.get_property('bus_index')
                self.graph.net.bus.loc[bus_index, 'name'] = self.old_val
            elif self.node.type_=='LineNode.LineNode' and self.name=='name':
                line_row = self.graph.net.line[self.graph.net.line['name']==self.new_val]
                if not line_row.empty:
                    line_index = line_row.index[0]
                    self.graph.net.line.loc[line_index, 'name'] = self.old_val
            elif self.node.type_=='StdLineNode.StdLineNode' and self.name=='name':
                line_row = self.graph.net.line[self.graph.net.line['name']==self.new_val]
                if not line_row.empty:
                    line_index = line_row.index[0]
                    self.graph.net.line.loc[line_index, 'name'] = self.old_val
            elif self.node.type_=='DCLineNode.DCLineNode' and self.name=='name':
                line_row = self.graph.net.dcline[self.graph.net.dcline['name']==self.new_val]
                if not line_row.empty:
                    line_index = line_row.index[0]
                    self.graph.net.dcline.loc[line_index, 'name'] = self.old_val
            elif self.node.type_=='ImpedanceNode.ImpedanceNode' and self.name=='name':
                impedance_row = self.graph.net.impedance[self.graph.net.impedance['name']==self.new_val]
                if not impedance_row.empty:
                    impedance_index = impedance_row.index[0]
                    self.graph.net.impedance.loc[impedance_index, 'name'] = self.old_val
            elif self.node.type_=='TrafoNode.TrafoNode' and self.name=='name':
                transformer_row = self.graph.net.trafo[self.graph.net.trafo['name']==self.new_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo.loc[transformer_index, 'name'] = self.old_val
            elif self.node.type_=='StdTrafoNode.StdTrafoNode' and self.name=='name':
                transformer_row = self.graph.net.trafo[self.graph.net.trafo['name']==self.new_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo.loc[transformer_index, 'name'] = self.old_val
            elif self.node.type_=='Trafo3wNode.Trafo3wNode' and self.name=='name':
                transformer_row = self.graph.net.trafo3w[self.graph.net.trafo3w['name']==self.new_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo3w.loc[transformer_index, 'name'] = self.old_val
            elif self.node.type_=='StdTrafo3wNode.StdTrafo3wNode' and self.name=='name':
                transformer_row = self.graph.net.trafo3w[self.graph.net.trafo3w['name']==self.new_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo3w.loc[transformer_index, 'name'] = self.old_val
            elif self.node.type_=='GenNode.GenNode' and self.name=='name':
                gen_row = self.graph.net.gen[self.graph.net.gen['name']==self.new_val]
                if not gen_row.empty:
                    gen_index = gen_row.index[0]
                    self.graph.net.gen.loc[gen_index, 'name'] = self.old_val
            elif self.node.type_=='SGenNode.SGenNode' and self.name=='name':
                gen_row = self.graph.net.sgen[self.graph.net.sgen['name']==self.new_val]
                if not gen_row.empty:
                    gen_index = gen_row.index[0]
                    self.graph.net.sgen.loc[gen_index, 'name'] = self.old_val
            elif self.node.type_=='ASGenNode.ASGenNode' and self.name=='name':
                gen_row = self.graph.net.asymmetric_sgen[self.graph.net.asymmetric_sgen['name']==self.new_val]
                if not gen_row.empty:
                    gen_index = gen_row.index[0]
                    self.graph.net.asymmetric_sgen.loc[gen_index, 'name'] = self.old_val
            elif self.node.type_=='ExtGridNode.ExtGridNode' and self.name=='name':
                grid_row = self.graph.net.ext_grid[self.graph.net.ext_grid['name']==self.new_val]
                if not grid_row.empty:
                    grid_index = grid_row.index[0]
                    self.graph.net.ext_grid.loc[grid_index, 'name'] = self.old_val
            elif self.node.type_=='LoadNode.LoadNode' and self.name=='name':
                load_row = self.graph.net.load[self.graph.net.load['name']==self.new_val]
                if not load_row.empty:
                    load_index = load_row.index[0]
                    self.graph.net.load.loc[load_index, 'name'] = self.old_val
            elif self.node.type_=='ALoadNode.ALoadNode' and self.name=='name':
                load_row = self.graph.net.asymmetric_load[self.graph.net.asymmetric_load['name']==self.new_val]
                if not load_row.empty:
                    load_index = load_row.index[0]
                    self.graph.net.asymmetric_load.loc[load_index, 'name'] = self.old_val
            elif self.node.type_=='ShuntNode.ShuntNode' and self.name=='name':
                shunt_row = self.graph.net.shunt[self.graph.net.shunt['name']==self.new_val]
                if not shunt_row.empty:
                    shunt_index = shunt_row.index[0]
                    self.graph.net.shunt.loc[shunt_index, 'name'] = self.old_val
            elif self.node.type_=='MotorNode.MotorNode' and self.name=='name':
                motor_row = self.graph.net.motor[self.graph.net.motor['name']==self.new_val]
                if not motor_row.empty:
                    motor_index = motor_row.index[0]
                    self.graph.net.motor.loc[motor_index, 'name'] = self.old_val
            elif self.node.type_=='WardNode.WardNode' and self.name=='name':
                ward_row = self.graph.net.ward[self.graph.net.ward['name']==self.new_val]
                if not ward_row.empty:
                    ward_index = ward_row.index[0]
                    self.graph.net.ward.loc[ward_index, 'name'] = self.old_val
            elif self.node.type_=='XWardNode.XWardNode' and self.name=='name':
                ward_row = self.graph.net.xward[self.graph.net.xward['name']==self.new_val]
                if not ward_row.empty:
                    ward_index = ward_row.index[0]
                    self.graph.net.xward.loc[ward_index, 'name'] = self.old_val
            elif self.node.type_=='StorageNode.StorageNode' and self.name=='name':
                storage_row = self.graph.net.storage[self.graph.net.storage['name']==self.new_val]
                if not storage_row.empty:
                    storage_index = storage_row.index[0]
                    self.graph.net.storage.loc[storage_index, 'name'] = self.old_val
            elif self.node.type_=='SwitchNode.SwitchNode' and self.name=='name':
                switch_row = self.graph.net.switch[self.graph.net.switch['name']==self.new_val]
                if not switch_row.empty:
                    switch_index = switch_row.index[0]
                    self.graph.net.switch.loc[switch_index, 'name'] = self.old_val
                    
            self.disable_case()  # In case of 'disable' change.

    def redo(self):
        if self.old_val != self.new_val:
            self.set_node_prop(self.name, self.new_val)

            # emit property changed signal.
            graph = self.node.graph
            graph.property_changed.emit(self.node, self.name, self.new_val)
            
            # In case of 'name' changed:
            if self.node.type_=='BusNode.BusNode' and self.name=='name':
                bus_index = self.node.get_property('bus_index')
                self.graph.net.bus.loc[bus_index, 'name'] = self.new_val
            elif self.node.type_=='LineNode.LineNode' and self.name=='name':
                line_row = self.graph.net.line[self.graph.net.line['name']==self.old_val]
                if not line_row.empty:
                    line_index = line_row.index[0]
                    self.graph.net.line.loc[line_index, 'name'] = self.new_val
            elif self.node.type_=='StdLineNode.StdLineNode' and self.name=='name':
                line_row = self.graph.net.line[self.graph.net.line['name']==self.old_val]
                if not line_row.empty:
                    line_index = line_row.index[0]
                    self.graph.net.line.loc[line_index, 'name'] = self.new_val
            elif self.node.type_=='DCLineNode.DCLineNode' and self.name=='name':
                line_row = self.graph.net.dcline[self.graph.net.dcline['name']==self.old_val]
                if not line_row.empty:
                    line_index = line_row.index[0]
                    self.graph.net.dcline.loc[line_index, 'name'] = self.new_val
            elif self.node.type_=='ImpedanceNode.ImpedanceNode' and self.name=='name':
                impedance_row = self.graph.net.impedance[self.graph.net.impedance['name']==self.old_val]
                if not impedance_row.empty:
                    impedance_index = impedance_row.index[0]
                    self.graph.net.impedance.loc[impedance_index, 'name'] = self.new_val
            elif self.node.type_=='TrafoNode.TrafoNode' and self.name=='name':
                transformer_row = self.graph.net.trafo[self.graph.net.trafo['name']==self.old_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo.loc[transformer_index, 'name'] = self.new_val
            elif self.node.type_=='StdTrafoNode.StdTrafoNode' and self.name=='name':
                transformer_row = self.graph.net.trafo[self.graph.net.trafo['name']==self.old_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo.loc[transformer_index, 'name'] = self.new_val
            elif self.node.type_=='Trafo3wNode.Trafo3wNode' and self.name=='name':
                transformer_row = self.graph.net.trafo3w[self.graph.net.trafo3w['name']==self.old_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo3w.loc[transformer_index, 'name'] = self.new_val
            elif self.node.type_=='StdTrafo3wNode.StdTrafo3wNode' and self.name=='name':
                transformer_row = self.graph.net.trafo3w[self.graph.net.trafo3w['name']==self.old_val]
                if not transformer_row.empty:
                    transformer_index = transformer_row.index[0]
                    self.graph.net.trafo3w.loc[transformer_index, 'name'] = self.new_val
            elif self.node.type_=='GenNode.GenNode' and self.name=='name':
                gen_row = self.graph.net.gen[self.graph.net.gen['name']==self.old_val]
                if not gen_row.empty:
                    gen_index = gen_row.index[0]
                    self.graph.net.gen.loc[gen_index, 'name'] = self.new_val
            elif self.node.type_=='SGenNode.SGenNode' and self.name=='name':
                gen_row = self.graph.net.sgen[self.graph.net.sgen['name']==self.old_val]
                if not gen_row.empty:
                    gen_index = gen_row.index[0]
                    self.graph.net.sgen.loc[gen_index, 'name'] = self.new_val
            elif self.node.type_=='ASGenNode.ASGenNode' and self.name=='name':
                gen_row = self.graph.net.asymmetric_sgen[self.graph.net.asymmetric_sgen['name']==self.old_val]
                if not gen_row.empty:
                    gen_index = gen_row.index[0]
                    self.graph.net.asymmetric_sgen.loc[gen_index, 'name'] = self.new_val
            elif self.node.type_=='ExtGridNode.ExtGridNode' and self.name=='name':
                grid_row = self.graph.net.ext_grid[self.graph.net.ext_grid['name']==self.old_val]
                if not grid_row.empty:
                    grid_index = grid_row.index[0]
                    self.graph.net.ext_grid.loc[grid_index, 'name'] = self.new_val
            elif self.node.type_=='LoadNode.LoadNode' and self.name=='name':
                load_row = self.graph.net.load[self.graph.net.load['name']==self.old_val]
                if not load_row.empty:
                    load_index = load_row.index[0]
                    self.graph.net.load.loc[load_index, 'name'] = self.new_val
            elif self.node.type_=='ALoadNode.ALoadNode' and self.name=='name':
                load_row = self.graph.net.asymmetric_load[self.graph.net.asymmetric_load['name']==self.old_val]
                if not load_row.empty:
                    load_index = load_row.index[0]
                    self.graph.net.asymmetric_load.loc[load_index, 'name'] = self.new_val
            elif self.node.type_=='ShuntNode.ShuntNode' and self.name=='name':
                shunt_row = self.graph.net.shunt[self.graph.net.shunt['name']==self.old_val]
                if not shunt_row.empty:
                    shunt_index = shunt_row.index[0]
                    self.graph.net.shunt.loc[shunt_index, 'name'] = self.new_val
            elif self.node.type_=='MotorNode.MotorNode' and self.name=='name':
                motor_row = self.graph.net.motor[self.graph.net.motor['name']==self.old_val]
                if not motor_row.empty:
                    motor_index = motor_row.index[0]
                    self.graph.net.motor.loc[motor_index, 'name'] = self.new_val
            elif self.node.type_=='WardNode.WardNode' and self.name=='name':
                ward_row = self.graph.net.ward[self.graph.net.ward['name']==self.old_val]
                if not ward_row.empty:
                    ward_index = ward_row.index[0]
                    self.graph.net.ward.loc[ward_index, 'name'] = self.new_val
            elif self.node.type_=='XWardNode.XWardNode' and self.name=='name':
                ward_row = self.graph.net.xward[self.graph.net.xward['name']==self.old_val]
                if not ward_row.empty:
                    ward_index = ward_row.index[0]
                    self.graph.net.xward.loc[ward_index, 'name'] = self.new_val
            elif self.node.type_=='StorageNode.StorageNode' and self.name=='name':
                storage_row = self.graph.net.storage[self.graph.net.storage['name']==self.old_val]
                if not storage_row.empty:
                    storage_index = storage_row.index[0]
                    self.graph.net.storage.loc[storage_index, 'name'] = self.new_val
            elif self.node.type_=='SwitchNode.SwitchNode' and self.name=='name':
                switch_row = self.graph.net.switch[self.graph.net.switch['name']==self.old_val]
                if not switch_row.empty:
                    switch_index = switch_row.index[0]
                    self.graph.net.switch.loc[switch_index, 'name'] = self.new_val
            
            self.disable_case()  # In case of 'disable' change.
                    
    def disable_case(self):
        if self.node.type_=='BusNode.BusNode' and self.name=='disabled':
            bus_index = self.node.get_property('bus_index')
            self.graph.net.bus.loc[bus_index, 'in_service'] ^= True
        elif self.node.type_=='BusDCNode.BusDCNode' and self.name=='disabled':
            bus_index = self.node.get_property('bus_index')
            self.graph.net.bus_dc.loc[bus_index, 'in_service'] ^= True
        elif self.node.type_=='LineNode.LineNode' and self.name=='disabled':
            line_row = self.graph.net.line[self.graph.net.line['name']==self.node.name()]
            if not line_row.empty:
                line_index = line_row.index[0]
                self.graph.net.line.loc[line_index, 'in_service'] ^= True
        elif self.node.type_=='StdLineNode.StdLineNode' and self.name=='disabled':
            line_row = self.graph.net.line[self.graph.net.line['name']==self.node.name()]
            if not line_row.empty:
                line_index = line_row.index[0]
                self.graph.net.line.loc[line_index, 'in_service'] ^= True
        elif self.node.type_=='DCLineNode.DCLineNode' and self.name=='disabled':
            line_row = self.graph.net.dcline[self.graph.net.dcline['name']==self.node.name()]
            if not line_row.empty:
                line_index = line_row.index[0]
                self.graph.net.dcline.loc[line_index, 'in_service'] ^= True
        elif self.node.type_=='ImpedanceNode.ImpedanceNode' and self.name=='disabled':
            impedance_row = self.graph.net.impedance[self.graph.net.impedance['name']==self.node.name()]
            if not impedance_row.empty:
                impedance_index = impedance_row.index[0]
                self.graph.net.impedance.loc[impedance_index, 'in_service'] ^= True
        elif self.node.type_=='TrafoNode.TrafoNode' and self.name=='disabled':
            trafo_row = self.graph.net.trafo[self.graph.net.trafo['name']==self.node.name()]
            if not trafo_row.empty:
                transformer_index = trafo_row.index[0]
                self.graph.net.trafo.loc[transformer_index, 'in_service'] ^= True
        elif self.node.type_=='StdTrafoNode.StdTrafoNode' and self.name=='disabled':
            trafo_row = self.graph.net.trafo[self.graph.net.trafo['name']==self.node.name()]
            if not trafo_row.empty:
                transformer_index = trafo_row.index[0]
                self.graph.net.trafo.loc[transformer_index, 'in_service'] ^= True
        elif self.node.type_=='Trafo3wNode.Trafo3wNode' and self.name=='disabled':
            trafo_row = self.graph.net.trafo3w[self.graph.net.trafo3w['name']==self.node.name()]
            if not trafo_row.empty:
                transformer_index = trafo_row.index[0]
                self.graph.net.trafo3w.loc[transformer_index, 'in_service'] ^= True
        elif self.node.type_=='StdTrafo3wNode.StdTrafo3wNode' and self.name=='disabled':
            trafo_row = self.graph.net.trafo3w[self.graph.net.trafo3w['name']==self.node.name()]
            if not trafo_row.empty:
                transformer_index = trafo_row.index[0]
                self.graph.net.trafo3w.loc[transformer_index, 'in_service'] ^= True
        elif self.node.type_=='GenNode.GenNode' and self.name=='disabled':
            gen_row = self.graph.net.gen[self.graph.net.gen['name']==self.node.name()]
            if not gen_row.empty:
                gen_index = gen_row.index[0]
                self.graph.net.gen.loc[gen_index, 'in_service'] ^= True
        elif self.node.type_=='SGenNode.SGenNode' and self.name=='disabled':
            gen_row = self.graph.net.sgen[self.graph.net.sgen['name']==self.node.name()]
            if not gen_row.empty:
                gen_index = gen_row.index[0]
                self.graph.net.sgen.loc[gen_index, 'in_service'] ^= True
        elif self.node.type_=='ASGenNode.ASGenNode' and self.name=='disabled':
            gen_row = self.graph.net.asymmetric_sgen[self.graph.net.asymmetric_sgen['name']==self.node.name()]
            if not gen_row.empty:
                gen_index = gen_row.index[0]
                self.graph.net.asymmetric_sgen.loc[gen_index, 'in_service'] ^= True
        elif self.node.type_=='ExtGridNode.ExtGridNode' and self.name=='disabled':
            grid_row = self.graph.net.ext_grid[self.graph.net.ext_grid['name']==self.node.name()]
            if not grid_row.empty:
                grid_index = grid_row.index[0]
                self.graph.net.ext_grid.loc[grid_index, 'in_service'] ^= True
        elif self.node.type_=='LoadNode.LoadNode' and self.name=='disabled':
            load_row = self.graph.net.load[self.graph.net.load['name']==self.node.name()]
            if not load_row.empty:
                load_index = load_row.index[0]
                self.graph.net.load.loc[load_index, 'in_service'] ^= True
        elif self.node.type_=='ALoadNode.ALoadNode' and self.name=='disabled':
            load_row = self.graph.net.asymmetric_load[self.graph.net.asymmetric_load['name']==self.node.name()]
            if not load_row.empty:
                load_index = load_row.index[0]
                self.graph.net.asymmetric_load.loc[load_index, 'in_service'] ^= True
        elif self.node.type_=='ShuntNode.ShuntNode' and self.name=='disabled':
            shunt_row = self.graph.net.shunt[self.graph.net.shunt['name']==self.node.name()]
            if not shunt_row.empty:
                shunt_index = shunt_row.index[0]
                self.graph.net.shunt.loc[shunt_index, 'in_service'] ^= True
        elif self.node.type_=='MotorNode.MotorNode' and self.name=='disabled':
            motor_row = self.graph.net.motor[self.graph.net.motor['name']==self.node.name()]
            if not motor_row.empty:
                motor_index = motor_row.index[0]
                self.graph.net.motor.loc[motor_index, 'in_service'] ^= True
        elif self.node.type_=='WardNode.WardNode' and self.name=='disabled':
            ward_row = self.graph.net.ward[self.graph.net.ward['name']==self.node.name()]
            if not ward_row.empty:
                ward_index = ward_row.index[0]
                self.graph.net.ward.loc[ward_index, 'in_service'] ^= True
        elif self.node.type_=='XWardNode.XWardNode' and self.name=='disabled':
            ward_row = self.graph.net.xward[self.graph.net.xward['name']==self.node.name()]
            if not ward_row.empty:
                ward_index = ward_row.index[0]
                self.graph.net.xward.loc[ward_index, 'in_service'] ^= True
        elif self.node.type_=='StorageNode.StorageNode' and self.name=='disabled':
            storage_row = self.graph.net.storage[self.graph.net.storage['name']==self.node.name()]
            if not storage_row.empty:
                storage_index = storage_row.index[0]
                self.graph.net.storage.loc[storage_index, 'in_service'] ^= True
        elif self.node.type_=='SVCNode.SVCNode' and self.name=='disabled':
            svc_row = self.graph.net.svc[self.graph.net.svc['name']==self.node.name()]
            if not svc_row.empty:
                svc_index = svc_row.index[0]
                self.graph.net.svc.loc[svc_index, 'in_service'] ^= True
        elif self.node.type_=='SSCNode.SSCNode' and self.name=='disabled':
            ssc_row = self.graph.net.ssc[self.graph.net.ssc['name']==self.node.name()]
            if not ssc_row.empty:
                ssc_index = ssc_row.index[0]
                self.graph.net.ssc.loc[ssc_index, 'in_service'] ^= True
        elif self.node.type_=='TCSCNode.TCSCNode' and self.name=='disabled':
            tcsc_row = self.graph.net.tcsc[self.graph.net.tcsc['name']==self.node.name()]
            if not tcsc_row.empty:
                tcsc_index = tcsc_row.index[0]
                self.graph.net.tcsc.loc[tcsc_index, 'in_service'] ^= True
        elif self.node.type_=='VSCNode.VSCNode' and self.name=='disabled':
            vsc_row = self.graph.net.vsc[self.graph.net.vsc['name']==self.node.name()]
            if not vsc_row.empty:
                vsc_index = vsc_row.index[0]
                self.graph.net.vsc.loc[vsc_index, 'in_service'] ^= True


def return_config(app_root_dir):
    """
    Checks if the config file exists and, in that case, returns
    the configparser as a first output.
    If no config file or directory exists, this function creates one
    from a copy of the default config file. It does the same when
    the config file exists, but it doesn't have the proper sections
    and options.
    
    Rertuns the config file path as a second argument.
    
    * app_root_dir: Root directory of the application
    
    Returns:
    
    - First output: the configparser
    - Second output: the config file path
    """
    config_dir = user_config_dir('electricalsim')
    config_file_path = os.path.join(config_dir, 'config.ini')
    config = configparser.ConfigParser()
    config_default = configparser.ConfigParser()
    config_default.read(os.path.join(app_root_dir, 'config.ini'))
    if not os.path.exists(config_file_path):
        if not os.path.exists(config_dir):
            os.makedirs(config_dir)
        config = config_default
        with open(config_file_path, 'w') as f:
            config.write(f)
    else:
        config.read(config_file_path)
        for section in config_default.sections():
            if not config.has_section(section):
                config = config_default
                with open(config_file_path, 'w') as f:
                    config.write(f)
                break
            else:
                options_default = sorted(list(config_default[section].keys()))
                options = sorted(list(config[section].keys()))
                if options_default!=options:
                    config = config_default
                    with open(config_file_path, 'w') as f:
                        config.write(f)
                    break
                
    return config, config_file_path


def four_ports_on_buses(node):
    """
    Change port positions in a bus node.
    """
    current_width = node.get_property('width')
    current_height = node.get_property('height')

    con_outs = node.connected_output_nodes()
    output_ports = list(con_outs.keys())

    if output_ports[0].view.pos().x() != output_ports[1].view.pos().x():
        return
    output_port = output_ports[0]
    pos = output_port.view.pos()
    current_x = pos.x()
    current_y = pos.y()
    pos.setY(current_y + current_height/2)
    pos.setX(current_x - current_width/2)
    output_port.view.setPos(pos)

    output_port2 = output_ports[1]
    pos = output_port2.view.pos()
    current_y = pos.y()
    pos.setY(current_y - current_height/4 - PortEnum.SIZE.value/1.8/2)
    output_port2.view.setPos(pos)

    con_ins = node.connected_input_nodes()
    input_ports = list(con_ins.keys())

    input_port = input_ports[0]
    pos = input_port.view.pos()
    current_x = pos.x()
    current_y = pos.y()
    pos.setX(current_x + current_width/2)
    pos.setY(current_y - current_height/4 - current_height/3)
    input_port.view.setPos(pos)

    input_port2 = input_ports[1]
    pos = input_port2.view.pos()
    current_y = pos.y()
    pos.setY(current_y - current_height/4 - PortEnum.SIZE.value/1.8/2)
    input_port2.view.setPos(pos)


def check_new_version():
    """
    Checks for available program updates. Returns a first argument True if so,
    and False otherwise. The second argument is the latest version available.
    The first output argument is None if there is a connection problem.
    """
    import requests  # lazy import

    url = 'https://pypi.org/pypi/electricalsim/json'
    try:
        response = requests.get(url)
        if response.status_code == 200:
            latest_version = response.json()["info"]["version"]
            if latest_version != VERSION:
                return True, latest_version
            else:
                return False, latest_version
        else:
            return None, VERSION
    except requests.exceptions.ConnectionError:
        return None, VERSION
    

def open_egs_website():
    """
    Open the EGS website in the browser.
    """
    QtGui.QDesktopServices.openUrl('https://github.com/aloytag/electrical-grid-simulator')


def open_pandapower_documentation():
    """
    Open the Pandapower documentation website in the browser.
    """
    QtGui.QDesktopServices.openUrl('https://pandapower.readthedocs.io/en/stable/')


def open_shortcuts():
    """
    Open the list of shortcuts in the EGS website.
    """
    QtGui.QDesktopServices.openUrl('https://github.com/aloytag/electrical-grid-simulator/tree/main?tab=readme-ov-file#shortcuts')


def open_power_flow_documentation():
    """
    Open the Power Flow documentation in the Pandapower online help.
    """
    QtGui.QDesktopServices.openUrl('https://pandapower.readthedocs.io/en/stable/powerflow.html')


def open_components_documentation():
    """
    Open the Pandapower online documentation for the network components.
    """
    QtGui.QDesktopServices.openUrl('https://pandapower.readthedocs.io/en/stable/elements.html')

def add_opening_animation(dialog, pos_final, size_ratio=0.4, pos_init=None,
                          duration=400):
    """
    Adds an opening animation to a dialog: the dialog grows from a
    scaled-down copy of its final size and moves from pos_init (or from
    behind its final position) to pos_final, while fading in from fully
    transparent.

    All three properties (size, pos, window opacity) run in parallel with a
    Windows-restore-style ease-out curve: fast start, decelerating landing.

    Returns the modified dialog.
    """
    size_final = dialog.size()
    size_init = size_final * size_ratio
    dialog.anim = QtCore.QPropertyAnimation(dialog, b"size")
    dialog.anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)
    dialog.anim.setStartValue(size_init)
    dialog.anim.setEndValue(size_final)
    dialog.anim.setDuration(duration)

    if pos_init is None:
        pos_init = pos_final + QtCore.QPoint((size_final.width() - size_init.width())/2,
                                             (size_final.height() - size_init.height())/2)
    dialog.anim2 = QtCore.QPropertyAnimation(dialog, b"pos")
    dialog.anim2.setEasingCurve(QtCore.QEasingCurve.OutCubic)
    dialog.anim2.setStartValue(pos_init)
    dialog.anim2.setEndValue(pos_final)
    dialog.anim2.setDuration(duration)

    dialog.anim3 = QtCore.QPropertyAnimation(dialog, b"windowOpacity")
    dialog.anim3.setEasingCurve(QtCore.QEasingCurve.InOutCubic)
    dialog.anim3.setStartValue(0.0)
    dialog.anim3.setEndValue(1.0)
    dialog.anim3.setDuration(duration + 300)

    dialog.anim_group = QtCore.QParallelAnimationGroup()
    dialog.anim_group.addAnimation(dialog.anim)
    dialog.anim_group.addAnimation(dialog.anim2)
    dialog.anim_group.addAnimation(dialog.anim3)
    dialog.anim_group.start()

    return dialog


def add_page_fade(widget, duration=250, slide_px=28):
    """
    Fades a QToolBox page (or any widget) in with a short opacity
    animation, sliding it slide_px points from the right (the fade alone
    is imperceptible over the toolbox's dark background). The effect is
    removed when finished so the widget keeps rendering normally (an
    opacity effect would force a pixmap-based render path permanently).

    A fade already in progress on the same widget is stopped and cleaned
    up first, so rapid page switches never stack effects.

    Returns the modified widget.
    """
    previous = widget.graphicsEffect()
    if previous is not None:
        anim = getattr(widget, '_page_fade_anim', None)
        if anim is not None:
            anim.stop()
        widget.setGraphicsEffect(None)

    pos_final = widget.pos()

    effect = QtWidgets.QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    anim = QtCore.QPropertyAnimation(effect, b"opacity")
    anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setDuration(duration)

    pos_anim = QtCore.QPropertyAnimation(widget, b"pos")
    pos_anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)
    pos_anim.setStartValue(pos_final + QtCore.QPoint(slide_px, 0))
    pos_anim.setEndValue(pos_final)
    pos_anim.setDuration(duration)

    group = QtCore.QParallelAnimationGroup(widget)
    group.addAnimation(anim)
    group.addAnimation(pos_anim)
    group.finished.connect(
        lambda: (widget.setGraphicsEffect(None), widget.move(pos_final)))
    widget._page_fade_anim = group
    group.start()

    return widget


def add_diag_animation(dialog, parent=None, clicked_pos=None):
    """
    Adds an opening animation to a dialog.

    Returns the modified dialog.
    """
    dialog.setParent(parent)
    dialog.setModal(True)
    dialog.setWindowFlags(QtCore.Qt.FramelessWindowHint)
    dialog.btn_close.setIcon(qta.icon('mdi6.close'))

    # Adding transparency and shadow...
    dialog.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
    effect = QtWidgets.QGraphicsDropShadowEffect(parent=dialog)
    effect.setBlurRadius(30)
    effect.setColor(QtGui.QColor(0, 0, 0, 160))
    effect.setOffset(0)
    dialog.setGraphicsEffect(effect)

    # Opening animation: grow, move to the center of the parent, fade in.
    pos_final = parent.centralwidget.geometry().center() - dialog.rect().center()
    if clicked_pos is None:
        return add_opening_animation(dialog, pos_final, size_ratio=0.4)
    size_init = dialog.size() * 0.4
    pos_init = clicked_pos - QtCore.QPoint(0, size_init.height()/2)
    return add_opening_animation(dialog, pos_final, size_ratio=0.4,
                                 pos_init=pos_init)
