# package/views/pantalla_metodos_pago.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QMessageBox, QTableWidgetItem, QHeaderView
from PyQt5.QtCore import Qt

from package.ui_compiled.pantalla_metodos_pago_ui import Ui_PantallaMetodosPago
from package.controllers.metodos_pago_controller import MetodosPagoController
from package.views.dialogo_metodo_pago import DialogoMetodoPago

class PantallaMetodosPago(QDialog, Ui_PantallaMetodosPago):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.controller = MetodosPagoController()
        self.setWindowTitle("Administrar Métodos de Pago")

        # Configurar tabla
        self.tabla_metodos.setColumnCount(3)
        self.tabla_metodos.setHorizontalHeaderLabels(["ID", "Nombre", "Orden"])
        self.tabla_metodos.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla_metodos.setEditTriggers(self.tabla_metodos.NoEditTriggers)
        self.tabla_metodos.setSelectionBehavior(self.tabla_metodos.SelectRows)
        self.tabla_metodos.setSelectionMode(self.tabla_metodos.SingleSelection)
        self.tabla_metodos.hideColumn(0)  # Ocultar ID

        # Alinear encabezado de "Nombre" a la izquierda
        self.tabla_metodos.horizontalHeaderItem(1).setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore

        # Conectar botones
        self.btn_nuevo.clicked.connect(self.nuevo)
        self.btn_editar.clicked.connect(self.editar)
        self.btn_eliminar.clicked.connect(self.eliminar)
        self.btn_cerrar.clicked.connect(self.close)

        self.cargar_datos()

    def cargar_datos(self):
        try:
            datos = self.controller.obtener_todos()
            self.tabla_metodos.setRowCount(len(datos))
            for i, row in enumerate(datos):
                # Columna ID (oculta)
                self.tabla_metodos.setItem(i, 0, QTableWidgetItem(str(row['id'])))
                # Columna Nombre (izquierda)
                item_nom = QTableWidgetItem(row['nombre'])
                item_nom.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore
                self.tabla_metodos.setItem(i, 1, item_nom)
                # Columna Orden (centrado)
                item_ord = QTableWidgetItem(str(row['orden']))
                item_ord.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
                self.tabla_metodos.setItem(i, 2, item_ord)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar los datos: {e}")

    def nuevo(self):
        dialogo = DialogoMetodoPago(self)
        if dialogo.exec_() == QDialog.Accepted:
            try:
                self.controller.guardar(None, dialogo.nombre_ret, dialogo.orden_ret, dialogo.activo_ret)
                self.cargar_datos()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar: {e}")

    def editar(self):
        fila = self.tabla_metodos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Selección", "Seleccione un método de pago.")
            return
        id_item = self.tabla_metodos.item(fila, 0)
        if not id_item:
            return
        metodo_id = int(id_item.text())
        nombre = self.tabla_metodos.item(fila, 1).text()
        orden = int(self.tabla_metodos.item(fila, 2).text())
        # En edición, necesitamos el estado activo; por simplicidad asumimos True
        # Podríamos consultar el método para obtener activo, pero lo dejamos así por ahora
        dialogo = DialogoMetodoPago(self, metodo_id, nombre, orden)
        if dialogo.exec_() == QDialog.Accepted:
            try:
                self.controller.guardar(metodo_id, dialogo.nombre_ret, dialogo.orden_ret, dialogo.activo_ret)
                self.cargar_datos()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo actualizar: {e}")

    def eliminar(self):
        fila = self.tabla_metodos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Selección", "Seleccione un método de pago.")
            return
        id_item = self.tabla_metodos.item(fila, 0)
        if not id_item:
            return
        metodo_id = int(id_item.text())
        nombre = self.tabla_metodos.item(fila, 1).text()
        resp = QMessageBox.question(
            self, "Confirmar",
            f"¿Está seguro de eliminar el método '{nombre}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        if resp == QMessageBox.Yes:
            try:
                self.controller.eliminar(metodo_id)
                self.cargar_datos()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def closeEvent(self, event):
        self.controller.cerrar()
        event.accept()