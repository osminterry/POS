import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QMessageBox, QTableWidgetItem, QHeaderView
from PyQt5.QtCore import QDate

from package.ui_compiled.pantalla_lotes_ui import Ui_PantallaLotes
from package.controllers.lotes_controller import LotesController
from package.views.dialogo_lote import DialogoLote

# Constantes de alineación (valores de Qt)
ALIGN_LEFT = 0x0001
ALIGN_CENTER = 0x0004
ALIGN_RIGHT = 0x0002
ALIGN_VCENTER = 0x0080

def formatear_fecha(fecha_str):
    """Convierte fecha ISO a formato DD/MM/YYYY"""
    if not fecha_str:
        return ""
    try:
        fecha = QDate.fromString(fecha_str, "yyyy-MM-dd")
        return fecha.toString("dd/MM/yyyy")
    except:
        return str(fecha_str)

def formatear_numero(valor):
    """Formatea número con separador de miles (.) y decimales (,)"""
    entero, decimal = f"{valor:.2f}".split('.')
    entero_con_sep = ""
    for i, digito in enumerate(reversed(entero)):
        if i > 0 and i % 3 == 0:
            entero_con_sep = "." + entero_con_sep
        entero_con_sep = digito + entero_con_sep
    return f"${entero_con_sep},{decimal}"

class PantallaLotes(QDialog, Ui_PantallaLotes):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.setWindowTitle("Gestión de Lotes")
        self.controller = LotesController()

        # Configurar tabla
        self.tabla_lotes.setColumnCount(9)
        self.tabla_lotes.setHorizontalHeaderLabels([
            "ID", "Producto", "Código Lote", "F. Ingreso", "Cant. Inicial",
            "Cant. Rest.", "P. Unitario", "Proveedor", "Activo"
        ])
        self.tabla_lotes.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla_lotes.setEditTriggers(self.tabla_lotes.NoEditTriggers)
        self.tabla_lotes.setSelectionBehavior(self.tabla_lotes.SelectRows)
        self.tabla_lotes.setSelectionMode(self.tabla_lotes.SingleSelection)
        self.tabla_lotes.hideColumn(0)  # Ocultar ID

        # Conectar botones
        self.btn_nuevo.clicked.connect(self.nuevo)
        self.btn_editar.clicked.connect(self.editar)
        self.btn_eliminar.clicked.connect(self.eliminar)
        self.btn_cerrar.clicked.connect(self.close)

        self.cargar_datos()

    def cargar_datos(self):
        try:
            datos = self.controller.listar_todos()
            self.tabla_lotes.setRowCount(len(datos))
            for i, row in enumerate(datos):
                # Columna 0: ID (oculta)
                self.tabla_lotes.setItem(i, 0, QTableWidgetItem(str(row['id'])))

                # Columna 1: Producto
                item_prod = QTableWidgetItem(row['producto_nombre'])
                item_prod.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 1, item_prod)

                # Columna 2: Código lote
                item_cod = QTableWidgetItem(row['codigo_lote'] or '')
                item_cod.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 2, item_cod)

                # Columna 3: Fecha ingreso
                item_fecha = QTableWidgetItem(formatear_fecha(row['fecha_ingreso']))
                item_fecha.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 3, item_fecha)

                # Columna 4: Cantidad inicial
                item_cant_ini = QTableWidgetItem(str(row['cantidad_inicial']))
                item_cant_ini.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 4, item_cant_ini)

                # Columna 5: Cantidad restante
                item_cant_res = QTableWidgetItem(str(row['cantidad_restante']))
                item_cant_res.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 5, item_cant_res)

                # Columna 6: Precio unitario
                item_precio = QTableWidgetItem(formatear_numero(row['precio_unitario']))
                item_precio.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 6, item_precio)

                # Columna 7: Proveedor
                item_prov = QTableWidgetItem(row['proveedor_nombre'] or '')
                item_prov.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 7, item_prov)

                # Columna 8: Activo
                activo = "Sí" if row['activo'] else "No"
                item_act = QTableWidgetItem(activo)
                item_act.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
                self.tabla_lotes.setItem(i, 8, item_act)

            self.tabla_lotes.resizeColumnsToContents()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar los lotes:\n{str(e)}")

    def nuevo(self):
        dialogo = DialogoLote(self)
        if dialogo.exec_() == QDialog.Accepted:
            try:
                self.controller.guardar(
                    None,  # lote_id = None para nuevo
                    dialogo.producto_id,
                    dialogo.cantidad_inicial,
                    dialogo.precio_unitario,
                    dialogo.codigo_lote,
                    dialogo.proveedor_id,
                    dialogo.fecha_vencimiento,
                    dialogo.activo
                )
                self.cargar_datos()
                QMessageBox.information(self, "Éxito", "Lote guardado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar el lote:\n{str(e)}")

    def editar(self):
        fila = self.tabla_lotes.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Selección", "Seleccione un lote.")
            return
        id_item = self.tabla_lotes.item(fila, 0)
        if not id_item:
            return
        lote_id = int(id_item.text())
        # Obtener datos completos del lote (incluyendo producto_id, proveedor_id, etc.)
        lote = self.controller.obtener_por_id(lote_id)
        if not lote:
            QMessageBox.critical(self, "Error", "No se encontró el lote.")
            return

        dialogo = DialogoLote(self, lote)
        if dialogo.exec_() == QDialog.Accepted:
            try:
                self.controller.guardar(
                    lote_id,
                    dialogo.producto_id,
                    dialogo.cantidad_inicial,
                    dialogo.precio_unitario,
                    dialogo.codigo_lote,
                    dialogo.proveedor_id,
                    dialogo.fecha_vencimiento,
                    dialogo.activo
                )
                self.cargar_datos()
                QMessageBox.information(self, "Éxito", "Lote actualizado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo actualizar el lote:\n{str(e)}")

    def eliminar(self):
        fila = self.tabla_lotes.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Selección", "Seleccione un lote.")
            return
        id_item = self.tabla_lotes.item(fila, 0)
        if not id_item:
            return
        lote_id = int(id_item.text())
        producto = self.tabla_lotes.item(fila, 1).text()
        resp = QMessageBox.question(
            self, "Confirmar",
            f"¿Está seguro de eliminar el lote de '{producto}'?\n"
            "Esta acción no se puede deshacer si no tiene ventas asociadas.",
            QMessageBox.Yes | QMessageBox.No
        )
        if resp == QMessageBox.Yes:
            try:
                self.controller.eliminar(lote_id)
                self.cargar_datos()
                QMessageBox.information(self, "Éxito", "Lote eliminado.")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def closeEvent(self, event):
        self.controller.cerrar()
        event.accept()