# package/views/pantalla_productos.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QWidget, QTableWidgetItem, QMessageBox, QHeaderView, QDialog, QAbstractItemView, QFileDialog
from package.ui_compiled.pantalla_productos_ui import Ui_PantallaProductos
from package.views.dialogo_lote import DialogoLote
from PyQt5.QtCore import Qt
from package.views.dialogo_producto import DialogoProducto
from modules.lotes import Lotes
from modules.productos import Productos
from modules.table_models import LotesTableModel
from modules.importador import importar_productos

class PantallaProductos(QWidget, Ui_PantallaProductos):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        
        # Crear el modelo de lotes y asignarlo a la tabla
        self.lotes_model = LotesTableModel()
        self.tabla_lotes.setModel(self.lotes_model)

        # Configurar el header de la tabla de lotes
        self.configurar_header_lotes()        

        # Aplicar configuración centralizada de tablas
        self.configurar_tablas()

        # ========== CONEXIONES ==========
        self.btn_buscar.clicked.connect(self.buscar_productos)
        self.btn_nuevo.clicked.connect(self.nuevo_producto)
        self.btn_editar.clicked.connect(self.editar_producto)
        self.btn_eliminar.clicked.connect(self.eliminar_producto)
        self.btn_nuevo_lote.clicked.connect(self.abrir_nuevo_lote)
        self.tabla_productos.itemSelectionChanged.connect(self.mostrar_lotes_producto_seleccionado)
        
        # Conectar botones de Excel
        self.btn_importar_excel.clicked.connect(self.importar_productos_excel)
        self.btn_plantilla_excel.clicked.connect(self.generar_plantilla_productos)
        
        # Modelo de productos
        self.modelo = Productos()

        # ========== CARGA INICIAL ==========
        self.cargar_productos()

    def configurar_tablas(self):
        """Configura columnas, encabezados y redimensionamiento de la tabla de productos."""
        # ---------- TABLA PRODUCTOS ----------
        self.tabla_productos.setColumnCount(6)
        self.tabla_productos.setHorizontalHeaderLabels(
            ["ID", "Código", "Nombre", "Categoría", "Precio", "Stock"]
        )
        self.tabla_productos.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)

        header = self.tabla_productos.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSectionsMovable(True)
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(False)

        self.tabla_productos.setColumnHidden(0, True)
        header.setSectionResizeMode(2, QHeaderView.Stretch)  # Columna "Nombre" se estira

    def generar_plantilla_productos(self):
        from modules.importador import generar_plantilla_productos
        

        archivo, _ = QFileDialog.getSaveFileName(
            self, "Guardar plantilla de productos", "plantilla_productos.xlsx", "Archivos Excel (*.xlsx)"
        )
        if archivo:
            if generar_plantilla_productos(archivo):
                QMessageBox.information(self, "Éxito", f"Plantilla guardada en:\n{archivo}")
            else:
                QMessageBox.critical(self, "Error", "No se pudo generar la plantilla.")

    def importar_productos_excel(self):          

        archivo, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar archivo Excel de productos", "", "Archivos Excel (*.xlsx)"
        )
        if archivo:
            resultado = importar_productos(archivo)
            QMessageBox.information(self, "Importación", resultado)
            self.cargar_productos()   # refrescar la tabla

    def configurar_header_lotes(self):
        """Configura el header de la tabla de lotes para permitir redimensionamiento interactivo."""
        header = self.tabla_lotes.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionsMovable(True)
        header.setSectionsClickable(True)

        # Todas las columnas en modo interactivo
        for i in range(6):  # 6 columnas
            header.setSectionResizeMode(i, QHeaderView.Interactive)

        # Anchos iniciales
        self.tabla_lotes.setColumnWidth(1, 80)   # Código Lote
        self.tabla_lotes.setColumnWidth(2, 100)  # Fecha
        self.tabla_lotes.setColumnWidth(3, 80)   # Cantidad
        self.tabla_lotes.setColumnWidth(4, 80)   # Precio
        self.tabla_lotes.setColumnWidth(5, 250)  # Proveedor

        # Ocultar la primera columna (ID Lote)
        self.tabla_lotes.hideColumn(0)

        # Opcional: colores alternados en filas
        self.tabla_lotes.setAlternatingRowColors(True)

    def cargar_lotes(self, producto_id):
        """Carga los lotes del producto seleccionado en la tabla de lotes usando el modelo."""
        try:
            lotes_model_db = Lotes()
            lotes = lotes_model_db.listar_por_producto(producto_id)
            self.lotes_model.setLotes(lotes)
            self.tabla_lotes.resizeRowsToContents()
        except Exception as e:
            print(f"Error cargando lotes: {e}")

    def mostrar_lotes_producto_seleccionado(self):
        """Cuando se selecciona un producto, carga sus lotes en la tabla inferior."""
        fila = self.tabla_productos.currentRow()
        if fila < 0:
            self.tabla_lotes.setRowCount(0)
            return
        item_id = self.tabla_productos.item(fila, 0)  # Columna 0 sigue siendo el ID
        if not item_id:
            return
        producto_id = int(item_id.text())
        self.cargar_lotes(producto_id)
    
    
    def cargar_productos(self, filtro=""):
        """Carga productos desde la base de datos con alineaciones personalizadas"""
        if filtro:
            productos = self.modelo.buscar_por_nombre(filtro)
        else:
            productos = self.modelo.listar_todos()

        self.tabla_productos.setRowCount(len(productos))

        for i, p in enumerate(productos):
            # Columna 0: ID (dummy de 1px)
            item_id = QTableWidgetItem(str(p['id']))
            item_id.setFlags(Qt.ItemIsEnabled)  # type: ignore # No editable, no seleccionable
            self.tabla_productos.setItem(i, 0, item_id)

            # Columna 1: Código (izquierda)
            item_cod = QTableWidgetItem(p['codigo_barras'] or '')
            item_cod.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore
            self.tabla_productos.setItem(i, 1, item_cod)

            # Columna 2: Nombre (izquierda)
            item_nom = QTableWidgetItem(p['nombre'])
            item_nom.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # type: ignore
            self.tabla_productos.setItem(i, 2, item_nom)

            # Columna 3: Categoría (centrado)
            item_cat = QTableWidgetItem(p['categoria'] or '')
            item_cat.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            self.tabla_productos.setItem(i, 3, item_cat)

            # Columna 4: Precio (centrado)
            item_pre = QTableWidgetItem(f"${p['precio_venta']:.2f}")
            item_pre.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            self.tabla_productos.setItem(i, 4, item_pre)

            # Columna 5: Stock (centrado)
            item_stk = QTableWidgetItem(str(p['stock']))
            item_stk.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)  # type: ignore
            self.tabla_productos.setItem(i, 5, item_stk)

        # Restaurar configuración de la columna dummy
        self.tabla_productos.setColumnWidth(0, 1)
        self.tabla_productos.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        
        self.tabla_productos.resizeRowsToContents()
        
    def buscar_productos(self):
        """Busca productos por nombre"""
        filtro = self.txt_buscar.text()
        self.cargar_productos(filtro)
    
    def nuevo_producto(self):
        dialogo = DialogoProducto(self)
        if dialogo.exec_() == QDialog.Accepted:
            datos_prod = dialogo.datos_producto
            print("DEBUG [pantalla]: datos_prod =", datos_prod) 
            try:
                datos_prod = dialogo.datos_producto
                print("DEBUG [pantalla]: datos_prod recibido =", datos_prod)
                if not datos_prod:
                    raise Exception("El diccionario de producto está vacío (error interno).")

                # Verificar que las claves necesarias existan
                required_keys = ['codigo_barras', 'nombre', 'descripcion', 'categoria', 'precio_compra', 'precio_venta', 'stock_minimo', 'proveedor_id', 'activo']
                for key in required_keys:
                    if key not in datos_prod:
                        raise Exception(f"Falta la clave '{key}' en los datos del producto.")

                nuevo_id = self.modelo.crear_producto(
                    codigo_barras=datos_prod['codigo_barras'],
                    nombre=datos_prod['nombre'],
                    descripcion=datos_prod['descripcion'],
                    categoria=datos_prod['categoria'],
                    precio_compra=datos_prod['precio_compra'],
                    precio_venta=datos_prod['precio_venta'],
                    stock=0,
                    stock_minimo=datos_prod['stock_minimo'],
                    proveedor_id=datos_prod['proveedor_id']
                )

                if dialogo.datos_lote:
                    lotes_model = Lotes()
                    codigo_lote = lotes_model.generar_siguiente_codigo_lote(nuevo_id)
                    lote_id = lotes_model.insertar(
                        producto_id=nuevo_id,
                        cantidad_inicial=dialogo.datos_lote['cantidad'],
                        precio_unitario=dialogo.datos_lote['precio_compra'],
                        codigo_lote=codigo_lote,
                        proveedor_id=dialogo.datos_lote['proveedor_id'],
                        fecha_vencimiento=dialogo.datos_lote['fecha_vencimiento'],
                        activo=1
                    )
                    if not lote_id:
                        raise Exception("No se pudo crear el lote.")

                self.cargar_productos()
                QMessageBox.information(self, "Éxito", "Producto y lote creados correctamente.")

            except KeyError as e:
                QMessageBox.critical(self, "Error", f"Falta clave en los datos del producto: {e}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear el producto:\n{str(e)}")
            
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
            datos_lote = getattr(dialogo, 'datos_lote', None)
            if not datos_lote:
                QMessageBox.critical(self, "Error", "No se recibieron datos del lote.")
                return

            try:
                lotes_model = Lotes()
                # Si el diálogo no generó código, lo generamos aquí
                if not datos_lote.get('codigo_lote'):
                    datos_lote['codigo_lote'] = lotes_model.generar_siguiente_codigo_lote(producto_id)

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
                    raise Exception("El modelo no devolvió un ID de lote.")

                QMessageBox.information(self, "Éxito", "Lote creado correctamente.")
                self.mostrar_lotes_producto_seleccionado()  # Refresca la tabla de lotes
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear el lote:\n{str(e)}")
            
        
    def editar_producto(self):
        """Editar producto seleccionado"""
        fila = self.tabla_productos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un producto")
            return

        producto_id = int(self.tabla_productos.item(fila, 0).text())
        producto = self.modelo.buscar_por_id(producto_id)
        if not producto:
            QMessageBox.critical(self, "Error", "No se pudo obtener la información del producto.")
            return

        dialogo = DialogoProducto(self, producto=producto)
        if dialogo.exec_() == QDialog.Accepted:
            datos_prod = dialogo.datos_producto
            try:
                # Actualizar el producto (necesitas un método en el modelo)
                # Por ahora, asumimos que existe un método actualizar_producto
                self.modelo.actualizar_producto(datos_prod)
                self.cargar_productos()
                QMessageBox.information(self, "Éxito", "Producto actualizado correctamente.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo actualizar el producto:\n{str(e)}")
    
    def eliminar_producto(self):
        """Eliminar producto seleccionado"""
        fila = self.tabla_productos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un producto")
            return
        
        respuesta = QMessageBox.question(
            self, "Confirmar",
            "¿Eliminar producto? (No se puede deshacer)",
            QMessageBox.Yes | QMessageBox.No
        )
        if respuesta == QMessageBox.Yes:
            producto_id = int(self.tabla_productos.item(fila, 0).text())
            if self.modelo.eliminar_producto(producto_id):
                self.cargar_productos()
                QMessageBox.information(self, "Éxito", "Producto eliminado")
            else:
                QMessageBox.critical(self, "Error", "No se pudo eliminar (tiene ventas asociadas)")
    
    def actualizar_stock(self):
        """Actualizar stock del producto seleccionado"""
        fila = self.tabla_productos.currentRow()
        if fila < 0:
            QMessageBox.warning(self, "Seleccionar", "Selecciona un producto")
            return
        QMessageBox.information(self, "Próximamente", "Actualizar stock")