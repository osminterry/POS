# package/views/dialogo_metodo_pago.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QMessageBox

from package.ui_compiled.dialogo_metodo_pago_ui import Ui_DialogoMetodoPago

class DialogoMetodoPago(QDialog, Ui_DialogoMetodoPago):
    def __init__(self, parent=None, id=None, nombre="", orden=0):
        super().__init__(parent)
        self.setupUi(self)
        self.id = id
        self.setWindowTitle("Nuevo método de pago" if id is None else "Editar método de pago")
        
        # Cargar datos si es edición
        if id is not None:
            self.txt_nombre.setText(nombre)
            self.spin_orden.setValue(orden)
            # Por defecto activo, pero podríamos obtener el estado real desde la BD si se pasa
            self.chk_activo.setChecked(True)
        else:
            self.chk_activo.setChecked(True)

        # Conectar botones manualmente
        self.btn_ok.clicked.connect(self.validar_y_aceptar)
        self.btn_cancel.clicked.connect(self.reject)

    def validar_y_aceptar(self):
        nombre = self.txt_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Validación", "El nombre es obligatorio.")
            return
        # Guardar en atributos para que la ventana principal los recupere
        self.nombre_ret = nombre
        self.orden_ret = self.spin_orden.value()
        self.activo_ret = 1 if self.chk_activo.isChecked() else 0
        self.accept()