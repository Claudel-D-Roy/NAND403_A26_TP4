from PySide6.QtWidgets import (
  QWidget, 
  QVBoxLayout, 
  QGroupBox,
  QLabel,
  QSpinBox,
  QGridLayout,
  QPushButton)

class ExportUI(QWidget):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Export")
        self.setMinimumWidth(400)
        self.build_ui()


    def build_ui(self):
        pass