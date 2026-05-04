import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QTableWidget, QTableWidgetItem, QPushButton, QHeaderView


from modules.productos import Productos

class BuscadorProducto(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar producto")
        self.resize(600, 400)
        self.producto_seleccionado = None
        self.modelo = Productos()

        layout = QVBoxLayout(self)

        # Campo de búsqueda
        self.txt_buscar = QLineEdit()
        self.txt_buscar.setPlaceholderText("Escriba para buscar...")
        self.txt_buscar.textChanged.connect(self.buscar)
        layout.addWidget(self.txt_buscar)

        # Tabla de resultados
        self.tabla = QTableWidget()
        self.tabla.setColumnCount(3)
        self.tabla.setHorizontalHeaderLabels(["ID", "Nombre", "Código"])
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.setSelectionMode(QTableWidget.SingleSelection)
        self.tabla.doubleClicked.connect(self.seleccionar)
        layout.addWidget(self.tabla)

        # Botones
        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("Seleccionar")
        btn_ok.clicked.connect(self.seleccionar)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

        # Cargar todos los productos al inicio
        self.buscar("")

    def buscar(self, texto):
        if texto:
            productos = self.modelo.buscar_por_nombre(texto)
        else:
            productos = self.modelo.listar_todos()
        self.tabla.setRowCount(len(productos))
        for i, p in enumerate(productos):
            self.tabla.setItem(i, 0, QTableWidgetItem(str(p['id'])))
            self.tabla.setItem(i, 1, QTableWidgetItem(p['nombre']))
            self.tabla.setItem(i, 2, QTableWidgetItem(p['codigo_barras'] or ''))
        self.tabla.hideColumn(0)  # Ocultar ID

    def seleccionar(self):
        fila = self.tabla.currentRow()
        if fila >= 0:
            id_item = self.tabla.item(fila, 0)
            if id_item:
                self.producto_seleccionado = int(id_item.text())
                self.accept()