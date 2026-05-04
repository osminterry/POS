# package/views/dialogo_configuracion.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QTextEdit, QPushButton, QMessageBox, QHBoxLayout
from modules.configuracion import Configuracion

class DialogoConfiguracion(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Datos del negocio")
        self.resize(400, 300)

        self.config = Configuracion()
        self.datos = self.config.obtener_configuracion()

        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.txt_nombre = QLineEdit()
        self.txt_nombre.setText(self.datos.get('nombre_negocio', ''))
        form.addRow("Nombre del negocio:", self.txt_nombre)

        self.txt_direccion = QLineEdit()
        self.txt_direccion.setText(self.datos.get('direccion_negocio', ''))
        form.addRow("Dirección:", self.txt_direccion)

        self.txt_telefono = QLineEdit()
        self.txt_telefono.setText(self.datos.get('telefono_negocio', ''))
        form.addRow("Teléfono:", self.txt_telefono)

        self.txt_mensaje = QTextEdit()
        self.txt_mensaje.setPlainText(self.datos.get('mensaje_ticket', ''))
        self.txt_mensaje.setMaximumHeight(80)
        form.addRow("Mensaje en ticket:", self.txt_mensaje)

        layout.addLayout(form)

        btn_layout = QHBoxLayout()
        btn_guardar = QPushButton("Guardar")
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar.clicked.connect(self.guardar)
        btn_cancelar.clicked.connect(self.reject)
        btn_layout.addWidget(btn_guardar)
        btn_layout.addWidget(btn_cancelar)
        layout.addLayout(btn_layout)

    def guardar(self):
        nombre = self.txt_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Validación", "El nombre del negocio es obligatorio.")
            return

        try:
            self.config.actualizar_configuracion(
                nombre,
                self.txt_direccion.text().strip(),
                self.txt_telefono.text().strip(),
                self.txt_mensaje.toPlainText().strip()
            )
            QMessageBox.information(self, "Éxito", "Datos guardados correctamente.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo guardar: {str(e)}")

    def closeEvent(self, event):
        self.config.cerrar()
        event.accept()