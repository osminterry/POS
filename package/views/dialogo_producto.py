import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QMessageBox
from package.ui_compiled.dialogo_producto_ui import Ui_DialogoProducto
from modules.productos import Productos
from modules.lotes import Lotes
from modules.productos import Proveedores

class DialogoProducto(QDialog, Ui_DialogoProducto):
    def __init__(self, parent=None, producto=None):
        super().__init__(parent)
        self.setupUi(self)

        self.producto = producto
        self.controller_productos = Productos()
        self.controller_lotes = Lotes()
        self.controller_proveedores = Proveedores()

        self.datos_producto = {}
        self.datos_lote = None

        self.cargar_proveedores()

        if producto is not None:
            self.setWindowTitle("Editar producto")
            self.cargar_datos_producto()
        else:
            self.setWindowTitle("Nuevo producto")
            self.spin_stock_minimo.setValue(5)
            self.chk_activo.setChecked(True)

        # Conexiones directas (sin complicaciones)
        self.btn_aceptar.clicked.connect(self.validar_y_aceptar)
        self.btn_cancelar.clicked.connect(self.reject)

    def cargar_proveedores(self):
        try:
            proveedores = self.controller_proveedores.obtener_todos_activos()
            self.cmb_proveedor.clear()
            self.cmb_proveedor.addItem("-- Seleccione un proveedor --", None)
            for p in proveedores:
                self.cmb_proveedor.addItem(p['nombre'], p['id'])

            id_generico = self.controller_proveedores.obtener_id_proveedor_generico()
            if id_generico:
                index = self.cmb_proveedor.findData(id_generico)
                if index >= 0:
                    self.cmb_proveedor.setCurrentIndex(index)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar proveedores:\n{str(e)}")

    def cargar_datos_producto(self):
        self.txt_nombre.setText(self.producto['nombre'])
        self.txt_codigo.setText(self.producto['codigo_barras'] or '')
        self.txt_categoria.setText(self.producto['categoria'] or '')
        self.txt_descripcion.setPlainText(self.producto['descripcion'] or '')
        self.spin_precio_venta.setValue(self.producto['precio_venta'])
        self.spin_stock_minimo.setValue(self.producto['stock_minimo'])
        self.chk_activo.setChecked(bool(self.producto['activo']))

        if self.producto.get('proveedor_id'):
            index = self.cmb_proveedor.findData(self.producto['proveedor_id'])
            if index >= 0:
                self.cmb_proveedor.setCurrentIndex(index)

        self.groupBox_lote.setEnabled(False)

    def validar_y_aceptar(self):
        nombre = self.txt_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Validación", "El nombre del producto es obligatorio.")
            return

        precio_venta = self.spin_precio_venta.value()
        if precio_venta <= 0:
            QMessageBox.warning(self, "Validación", "El precio de venta debe ser mayor a cero.")
            return

        if self.producto is None:
            if self.spin_cantidad.value() <= 0:
                QMessageBox.warning(self, "Validación", "La cantidad inicial debe ser mayor a cero.")
                return
            if self.spin_precio_compra.value() <= 0:
                QMessageBox.warning(self, "Validación", "El precio de compra debe ser mayor a cero.")
                return
            if self.cmb_proveedor.currentData() is None:
                QMessageBox.warning(self, "Validación", "Debe seleccionar un proveedor para el lote.")
                return

        self.datos_producto = {
            'nombre': nombre,
            'codigo_barras': self.txt_codigo.text().strip() or None,
            'descripcion': self.txt_descripcion.toPlainText().strip() or None,
            'categoria': self.txt_categoria.text().strip() or None,
            'precio_compra': None,
            'precio_venta': precio_venta,
            'stock_minimo': self.spin_stock_minimo.value(),
            'proveedor_id': self.cmb_proveedor.currentData(),
            'activo': 1 if self.chk_activo.isChecked() else 0
        }

        if self.producto is None:
            self.datos_lote = {
                'cantidad': self.spin_cantidad.value(),
                'precio_compra': self.spin_precio_compra.value(),
                'proveedor_id': self.cmb_proveedor.currentData(),
                'fecha_vencimiento': self.date_vencimiento.date().toString("yyyy-MM-dd") if self.date_vencimiento.date().isValid() else None
            }
        else:
            self.datos_lote = None

        self.accept()

    def closeEvent(self, event):
        self.controller_productos.cerrar()
        self.controller_lotes.cerrar()
        self.controller_proveedores.cerrar()
        event.accept()