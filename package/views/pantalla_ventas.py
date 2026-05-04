# package/views/pantalla_ventas.py
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import (
    QWidget, QTableWidgetItem, QMessageBox, QAbstractItemView,
    QStyledItemDelegate, QDialog
)
from PyQt5.QtCore import Qt, QEvent
from PyQt5 import QtCore
from package.ui_compiled.pantalla_ventas_ui import Ui_PantallaVentas
from package.controllers.ventas_controller import VentasController
from package.views.buscador_cliente import BuscadorCliente
from modules.clientes import Clientes

# Constantes de alineación (por si acaso, aunque usaremos Qt directamente)
ALIGN_LEFT = 0x0001
ALIGN_CENTER = 0x0004
ALIGN_RIGHT = 0x0002
ALIGN_VCENTER = 0x0080

def formatear_numero(valor):
    """Formatea número con separador de miles (.) y decimales (,)"""
    entero, decimal = f"{valor:.2f}".split('.')
    entero_con_sep = ""
    for i, digito in enumerate(reversed(entero)):
        if i > 0 and i % 3 == 0:
            entero_con_sep = "." + entero_con_sep
        entero_con_sep = digito + entero_con_sep
    return f"${entero_con_sep},{decimal}"

# =============================================================================
# DELEGADO PERSONALIZADO PARA ALINEACIÓN VERTICAL CENTRADA EN CELDAS
# =============================================================================
class AlignDelegate(QStyledItemDelegate):
    """Fuerza alineación vertical centrada en todas las celdas de la tabla."""
    def paint(self, painter, option, index):
        option.displayAlignment = Qt.AlignVCenter  # type: ignore
        super().paint(painter, option, index)

class FiltroEnter(QtCore.QObject):
    def __init__(self, callback, parent=None):
        super().__init__(parent)
        self.callback = callback

    def eventFilter(self, obj, event):
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Return:  # type: ignore
            self.callback()
            return True
        return super().eventFilter(obj, event)

class PantallaVentas(QWidget, Ui_PantallaVentas):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)

        # Instalar filtro para que Enter ejecute la búsqueda
        self.filtro_enter = FiltroEnter(self.buscar_productos)
        self.txt_buscar.installEventFilter(self.filtro_enter)

        # ========== CONFIGURACIÓN DE TABLAS ==========
        # Crear delegate personalizado para alineación vertical centrada
        delegate = AlignDelegate()
        self.tabla_productos.setItemDelegate(delegate)
        self.tabla_carrito.setItemDelegate(delegate)

        # ----- Tabla de productos -----
        self.tabla_productos.horizontalHeaderItem(0).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_productos.horizontalHeaderItem(1).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter) # type: ignore
        self.tabla_productos.horizontalHeaderItem(2).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_productos.horizontalHeaderItem(3).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_productos.setColumnHidden(4, True)  # ocultar ID

        # ----- Tabla del carrito -----
        self.tabla_carrito.horizontalHeaderItem(0).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_carrito.horizontalHeaderItem(1).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter) # type: ignore
        self.tabla_carrito.horizontalHeaderItem(2).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_carrito.horizontalHeaderItem(3).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_carrito.horizontalHeaderItem(4).setTextAlignment(Qt.AlignCenter) # type: ignore
        self.tabla_carrito.setColumnHidden(5, True)  # ocultar ID

        # Configurar edición en el carrito (solo columna cantidad)
        self.tabla_carrito.setEditTriggers(QAbstractItemView.CurrentChanged)
        self.tabla_carrito.itemChanged.connect(self.on_cantidad_cambiada)

        # ========== CAMPO DE TOTAL ==========
        self.txt_total.setReadOnly(True)
        self.txt_total.setAlignment(Qt.AlignCenter | Qt.AlignVCenter) # type: ignore

        # ========== CONTROLADOR Y VARIABLES ==========
        self.controller = VentasController()
        self.carrito = []
        self.stock_original = {}  # Diccionario para stock original {id_producto: stock}

        # ========== VARIABLES DE CLIENTE ==========
        self.cliente_id = None
        self.cliente_nombre = ""
        self.txt_cliente.setReadOnly(True)  # El campo de texto es solo lectura

        # ========== CONFIGURAR COMBO DE MÉTODOS DE PAGO (centrado) ==========
        self.cmb_metodo_pago.setEditable(True)
        self.cmb_metodo_pago.lineEdit().setAlignment(Qt.AlignCenter) # type: ignore
        self.cmb_metodo_pago.lineEdit().setReadOnly(True)
        self.cmb_metodo_pago.setEditable(False)  # Tras configurar, lo dejamos no editable

        # ========== CARGAR MÉTODOS DE PAGO ==========
        self.cargar_metodos_pago()
        
        # ========== CARGAR CLIENTE POR DEFECTO ==========
        self.cargar_cliente_por_defecto()

        # ========== EVENTOS ==========
        self.conectar_eventos()

        # ========== CARGA INICIAL DE PRODUCTOS ==========
        self.cargar_productos()

    def conectar_eventos(self):
        self.btn_agregar.clicked.connect(self.agregar_al_carrito)
        self.btn_cobrar.clicked.connect(self.realizar_cobro)
        self.btn_buscar.clicked.connect(self.buscar_productos)
        self.btn_buscar_cliente.clicked.connect(self.buscar_cliente)
        self.btn_quitar.clicked.connect(self.quitar_del_carrito)
        self.tabla_productos.doubleClicked.connect(self.agregar_al_carrito)
        self.tabla_carrito.doubleClicked.connect(self.quitar_del_carrito)
        #self.txt_buscar.returnPressed.connect(self.buscar_productos)
        print("✅ Señal returnPressed conectada")

    def cargar_productos(self, filtro=""):
        productos = self.controller.obtener_productos(filtro)
        self.tabla_productos.setRowCount(len(productos))
        for i, p in enumerate(productos):
            # Columna 0: Código
            item_cod = QTableWidgetItem(p['codigo_barras'] or '')
            item_cod.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            item_cod.setFlags(item_cod.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 0, item_cod)

            # Columna 1: Producto
            item_nom = QTableWidgetItem(p['nombre'])
            item_nom.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore
            item_nom.setFlags(item_nom.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 1, item_nom)

            # Columna 2: Precio
            item_pre = QTableWidgetItem(formatear_numero(p['precio_venta']))
            item_pre.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            item_pre.setFlags(item_pre.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 2, item_pre)

            # Columna 3: Stock
            item_stk = QTableWidgetItem(str(p['stock']))
            item_stk.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            item_stk.setFlags(item_stk.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 3, item_stk)

            # Columna 4: ID oculto
            item_id = QTableWidgetItem()
            item_id.setData(Qt.ItemDataRole.UserRole, p['id'])
            self.tabla_productos.setItem(i, 4, item_id)

            # Guardar stock original
            self.stock_original[p['id']] = p['stock']

        # Ajustar anchos y alturas
        self.tabla_productos.resizeColumnsToContents()
        self.tabla_productos.setColumnWidth(0, 100)
        self.tabla_productos.setColumnWidth(1, 150)
        self.tabla_productos.setColumnWidth(2, 80)
        self.tabla_productos.setColumnWidth(3, 60)
        self.tabla_productos.resizeRowsToContents()
        
        self.actualizar_stock_visible()

    def cargar_productos_con_lista(self, productos):
        self.tabla_productos.setRowCount(len(productos))
        for i, p in enumerate(productos):
            item_cod = QTableWidgetItem(p['codigo_barras'] or '')
            item_cod.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            item_cod.setFlags(item_cod.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 0, item_cod)

            item_nom = QTableWidgetItem(p['nombre'])
            item_nom.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore
            item_nom.setFlags(item_nom.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 1, item_nom)

            item_pre = QTableWidgetItem(formatear_numero(p['precio_venta']))
            item_pre.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            item_pre.setFlags(item_pre.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 2, item_pre)

            item_stk = QTableWidgetItem(str(p['stock']))
            item_stk.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            item_stk.setFlags(item_stk.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_productos.setItem(i, 3, item_stk)

            item_id = QTableWidgetItem()
            item_id.setData(Qt.ItemDataRole.UserRole, p['id'])
            self.tabla_productos.setItem(i, 4, item_id)

            self.stock_original[p['id']] = p['stock']

        self.tabla_productos.resizeRowsToContents()
        self.actualizar_stock_visible()

    def actualizar_stock_visible(self):
        """Actualiza las celdas de stock en tabla_productos según el carrito"""
        # Calcular cantidad total por producto en el carrito
        cant_en_carrito: dict[int, int] = {}
        for item in self.carrito:
            pid = item['id']
            cant_en_carrito[pid] = cant_en_carrito.get(pid, 0) + item['cantidad']

        # Recorrer filas de tabla_productos y actualizar stock visible
        for i in range(self.tabla_productos.rowCount()):
            item_id = self.tabla_productos.item(i, 4)
            if item_id:
                pid = item_id.data(Qt.ItemDataRole.UserRole)
                stock_orig = self.stock_original.get(pid, 0)
                stock_disp = stock_orig - cant_en_carrito.get(pid, 0)
                self.tabla_productos.item(i, 3).setText(str(stock_disp))

    def buscar_productos(self):
        texto = self.txt_buscar.text().strip()
        if not texto:
            self.cargar_productos()
            return
        if texto.isdigit():
            productos = self.controller.obtener_productos_por_codigo(texto)
        else:
            productos = self.controller.obtener_productos_por_nombre(texto)
        self.cargar_productos_con_lista(productos)

    def agregar_al_carrito(self):
        fila = self.tabla_productos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Selección", "Selecciona un producto.")
            return

        # Obtener datos del producto
        codigo = self.tabla_productos.item(fila, 0).text()
        nombre = self.tabla_productos.item(fila, 1).text()
        precio_texto = self.tabla_productos.item(fila, 2).text().replace('$', '').replace('.', '').replace(',', '.')
        precio = float(precio_texto)
        producto_id = self.tabla_productos.item(fila, 4).data(Qt.ItemDataRole.UserRole)

        # Verificar stock disponible (considerando lo ya en carrito)
        stock_actual = int(self.tabla_productos.item(fila, 3).text())
        if stock_actual < 1:
            QMessageBox.warning(self, "Sin stock", "No hay unidades disponibles de este producto.")
            return

        # Agregar al carrito
        self.carrito.append({
            'id': producto_id,
            'codigo_barras': codigo,
            'nombre': nombre,
            'precio': precio,
            'cantidad': 1
        })
        self.actualizar_tabla_carrito()
        self.actualizar_stock_visible()

    def actualizar_tabla_carrito(self):
        try:
            self.tabla_carrito.itemChanged.disconnect(self.on_cantidad_cambiada)
        except Exception:
            pass

        self.tabla_carrito.setRowCount(len(self.carrito))
        total = 0.0
        for i, item in enumerate(self.carrito):
            cod = QTableWidgetItem(item['codigo_barras'])
            cod.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            cod.setFlags(cod.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_carrito.setItem(i, 0, cod)

            prod = QTableWidgetItem(item['nombre'])
            prod.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore
            prod.setFlags(prod.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_carrito.setItem(i, 1, prod)

            cant = QTableWidgetItem(str(item['cantidad']))
            cant.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            cant.setFlags(cant.flags() | Qt.ItemIsEditable)  # type: ignore
            self.tabla_carrito.setItem(i, 2, cant)

            pre = QTableWidgetItem(formatear_numero(item['precio']))
            pre.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            pre.setFlags(pre.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_carrito.setItem(i, 3, pre)

            monto = item['cantidad'] * item['precio']
            mont = QTableWidgetItem(formatear_numero(monto))
            mont.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            mont.setFlags(mont.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_carrito.setItem(i, 4, mont)

            id_item = QTableWidgetItem()
            id_item.setData(Qt.ItemDataRole.UserRole, item['id'])
            self.tabla_carrito.setItem(i, 5, id_item)

            total += monto

        self.txt_total.setText(formatear_numero(total))

        self.tabla_carrito.setColumnWidth(0, 100)
        self.tabla_carrito.setColumnWidth(1, 150)
        self.tabla_carrito.setColumnWidth(2, 60)
        self.tabla_carrito.setColumnWidth(3, 80)
        self.tabla_carrito.setColumnWidth(4, 80)
        self.tabla_carrito.resizeRowsToContents()

        self.tabla_carrito.itemChanged.connect(self.on_cantidad_cambiada)

    def on_cantidad_cambiada(self, item):
        if item.column() == 2:
            row = item.row()
            try:
                nueva_cantidad = int(item.text())
                if nueva_cantidad < 1:
                    raise ValueError
            except ValueError:
                self.actualizar_tabla_carrito()
                return

            producto_id = self.carrito[row]['id']

            # Calcular total actual de este producto en el carrito (excluyendo esta fila)
            total_actual = sum(
                it['cantidad'] for i, it in enumerate(self.carrito)
                if i != row and it['id'] == producto_id
            )
            stock_original = self.stock_original.get(producto_id, 0)

            if total_actual + nueva_cantidad > stock_original:
                QMessageBox.warning(
                    self,
                    "Stock insuficiente",
                    f"No hay suficiente stock. Disponible: {stock_original - total_actual}"
                )
                self.actualizar_tabla_carrito()  # restaura el valor anterior
                return

            # Actualizar carrito
            self.carrito[row]['cantidad'] = nueva_cantidad
            nuevo_monto = nueva_cantidad * self.carrito[row]['precio']

            # Bloquear señales para no entrar en bucle
            self.tabla_carrito.blockSignals(True)
            monto_item = QTableWidgetItem(formatear_numero(nuevo_monto))
            monto_item.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            monto_item.setFlags(monto_item.flags() & ~Qt.ItemIsEditable)  # type: ignore
            self.tabla_carrito.setItem(row, 4, monto_item)
            self.tabla_carrito.blockSignals(False)

            self.actualizar_total_carrito()
            self.actualizar_stock_visible()

    def actualizar_total_carrito(self):
        total = 0.0
        for row in range(self.tabla_carrito.rowCount()):
            monto_item = self.tabla_carrito.item(row, 4)
            if monto_item:
                texto = monto_item.text().replace('$', '').replace('.', '').replace(',', '.')
                total += float(texto)
        self.txt_total.setText(formatear_numero(total))

    def quitar_del_carrito(self):
        fila = self.tabla_carrito.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un producto del carrito")
            return
        del self.carrito[fila]
        self.actualizar_tabla_carrito()
        self.actualizar_stock_visible()

    def realizar_cobro(self):
        if not self.carrito:
            QMessageBox.warning(self, "Carrito vacío", "No hay productos en el carrito.")
            return

        metodo_nombre = self.cmb_metodo_pago.currentText()
        metodo_id = self.metodos_pago_dict.get(metodo_nombre)
        if metodo_id is None:
            QMessageBox.critical(self, "Error", "Método de pago no válido.")
            return

        # Obtener el método de costeo actual desde la configuración
        metodo_costeo = self.controller.obtener_metodo_costeo_actual()
        print(f"💰 Método de costeo usado: {metodo_costeo}")

        # Mostrar información del cliente si está seleccionado
        cliente_info = f"Cliente: {self.cliente_nombre}\n" if self.cliente_id else ""
        total_texto = self.txt_total.text()
        respuesta = QMessageBox.question(
            self,
            "Confirmar venta",
            f"{cliente_info}Total a cobrar: {total_texto}\n"
            f"Método de pago: {metodo_nombre}\n"
            f"Método de costeo: {metodo_costeo}\n"
            "¿Confirmar la venta?",
            QMessageBox.Yes | QMessageBox.No
        )

        if respuesta == QMessageBox.Yes:
            # Verificar stock nuevamente (por si acaso)
            for item in self.carrito:
                producto = self.controller.obtener_producto_por_id(item['id'])
                if producto and producto['stock'] < item['cantidad']:
                    QMessageBox.critical(
                        self,
                        "Stock insuficiente",
                        f"El producto {item['nombre']} tiene stock {producto['stock']} "
                        f"y solicitaste {item['cantidad']}."
                    )
                    return

            # Pasar el cliente_id al controlador
            exito, venta_id = self.controller.registrar_venta(
                self.carrito, metodo_id, metodo_costeo, cliente_id=self.cliente_id
            )
            if exito:
                QMessageBox.information(
                    self,
                    "Éxito",
                    f"Venta #{venta_id} realizada correctamente (método: {metodo_costeo})."
                )
                # Limpiar carrito y recargar productos
                self.carrito = []
                self.actualizar_tabla_carrito()
                self.cargar_productos()
                # Limpiar selección de cliente
                self.cliente_id = None
                self.cliente_nombre = ""
                self.txt_cliente.clear()
            else:
                QMessageBox.critical(
                    self,
                    "Error",
                    "No se pudo registrar la venta. Revisa el stock o contacta al administrador."
                )
                
    def cargar_metodos_pago(self):
        """Carga los métodos de pago desde la BD y actualiza el combo"""
        self.cmb_metodo_pago.clear()
        metodos = self.controller.obtener_metodos_pago_con_id()
        self.metodos_pago_dict = {nombre: id_ for id_, nombre in metodos}
        self.cmb_metodo_pago.addItems(self.metodos_pago_dict.keys())
        # Seleccionar 'efectivo' por defecto si existe
        if "efectivo" in self.metodos_pago_dict:
            index = list(self.metodos_pago_dict.keys()).index("efectivo")
            self.cmb_metodo_pago.setCurrentIndex(index)
            
            
    def buscar_cliente(self):
        buscador = BuscadorCliente(self)
        if buscador.exec_() == QDialog.Accepted:
            self.cliente_id = buscador.cliente_seleccionado
            self.cliente_nombre = buscador.nombre_completo
            self.txt_cliente.setText(self.cliente_nombre)

                
    def cargar_cliente_por_defecto(self):
        """Carga el cliente genérico con teléfono 5551234 por defecto."""
        clientes_model = Clientes()
        cliente = clientes_model.buscar_por_telefono('5551234')
        if cliente:
            self.cliente_id = cliente['id']
            # Concatenar nombre y apellidos
            nombre_completo = cliente['nombre']
            if cliente['apellidos']:
                nombre_completo += ' ' + cliente['apellidos']
            self.cliente_nombre = nombre_completo
            self.txt_cliente.setText(self.cliente_nombre)
        else:
            print("⚠️ Cliente genérico (5551234) no encontrado")
        clientes_model.cerrar()
