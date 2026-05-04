# package/views/pantalla_clientes.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QWidget, QTableWidgetItem, QMessageBox, QHeaderView, QDialog, QFileDialog 
from package.ui_compiled.pantalla_clientes_ui import Ui_PantallaClientes
from modules.clientes import Clientes
from package.views.dialogo_cliente import DialogoCliente
from package.views.historial_compras import HistorialComprasDialog

class PantallaClientes(QWidget, Ui_PantallaClientes):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        
        # Conectar con el modelo
        self.modelo = Clientes()
        
        # Configurar tabla
        self.configurar_tabla()
        
        # Conectar botones
        self.btn_buscar.clicked.connect(self.buscar_clientes)
        self.btn_nuevo.clicked.connect(self.nuevo_cliente)
        self.btn_editar.clicked.connect(self.editar_cliente)
        self.btn_historial.clicked.connect(self.ver_historial)
        self.btn_eliminar.clicked.connect(self.eliminar_cliente)
        self.txt_buscar.returnPressed.connect(self.buscar_clientes)
        self.btn_importar_excel.clicked.connect(self.importar_clientes_excel)
        
        # Conectar botones de Excel
        self.btn_plantilla_excel.clicked.connect(self.generar_plantilla_clientes)
        self.btn_importar_excel.clicked.connect(self.importar_clientes_excel)
        
        # Cargar datos
        self.cargar_clientes()
    
    def configurar_tabla(self):
        """Configura las columnas de la tabla"""
        self.tabla_clientes.setColumnCount(7)
        self.tabla_clientes.setHorizontalHeaderLabels(
            ["ID", "Nombre", "Apellidos", "Teléfono", "Email", "Puntos", "Compras"]
        )
        self.tabla_clientes.setColumnHidden(0, True)  # Ocultar ID
        self.tabla_clientes.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tabla_clientes.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        # Opcional: permitir redimensionamiento de columnas
        header = self.tabla_clientes.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionsMovable(True)
        header.setSectionsClickable(True)
        for i in range(7):
            header.setSectionResizeMode(i, QHeaderView.Interactive)
        # Anchos sugeridos
        self.tabla_clientes.setColumnWidth(1, 150)  # Nombre
        self.tabla_clientes.setColumnWidth(2, 150)  # Apellidos
        self.tabla_clientes.setColumnWidth(3, 100)  # Teléfono
        self.tabla_clientes.setColumnWidth(4, 200)  # Email
        self.tabla_clientes.setColumnWidth(5, 60)   # Puntos
        self.tabla_clientes.setColumnWidth(6, 70)   # Compras

    def generar_plantilla_clientes(self):
        from modules.importador import generar_plantilla_clientes
        
        archivo, _ = QFileDialog.getSaveFileName(
            self, "Guardar plantilla de clientes", "plantilla_clientes.xlsx", "Archivos Excel (*.xlsx)"
        )
        if archivo:
            if generar_plantilla_clientes(archivo):
                QMessageBox.information(self, "Éxito", f"Plantilla guardada en:\n{archivo}")
            else:
                QMessageBox.critical(self, "Error", "No se pudo generar la plantilla.")

    def importar_clientes_excel(self):
        from modules.importador import importar_clientes
        

        archivo, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo Excel de clientes", "", "Archivos Excel (*.xlsx)"
        )
        if archivo:
            resultado = importar_clientes(archivo)
            QMessageBox.information(self, "Importación", resultado)
            self.cargar_clientes()   # refrescar la tabla


    def cargar_clientes(self, filtro=""):
        if filtro:
            clientes = self.modelo.buscar_por_nombre(filtro)
        else:
            clientes = self.modelo.listar_todos()

        self.tabla_clientes.setRowCount(len(clientes))

        for i, c in enumerate(clientes):
            self.tabla_clientes.setItem(i, 0, QTableWidgetItem(str(c['id'])))
            self.tabla_clientes.setItem(i, 1, QTableWidgetItem(c['nombre']))
            self.tabla_clientes.setItem(i, 2, QTableWidgetItem(c['apellidos'] or ''))
            self.tabla_clientes.setItem(i, 3, QTableWidgetItem(c['telefono'] or ''))
            self.tabla_clientes.setItem(i, 4, QTableWidgetItem(c['email'] or ''))
            self.tabla_clientes.setItem(i, 5, QTableWidgetItem(str(c['puntos'])))
            self.tabla_clientes.setItem(i, 6, QTableWidgetItem(str(c['compras'])))  # Nueva columna
    
    def buscar_clientes(self):
        """Busca clientes por nombre"""
        filtro = self.txt_buscar.text()
        self.cargar_clientes(filtro)
    
    def nuevo_cliente(self):
        dialogo = DialogoCliente(self)
        if dialogo.exec_() == QDialog.Accepted:
            datos = dialogo.datos_cliente
            try:
                self.modelo.crear_cliente(
                    nombre=datos['nombre'],
                    apellidos=datos['apellidos'],
                    telefono=datos['telefono'],
                    email=datos['email'],
                    direccion=datos['direccion'],
                    puntos=datos['puntos']  # normalmente 0
                )
                self.cargar_clientes()
                QMessageBox.information(self, "Éxito", "Cliente creado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear el cliente:\n{str(e)}")
    
    def editar_cliente(self):
        fila = self.tabla_clientes.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un cliente")
            return

        cliente_id = int(self.tabla_clientes.item(fila, 0).text())
        cliente = self.modelo.buscar_por_id(cliente_id)
        if not cliente:
            QMessageBox.critical(self, "Error", "No se pudo obtener la información del cliente.")
            return

        dialogo = DialogoCliente(self, cliente=cliente)
        if dialogo.exec_() == QDialog.Accepted:
            datos = dialogo.datos_cliente
            try:
                self.modelo.actualizar_cliente(
                    cliente_id=cliente_id,
                    nombre=datos['nombre'],
                    apellidos=datos['apellidos'],
                    telefono=datos['telefono'],
                    email=datos['email'],
                    direccion=datos['direccion'],
                    puntos=datos['puntos']
                )
                self.cargar_clientes()
                QMessageBox.information(self, "Éxito", "Cliente actualizado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo actualizar el cliente:\n{str(e)}")
    
    def ver_historial(self):
        fila = self.tabla_clientes.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un cliente")
            return

        cliente_id = int(self.tabla_clientes.item(fila, 0).text())
        nombre = self.tabla_clientes.item(fila, 1).text()
        apellidos = self.tabla_clientes.item(fila, 2).text() or ''
        cliente_nombre = f"{nombre} {apellidos}".strip()

        dialogo = HistorialComprasDialog(cliente_id, cliente_nombre, self)
        dialogo.exec_()
    
    def eliminar_cliente(self):
        fila = self.tabla_clientes.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un cliente")
            return
        
        respuesta = QMessageBox.question(
            self, "Confirmar",
            "¿Eliminar cliente? (No se puede deshacer)",
            QMessageBox.Yes | QMessageBox.No
        )
        if respuesta == QMessageBox.Yes:
            cliente_id = int(self.tabla_clientes.item(fila, 0).text())
            if self.modelo.eliminar_cliente(cliente_id):
                self.cargar_clientes()
                QMessageBox.information(self, "Éxito", "Cliente eliminado")
            else:
                QMessageBox.critical(self, "Error", "No se pudo eliminar (tiene ventas asociadas)")