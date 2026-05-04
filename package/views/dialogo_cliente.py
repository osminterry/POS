import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QMessageBox
from package.ui_compiled.dialogo_cliente_ui import Ui_DialogoCliente

class DialogoCliente(QDialog, Ui_DialogoCliente):
    def __init__(self, parent=None, cliente=None):
        super().__init__(parent)
        self.setupUi(self)
        self.cliente = cliente
        self.datos_cliente = {}

        if cliente is None:
            self.setWindowTitle("Nuevo cliente")
            self.spin_puntos.setEnabled(False)  # Los puntos se asignan automáticamente (0)
            self.spin_puntos.setValue(0)
        else:
            self.setWindowTitle("Editar cliente")
            self.cargar_datos_cliente()
            # En edición, permitir modificar puntos? Por ahora sí, pero podría ser solo lectura.
            # Lo dejamos habilitado.

        self.buttonBox.accepted.connect(self.validar_y_aceptar)
        self.buttonBox.rejected.connect(self.reject)

    def cargar_datos_cliente(self):
        self.txt_nombre.setText(self.cliente['nombre'] or '')
        self.txt_apellidos.setText(self.cliente['apellidos'] or '')
        self.txt_telefono.setText(self.cliente['telefono'] or '')
        self.txt_email.setText(self.cliente['email'] or '')
        self.txt_direccion.setText(self.cliente['direccion'] or '')
        self.spin_puntos.setValue(self.cliente['puntos'] or 0)

    def validar_y_aceptar(self):
        nombre = self.txt_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Validación", "El nombre es obligatorio.")
            return

        self.datos_cliente = {
            'nombre': nombre,
            'apellidos': self.txt_apellidos.text().strip() or None,
            'telefono': self.txt_telefono.text().strip() or None,
            'email': self.txt_email.text().strip() or None,
            'direccion': self.txt_direccion.text().strip() or None,
            'puntos': self.spin_puntos.value()
        }
        if self.cliente and self.cliente.get('id'):
            self.datos_cliente['id'] = self.cliente['id']

        self.accept()