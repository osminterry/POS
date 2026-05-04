import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QTableWidget, QTableWidgetItem, QPushButton, QHeaderView

from modules.clientes import Clientes

class BuscadorCliente(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar cliente")
        self.resize(600, 400)
        self.cliente_seleccionado = None
        self.modelo = Clientes()

        layout = QVBoxLayout(self)

        # Campo de búsqueda
        self.txt_buscar = QLineEdit()
        self.txt_buscar.setPlaceholderText("Escriba nombre o apellidos para buscar...")
        self.txt_buscar.textChanged.connect(self.buscar)
        layout.addWidget(self.txt_buscar)

        # Tabla de resultados
        self.tabla = QTableWidget()
        self.tabla.setColumnCount(4)
        self.tabla.setHorizontalHeaderLabels(["ID", "Nombre", "Apellidos", "Teléfono"])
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

        # Cargar todos los clientes al inicio
        self.buscar("")

    def buscar(self, texto):
        if texto:
            clientes = self.modelo.buscar_por_nombre(texto)
        else:
            clientes = self.modelo.listar_todos()
        self.tabla.setRowCount(len(clientes))
        for i, c in enumerate(clientes):
            self.tabla.setItem(i, 0, QTableWidgetItem(str(c['id'])))
            self.tabla.setItem(i, 1, QTableWidgetItem(c['nombre']))
            self.tabla.setItem(i, 2, QTableWidgetItem(c['apellidos'] or ''))
            self.tabla.setItem(i, 3, QTableWidgetItem(c['telefono'] or ''))
        self.tabla.hideColumn(0)  # Ocultar ID

    def seleccionar(self):
        fila = self.tabla.currentRow()
        if fila >= 0:
            id_item = self.tabla.item(fila, 0)
            if id_item:
                self.cliente_seleccionado = int(id_item.text())
                # También guardamos el nombre para mostrarlo
                nombre = self.tabla.item(fila, 1).text()
                apellidos = self.tabla.item(fila, 2).text()
                self.nombre_completo = f"{nombre} {apellidos}".strip()
                self.accept()