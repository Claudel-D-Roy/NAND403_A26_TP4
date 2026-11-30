from maya import OpenMayaUI as omui
from maya import cmds
from shiboken6 import wrapInstance
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QGroupBox,
    QLabel,
    QGridLayout,
    QPushButton,
    QLineEdit,
    QCheckBox)

def maya_main_window():
    pointer = omui.MQtUtil.mainWindow()
    return wrapInstance(int(pointer), QWidget)


class ExportUI(QWidget):

    def __init__(self):
        super().__init__(maya_main_window())
        self.setWindowTitle("Export Tool")
        self.setWindowFlags(Qt.WindowType.Window) 
        self.setMinimumWidth(400)
        self.build_ui()

        self.last_mesh_prefix = ""
        self.last_texture_prefix = ""

    STATES = {
        "idle":  ("•", "#888888"),
        "ok":    ("✔", "#4caf50"),
        "warn":  ("⚠", "#ff9800"),
        "error": ("✖", "#f44336"),
    }


    def build_ui(self):
        main_layout = QVBoxLayout(self)

    #------------------------------------------------------------------------------
        group_naming = QGroupBox("Naming")
        grid_naming = QGridLayout(group_naming)

        self.label_prefix_mesh = QLabel("Mesh Prefix")
        self.checkbox_prefix_mesh = QCheckBox()
        self.edit_prefix_mesh = QLineEdit("SM_")

        self.label_prefix_texture = QLabel("Texture Prefix")
        self.checkbox_prefix_texture = QCheckBox()
        self.edit_prefix_texture = QLineEdit("M_")

        grid_naming.addWidget(self.checkbox_prefix_mesh, 0, 0)
        grid_naming.addWidget(self.label_prefix_mesh, 0, 1)
        grid_naming.addWidget(self.edit_prefix_mesh, 0, 2)
        
        grid_naming.addWidget(self.checkbox_prefix_texture, 1, 0)
        grid_naming.addWidget(self.label_prefix_texture, 1, 1)
        grid_naming.addWidget(self.edit_prefix_texture, 1, 2)

        grid_naming.setColumnStretch(2,1)

        main_layout.addWidget(group_naming)
        
        self.checkbox_prefix_mesh.toggled.connect(self.on_mesh_toggled)
        self.edit_prefix_mesh.textChanged.connect(self.on_mesh_text_changed)

        self.checkbox_prefix_texture.stateChanged.connect(self.on_state_changed)
        self.on_state_changed() 
    #------------------------------------------------------------------------------

    #------------------------------------------------------------------------------
        group_preparation = QGroupBox("Preparation")

        self.label_freeze = QLabel("Freeze Transforms")
        self.button_freeze = QPushButton("Apply")
        self.button_freeze.clicked.connect(self.apply_freeze)
       
        grid_preparation = QGridLayout(group_preparation)

        grid_preparation.addWidget(self.label_freeze, 0, 0)
        grid_preparation.addWidget(self.button_freeze, 0, 1)

        main_layout.addWidget(group_preparation)
    #------------------------------------------------------------------------------

    #------------------------------------------------------------------------------
        self.rows = {}
        spec = [("ngon", "N-gons", "Select"),
                ("uv", "UVs", "Smart UV"),
                ("normals", "Normals", "Fix")]

        group_validation = QGroupBox("Validation")
        layout_validation = QVBoxLayout(group_validation)
        grid_validation = QGridLayout(group_validation)
        
        self.button_analyze = QPushButton("Analyze")
        self.button_analyze.clicked.connect(self.apply_analyze)
        layout_validation.addWidget(self.button_analyze)

        self.results = QWidget(self)

        for result, (key, title, action) in enumerate(spec):

            icon = QLabel("•")
            icon.setFixedWidth(20)
            info = QLabel("Waiting for analysis")
            btn = QPushButton(action)

            grid_validation.addWidget(icon, result, 0)
            grid_validation.addWidget(QLabel(title), result, 1)
            grid_validation.addWidget(info, result, 2)
            grid_validation.addWidget(btn, result, 3)

            self.rows[key] = icon, info, btn

        self.results.setEnabled(False)
        layout_validation.addWidget(self.results)
        main_layout.addWidget(group_validation)
    #------------------------------------------------------------------------------

    #------------------------------------------------------------------------------
        self.button_export = QPushButton('Export')
        self.button_export.setMinimumHeight(36)
        self.button_export.setEnabled(False)

        self.button_export.clicked.connect(self.export)
    #------------------------------------------------------------------------------
        




    
        
    
#TODO must have something selected, if not, error. The freeze transform. The analyze, the normalize, the uv, the highlight of the ngone and the export to fbx






    #-----------------------Naming-Mesh------------------------------------------
    def on_state_changed(self):
        mesh_on = self.checkbox_prefix_mesh.isChecked()
        self.label_prefix_mesh.setEnabled(mesh_on)
        self.edit_prefix_mesh.setEnabled(mesh_on)

        texture_on = self.checkbox_prefix_texture.isChecked()
        self.label_prefix_texture.setEnabled(texture_on)
        self.edit_prefix_texture.setEnabled(texture_on)

    def change_prefix(self, node_type, old, new):
        for obj in cmds.ls(selection=True, type=node_type):
            name = obj[len(old):] if obj.startswith(old) else obj
            cmds.rename(obj, new + name)

    def on_mesh_toggled(self, checked):
        self.on_state_changed()
        text = self.edit_prefix_mesh.text()
        if checked:
            self.change_prefix("transform", "", text)
            self.last_mesh_prefix = text
        else:
            self.change_prefix("transform", self.last_mesh_prefix, "")
            self.last_mesh_prefix = ""

    def on_mesh_text_changed(self, text):
        if self.checkbox_prefix_mesh.isChecked():
            self.change_prefix("transform", self.last_mesh_prefix, text)
            self.last_mesh_prefix = text
    #------------------------------------------------------------------------------

    #----------------------Naming-Materials----------------------------------------
    def get_materials(self): #A checker
        materials = set()
        for obj in cmds.ls(selection=True, long=True):
            shapes = cmds.listRelatives(obj, allDescendents=True, type="mesh", fullPath=True) or []
            if cmds.nodeType(obj) == "mesh":
                shapes.append(obj)
            if not shapes: #important
                continue
            for sg in set(cmds.listConnections(shapes, type="shadingEngine") or []):
                materials.update(cmds.listConnections(sg + ".surfaceShader", source=True, destination=False) or [])
            #pas les lamberts ni les autres nodes
        default_nodes = cmds.ls(list(materials), defaultNodes=True) if materials else []
        return [m for m in materials if m not in default_nodes]

    def rename_materials(self):
        if not self.checkbox_prefix_texture.isChecked():
            return
        prefix = self.edit_prefix_texture.text()
        for mat in self.get_materials(): #Evite doublons
            if not mat.startswith(prefix):
                cmds.rename(mat, prefix + mat)
    #-----------------------------------------------------------------------------
    
    #--------------------Freeze-Transform-----------------------------------------
    def apply_freeze(self):
        objects = cmds.ls(selection=True, type="transform")
        if not objects:
            cmds.warning("Select at least one object to freeze.")
            return
        cmds.makeIdentity(objects, apply=True, translate=True, rotate=True, scale=True, normal=0)
    #-----------------------------------------------------------------------------

    
    def apply_analyze(self):
        self.results.setEnabled(True) #todo

    def export(self):
        self.rename_materials() 
        #todo