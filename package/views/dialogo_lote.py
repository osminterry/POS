import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit,
    QDateEdit, QCheckBox, QPushButton, QMessageBox
)
from PyQt5.QtCore import QDate
from modules.lotes import Lotes
from package.controllers.lotes_controller import LotesController

class DialogoLote(QDialog):
    def __init__(self, parent=None, lote=None):
        super().__init__(parent)
        self.lote = lote
        self.controller = LotesController()
        self.productos_lista = []

        self.setWindowTitle("Nuevo lote" if lote is None else "Editar lote")
        self.resize(400, 350)

        main_layout = QVBoxLayout(self)

        # Formulario
        form_layout = QFormLayout()

        # Producto con botón de búsqueda
        self.cmb_producto = QComboBox()
        self.cmb_producto.setEditable(True)
        self.btn_buscar = QPushButton("...")
        self.btn_buscar.setMaximumWidth(30)
        if lote and lote.get('producto_id'):
            self.btn_buscar.setVisible(False)
        producto_layout = QHBoxLayout()
        producto_layout.addWidget(self.cmb_producto)
        producto_layout.addWidget(self.btn_buscar)
        form_layout.addRow(QLabel("Producto:"), producto_layout)

        # Código de lote (solo lectura)
        self.txt_codigo = QLineEdit()
        self.txt_codigo.setReadOnly(True)
        form_layout.addRow("Código lote:", self.txt_codigo)

        # Cantidad inicial
        self.spin_cantidad = QSpinBox()
        self.spin_cantidad.setMinimum(1)
        self.spin_cantidad.setMaximum(999999)
        form_layout.addRow("Cantidad inicial:", self.spin_cantidad)

        # Precio de compra
        self.spin_precio = QDoubleSpinBox()
        self.spin_precio.setPrefix("$")
        self.spin_precio.setDecimals(2)
        self.spin_precio.setMinimum(0.01)
        self.spin_precio.setMaximum(999999.99)
        form_layout.addRow("Precio compra:", self.spin_precio)

        # Fecha ingreso
        self.date_ingreso = QDateEdit()
        self.date_ingreso.setCalendarPopup(True)
        self.date_ingreso.setDate(QDate.currentDate())
        form_layout.addRow("Fecha ingreso:", self.date_ingreso)

        # Proveedor
        self.cmb_proveedor = QComboBox()
        form_layout.addRow("Proveedor:", self.cmb_proveedor)

        # Fecha vencimiento
        self.date_vencimiento = QDateEdit()
        self.date_vencimiento.setCalendarPopup(True)
        self.date_vencimiento.setDate(QDate.currentDate().addYears(1))
        self.date_vencimiento.setSpecialValueText("Sin vencimiento")
        form_layout.addRow("Fecha vencimiento:", self.date_vencimiento)

        # Activo
        self.chk_activo = QCheckBox()
        self.chk_activo.setChecked(True)
        form_layout.addRow("Activo:", self.chk_activo)

        main_layout.addLayout(form_layout)

        # Botones personalizados
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_aceptar = QPushButton("Aceptar")
        self.btn_cancelar = QPushButton("Cancelar")
        btn_layout.addWidget(self.btn_aceptar)
        btn_layout.addWidget(self.btn_cancelar)
        main_layout.addLayout(btn_layout)

        # --- Conexiones ---
        self.btn_aceptar.clicked.connect(self.validar_y_aceptar)
        self.btn_cancelar.clicked.connect(self.reject)
        self.btn_buscar.clicked.connect(self.abrir_buscador)

        # Cargar datos
        self.cargar_productos()
        self.cargar_proveedores()

        # ========== NUEVO: Actualizar código de lote cuando cambie el producto ==========
        if lote and lote.get('producto_id'):
            # Si venimos con producto preseleccionado, generar código una vez
            self.actualizar_codigo_lote()
        else:
            # Si no, conectar el cambio de producto para generar código automáticamente
            self.cmb_producto.currentIndexChanged.connect(self.actualizar_codigo_lote)
            # Además, si ya hay algún producto seleccionado por defecto (primer elemento), generamos su código
            if self.cmb_producto.count() > 0:
                self.actualizar_codigo_lote()

        if lote is not None:
            self.cargar_datos_lote()
            # En edición, el código ya existe, no regeneramos

        print("DEBUG: Diálogo de lote inicializado")

    def cargar_productos(self):
        try:
            productos = self.controller.obtener_productos_para_combo()
            self.productos_lista = productos
            self.cmb_producto.clear()
            for pid, nombre in productos:
                self.cmb_producto.addItem(nombre, pid)
            if self.lote and self.lote.get('producto_id'):
                index = self.cmb_producto.findData(self.lote['producto_id'])
                if index >= 0:
                    self.cmb_producto.setCurrentIndex(index)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar productos:\n{str(e)}")

    def cargar_proveedores(self):
        try:
            proveedores = self.controller.obtener_proveedores_para_combo()
            self.cmb_proveedor.clear()
            self.cmb_proveedor.addItem("-- Seleccione un proveedor --", None)
            for pid, nombre in proveedores:
                self.cmb_proveedor.addItem(nombre, pid)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar proveedores:\n{str(e)}")

    def cargar_datos_lote(self):
        if not self.lote:
            return
        self.txt_codigo.setText(self.lote.get('codigo_lote', ''))
        self.spin_cantidad.setValue(self.lote.get('cantidad_inicial', 0))
        self.spin_precio.setValue(self.lote.get('precio_unitario', 0.0))
        if self.lote.get('fecha_ingreso'):
            fecha = QDate.fromString(self.lote['fecha_ingreso'], "yyyy-MM-dd")
            if fecha.isValid():
                self.date_ingreso.setDate(fecha)
        if self.lote.get('proveedor_id'):
            idx = self.cmb_proveedor.findData(self.lote['proveedor_id'])
            if idx >= 0:
                self.cmb_proveedor.setCurrentIndex(idx)
        if self.lote.get('fecha_vencimiento'):
            fecha = QDate.fromString(self.lote['fecha_vencimiento'], "yyyy-MM-dd")
            if fecha.isValid():
                self.date_vencimiento.setDate(fecha)
        self.chk_activo.setChecked(bool(self.lote.get('activo', 1)))

    def actualizar_codigo_lote(self):
        producto_id = self.cmb_producto.currentData()
        if producto_id:
            codigo = self.controller.generar_siguiente_codigo_lote(producto_id)
            self.txt_codigo.setText(codigo)
        else:
            self.txt_codigo.clear()

    def abrir_nuevo_lote(self):
        fila = self.tabla_productos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Selección", "Seleccione un producto.")
            return
        item_id = self.tabla_productos.item(fila, 0)
        item_nombre = self.tabla_productos.item(fila, 2)
        if not item_id or not item_nombre:
            QMessageBox.warning(self, "Error", "No se pudo obtener la información del producto.")
            return
        producto_id = int(item_id.text())
        nombre = item_nombre.text()
        lote_base = {
            'producto_id': producto_id,
            'producto_nombre': nombre,
            'cantidad_inicial': 0,
            'precio_unitario': 0.0,
            'codigo_lote': '',
            'proveedor_id': None,
            'fecha_vencimiento': None,
            'activo': 1
        }
        dialogo = DialogoLote(self, lote_base)
        if dialogo.exec_() == QDialog.Accepted:
            # Obtener datos del lote desde el diálogo
            datos_lote = dialogo.datos_lote
            if not datos_lote:
                QMessageBox.critical(self, "Error", "No se recibieron datos del lote.")
                return

            try:
                # Generar código de lote automático (si el diálogo no lo hizo)
                # El diálogo ya debería tener un código generado, pero por si acaso:
                codigo_lote = datos_lote.get('codigo_lote')
                if not codigo_lote:
                    lotes_model = Lotes()
                    codigo_lote = lotes_model.generar_siguiente_codigo_lote(producto_id)
                    datos_lote['codigo_lote'] = codigo_lote

                # Insertar el lote
                lotes_model = Lotes()
                lote_id = lotes_model.insertar(
                    producto_id=datos_lote['producto_id'],
                    cantidad_inicial=datos_lote['cantidad_inicial'],
                    precio_unitario=datos_lote['precio_unitario'],
                    codigo_lote=datos_lote['codigo_lote'],
                    proveedor_id=datos_lote['proveedor_id'],
                    fecha_vencimiento=datos_lote['fecha_vencimiento'],
                    activo=datos_lote['activo']
                )
                if not lote_id:
                    raise Exception("No se pudo crear el lote.")

                QMessageBox.information(self, "Éxito", "Lote creado correctamente.")
                self.mostrar_lotes_producto_seleccionado()  # Refrescar tabla de lotes
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear el lote:\n{str(e)}")



    def abrir_buscador(self):
        from package.views.buscador_producto import BuscadorProducto
        buscador = BuscadorProducto(self)
        if buscador.exec_() == QDialog.Accepted:
            producto_id = buscador.producto_seleccionado
            if producto_id:
                index = self.cmb_producto.findData(producto_id)
                if index >= 0:
                    self.cmb_producto.setCurrentIndex(index)
                else:
                    for pid, nombre in self.productos_lista:
                        if pid == producto_id:
                            self.cmb_producto.addItem(nombre, pid)
                            self.cmb_producto.setCurrentIndex(self.cmb_producto.count() - 1)
                            break

    def validar_y_aceptar(self):
        producto_id = self.cmb_producto.currentData()
        if producto_id is None:
            QMessageBox.warning(self, "Validación", "Debe seleccionar un producto.")
            return

        cantidad = self.spin_cantidad.value()
        if cantidad <= 0:
            QMessageBox.warning(self, "Validación", "La cantidad debe ser mayor a cero.")
            return

        precio = self.spin_precio.value()
        if precio <= 0:
            QMessageBox.warning(self, "Validación", "El precio debe ser mayor a cero.")
            return

        if self.cmb_proveedor.currentData() is None:
            QMessageBox.warning(self, "Validación", "Debe seleccionar un proveedor.")
            return

        codigo = self.txt_codigo.text().strip()
        if not codigo:
            # Si por alguna razón está vacío, generamos
            codigo = self.controller.generar_siguiente_codigo_lote(producto_id)
            self.txt_codigo.setText(codigo)

        self.datos_lote = {
            'producto_id': producto_id,
            'codigo_lote': codigo,
            'cantidad_inicial': cantidad,
            'precio_unitario': precio,
            'fecha_ingreso': self.date_ingreso.date().toString("yyyy-MM-dd"),
            'proveedor_id': self.cmb_proveedor.currentData(),
            'fecha_vencimiento': self.date_vencimiento.date().toString("yyyy-MM-dd") if self.date_vencimiento.date().isValid() else None,
            'activo': 1 if self.chk_activo.isChecked() else 0
        }

        self.accept()

    def closeEvent(self, event):
        print("DEBUG: closeEvent")
        self.controller.cerrar()
        event.accept()
