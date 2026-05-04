import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QTableWidgetItem, QHeaderView, QPushButton, QMessageBox
from PyQt5.QtCore import Qt
from package.ui_compiled.historial_compras_ui import Ui_HistorialComprasDialog
from modules.clientes import Clientes

class HistorialComprasDialog(QDialog, Ui_HistorialComprasDialog):
    def __init__(self, cliente_id, cliente_nombre="", parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.cliente_id = cliente_id
        self.cliente_nombre = cliente_nombre
        self.modelo = Clientes()
        print(f"DEBUG: HistorialCompras iniciado para cliente {cliente_id} - {cliente_nombre}")

        self.setWindowTitle(f"Historial de compras - {cliente_nombre}")
        self.lbl_cliente.setText(f"Cliente: {cliente_nombre}")

        # Configurar tabla
        self.tabla_compras.setColumnCount(5)
        self.tabla_compras.setHorizontalHeaderLabels(
            ["ID Venta", "Fecha", "Total", "Método de pago", "Productos"]
        )
        self.tabla_compras.hideColumn(0)  # Ocultar ID

        # Permitir redimensionamiento interactivo de columnas
        header = self.tabla_compras.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionsMovable(True)
        header.setSectionsClickable(True)

        # Modo interactivo para todas las columnas
        for i in range(5):
            header.setSectionResizeMode(i, QHeaderView.Interactive)

        # Anchos iniciales sugeridos
        self.tabla_compras.setColumnWidth(1, 100)  # Fecha
        self.tabla_compras.setColumnWidth(2, 80)   # Total
        self.tabla_compras.setColumnWidth(3, 120)  # Método de pago
        self.tabla_compras.setColumnWidth(4, 80)   # Productos

        # Cargar historial
        self.cargar_historial()

    def cargar_historial(self):
        print(f"DEBUG: cargando historial para cliente {self.cliente_id}")
        try:
            # Si quieres limitar, pasa un límite; si no, None para todas
            compras = self.modelo.historial_compras(self.cliente_id, limite=None)  # todas
            print(f"DEBUG: {len(compras)} compras obtenidas")
            
            self.tabla_compras.setRowCount(len(compras))
            for i, c in enumerate(compras):
                # ID venta (oculto)
                self.tabla_compras.setItem(i, 0, QTableWidgetItem(str(c['id'])))
                # Fecha
                item_fecha = QTableWidgetItem(c['fecha'][:10])
                item_fecha.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
                self.tabla_compras.setItem(i, 1, item_fecha)
                # Total
                item_total = QTableWidgetItem(f"${c['total']:.2f}")
                item_total.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)  # type: ignore
                self.tabla_compras.setItem(i, 2, item_total)
                # Método de pago
                item_metodo = QTableWidgetItem(c['metodo_pago'] or '')
                item_metodo.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
                self.tabla_compras.setItem(i, 3, item_metodo)
                # Productos (cantidad)
                item_prod = QTableWidgetItem(str(c['productos']))
                item_prod.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
                self.tabla_compras.setItem(i, 4, item_prod)
                # Botón de detalle (opcional, si quieres ver los productos de cada venta)
                btn_detalle = QPushButton("Ver detalle")
                btn_detalle.clicked.connect(lambda checked, vid=c['id']: self.ver_detalle(vid))
                self.tabla_compras.setCellWidget(i, 5, btn_detalle)
            
            # Si hay muchas compras, podrías mostrar un mensaje
            if len(compras) > 25:
                QMessageBox.information(self, "Información", 
                                       f"Se muestran {len(compras)} compras. Puede tardar un poco.")
        except Exception as e:
            print(f"ERROR: {e}")
            QMessageBox.critical(self, "Error", f"No se pudo cargar el historial: {e}")

    def closeEvent(self, event):
        self.modelo.cerrar()
        event.accept()