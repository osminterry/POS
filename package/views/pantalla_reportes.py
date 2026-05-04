# package/views/pantalla_reportes.py

# Obtener la ruta absoluta de la raíz del proyecto (POS)
import sys
import os
import csv

ruta_base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ruta_base not in sys.path:
    sys.path.insert(0, ruta_base)


from PyQt5.QtWidgets import (
    QWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QFileDialog, QVBoxLayout, QHBoxLayout
)
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QTextDocument, QPainter, QColor
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtChart import (
    QChart, QChartView, QBarSeries, QBarSet,
    QBarCategoryAxis, QValueAxis
)

from package.ui_compiled.pantalla_reportes_ui import Ui_PantallaReportes
from modules.reportes import Reportes
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from datetime import datetime

# Constantes de alineación manuales (valores de Qt)
ALIGN_LEFT = 0x0001
ALIGN_CENTER = 0x0004
ALIGN_RIGHT = 0x0002
ALIGN_VCENTER = 0x0080

def formatear_numero(valor):
    """Formatea número con separador de miles (.) y decimales (,)"""
    entero, decimal = f"{valor:.2f}".split('.')
    # Agregar separador de miles cada 3 dígitos
    entero_con_sep = ""
    for i, digito in enumerate(reversed(entero)):
        if i > 0 and i % 3 == 0:
            entero_con_sep = "." + entero_con_sep
        entero_con_sep = digito + entero_con_sep
    return f"${entero_con_sep},{decimal}"
    

def formatear_etiqueta(texto, max_len=15):
    """
    Divide el texto en dos líneas si es demasiado largo para el gráfico.
    Busca un espacio para partir, o si no, parte a la mitad.
    """
    if len(texto) <= max_len:
        return texto
    # Buscar el último espacio antes de max_len
    espacio = texto.rfind(' ', 0, max_len)
    if espacio > 0:
        return texto[:espacio] + '\n' + texto[espacio+1:]
    else:
        # Si no hay espacio, partir a la mitad
        mitad = max_len // 2
        return texto[:mitad] + '\n' + texto[mitad:]

class PantallaReportes(QWidget, Ui_PantallaReportes):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        
        # Conectar con el modelo
        self.modelo = Reportes()
        
        # Configurar fechas por defecto (últimos 30 días)
        self.date_inicio.setDate(QDate.currentDate().addDays(-30))
        self.date_fin.setDate(QDate.currentDate())
        
        # Configurar tabla
        self.configurar_tabla()
        
        # Conectar botones
        self.btn_generar.clicked.connect(self.generar_reporte)
        self.btn_exportar_csv.clicked.connect(self.exportar_csv)
        self.btn_exportar_pdf.clicked.connect(self.exportar_pdf)
        
        # Generar reporte por defecto
        self.cmb_tipo_reporte.setCurrentIndex(0)
        self.generar_reporte()
    
    def configurar_tabla(self):
        """Configura las columnas según el tipo de reporte"""
        pass
    
    def generar_reporte(self):
        """Genera el reporte según el tipo seleccionado"""
        
        # Validar fechas
        fecha_inicio = self.date_inicio.date()
        fecha_fin = self.date_fin.date()
        
        if fecha_inicio > fecha_fin:
            QMessageBox.warning(self, "Fechas inválidas", 
                               "La fecha de inicio no puede ser mayor que la fecha final.")
            return
        
        tipo = self.cmb_tipo_reporte.currentText()
        
        # Convertir a string
        fecha_inicio_str = fecha_inicio.toString("yyyy-MM-dd")
        fecha_fin_str = fecha_fin.toString("yyyy-MM-dd")
        
        try:
            if tipo == "Ventas por día":
                datos = self.modelo.ventas_periodo(fecha_inicio_str, fecha_fin_str)
                self.mostrar_ventas_por_dia(datos)
                self.actualizar_grafico(datos, tipo)
                
            elif tipo == "Productos más vendidos":
                datos = self.modelo.productos_mas_vendidos(10, fecha_inicio_str, fecha_fin_str)
                self.mostrar_productos_vendidos(datos)
                self.actualizar_grafico(datos, tipo)
                
            elif tipo == "Clientes frecuentes":
                datos = self.modelo.clientes_frecuentes(20)
                self.mostrar_clientes_frecuentes(datos)
                self.actualizar_grafico(datos, tipo)
                
            elif tipo == "Stock bajo":
                datos = self.modelo.productos_stock_bajo()
                self.mostrar_stock_bajo(datos)
                self.actualizar_grafico(datos, tipo)
                
            # NUEVOS REPORTES
            elif tipo == "General de productos":
                datos = self.modelo.reporte_general_productos()
                self.mostrar_reporte_general_productos(datos)
                # No hay gráfico para este reporte
                self.actualizar_grafico(datos, tipo)
                
            elif tipo == "General de clientes":
                datos = self.modelo.reporte_general_clientes()
                self.mostrar_reporte_general_clientes(datos)
                self.actualizar_grafico(datos, tipo)
                
            else:
                QMessageBox.warning(self, "Tipo no válido", "Selecciona un tipo de reporte")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo generar el reporte:\n{str(e)}")
    
    def mostrar_ventas_por_dia(self, datos):
        """Muestra ventas agrupadas por día"""
        self.tabla_reportes.setColumnCount(3)
        self.tabla_reportes.setHorizontalHeaderLabels(["Fecha", "Ventas", "Total"])
        
        # Alinear primer encabezado a izquierda y centro vertical
        self.tabla_reportes.horizontalHeaderItem(0).setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
        
        self.tabla_reportes.setRowCount(len(datos))
        
        for i, row in enumerate(datos):
            # Fecha (izquierda, centro vertical)
            item_fecha = QTableWidgetItem(row['dia'])
            item_fecha.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 0, item_fecha)
            
            # Ventas (centrado, centro vertical)
            item_ventas = QTableWidgetItem(str(row['ventas']))
            item_ventas.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 1, item_ventas)
            
            # Total (centrado, centro vertical) con formato
            item_total = QTableWidgetItem(formatear_numero(row['total']))
            item_total.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 2, item_total)
        
        self.tabla_reportes.resizeColumnsToContents()


    def mostrar_reporte_general_productos(self, datos):
        """Muestra el reporte general de productos"""
        self.tabla_reportes.setColumnCount(4)
        self.tabla_reportes.setHorizontalHeaderLabels(["Producto", "Precio", "Stock", "Valor total"])
        # Alinear encabezados
        self.tabla_reportes.horizontalHeaderItem(0).setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
        self.tabla_reportes.horizontalHeaderItem(1).setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
        self.tabla_reportes.horizontalHeaderItem(2).setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
        self.tabla_reportes.horizontalHeaderItem(3).setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)

        self.tabla_reportes.setRowCount(len(datos))
        for i, row in enumerate(datos):
            # Producto
            item_prod = QTableWidgetItem(row['nombre'])
            item_prod.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 0, item_prod)
            # Precio
            item_pre = QTableWidgetItem(formatear_numero(row['precio_venta']))
            item_pre.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 1, item_pre)
            # Stock
            item_stock = QTableWidgetItem(str(row['stock']))
            item_stock.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 2, item_stock)
            # Valor total
            item_valor = QTableWidgetItem(formatear_numero(row['valor_total']))
            item_valor.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 3, item_valor)

        self.tabla_reportes.resizeColumnsToContents()
        self.tabla_reportes.setColumnWidth(0, 300)

    def mostrar_reporte_general_clientes(self, datos):
        """Muestra el reporte general de clientes"""
        self.tabla_reportes.setColumnCount(4)
        self.tabla_reportes.setHorizontalHeaderLabels(["Cliente", "Teléfono", "Total comprado", "Puntos"])
        # Alinear encabezados
        self.tabla_reportes.horizontalHeaderItem(0).setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
        self.tabla_reportes.horizontalHeaderItem(1).setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
        self.tabla_reportes.horizontalHeaderItem(2).setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
        self.tabla_reportes.horizontalHeaderItem(3).setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)

        self.tabla_reportes.setRowCount(len(datos))
        for i, row in enumerate(datos):
            nombre_completo = f"{row['nombre']} {row['apellidos'] or ''}".strip()
            # Cliente
            item_cliente = QTableWidgetItem(nombre_completo)
            item_cliente.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 0, item_cliente)
            # Teléfono
            item_tel = QTableWidgetItem(row['telefono'] or '')
            item_tel.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 1, item_tel)
            # Total comprado
            item_total = QTableWidgetItem(formatear_numero(row['total_comprado']))
            item_total.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 2, item_total)
            # Puntos
            item_puntos = QTableWidgetItem(str(row['puntos']))
            item_puntos.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 3, item_puntos)

        self.tabla_reportes.resizeColumnsToContents()
        self.tabla_reportes.setColumnWidth(0, 300)


    def mostrar_productos_vendidos(self, datos):
        """Muestra los productos más vendidos en la tabla inferior (con columna # y precio)"""
        print("🔍 VERIFICANDO ORDEN DESDE LA VISTA:")
        for i, p in enumerate(datos[:5]):
            print(f"   {i+1}. {p['nombre']} - {p['unidades_vendidas']} uds")

        self.tabla_reportes.setColumnCount(6)  # Ahora 6 columnas
        self.tabla_reportes.setHorizontalHeaderLabels(["#", "Producto", "Categoría", "Precio", "Unidades", "Monto"])

        # Alinear encabezados
        header = self.tabla_reportes.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignCenter)  # type: ignore
        self.tabla_reportes.horizontalHeaderItem(1).setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)

        self.tabla_reportes.setRowCount(len(datos))

        for i, p in enumerate(datos):
            # Columna #
            item_num = QTableWidgetItem(str(i + 1))
            item_num.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 0, item_num)

            # Producto
            item_prod = QTableWidgetItem(p['nombre'])
            item_prod.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 1, item_prod)

            # Categoría
            categoria = p['categoria'] or ''
            item_cat = QTableWidgetItem(categoria)
            item_cat.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 2, item_cat)

            # Precio (maneja None)
            precio_valor = p['precio_venta'] if p['precio_venta'] is not None else 0
            item_precio = QTableWidgetItem(formatear_numero(precio_valor))
            item_precio.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 3, item_precio)

            # Unidades
            item_unid = QTableWidgetItem(str(p['unidades_vendidas']))
            item_unid.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 4, item_unid)

            # Monto
            item_total = QTableWidgetItem(formatear_numero(p['total_generado']))
            item_total.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 5, item_total)

        self.tabla_reportes.resizeColumnsToContents()
        self.tabla_reportes.setColumnWidth(0, 40)
        self.tabla_reportes.setColumnWidth(1, 300)
        self.tabla_reportes.setColumnWidth(2, 100)
        self.tabla_reportes.setColumnWidth(3, 80)

    def mostrar_clientes_frecuentes(self, datos):
        """Muestra los clientes con más compras"""
        self.tabla_reportes.setColumnCount(4)
        self.tabla_reportes.setHorizontalHeaderLabels(["Cliente", "Compras", "Total", "Última compra"])
        
        # Alinear primer encabezado a izquierda y centro vertical
        self.tabla_reportes.horizontalHeaderItem(0).setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
        
        self.tabla_reportes.setRowCount(len(datos))
        
        for i, c in enumerate(datos):
            # Cliente (izquierda, centro vertical)
            item_cliente = QTableWidgetItem(f"{c['nombre']} {c['apellidos']}")
            item_cliente.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 0, item_cliente)
            
            # Compras (centrado, centro vertical)
            item_compras = QTableWidgetItem(str(c['compras']))
            item_compras.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 1, item_compras)
            
            # Total (centrado, centro vertical) con formato
            item_total = QTableWidgetItem(formatear_numero(c['total_gastado']))
            item_total.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 2, item_total)
            
            # Última compra (centrado, centro vertical)
            item_fecha = QTableWidgetItem(str(c['ultima_compra'])[:10])
            item_fecha.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 3, item_fecha)
        
        self.tabla_reportes.resizeColumnsToContents()

    def mostrar_stock_bajo(self, datos):
        """Muestra productos con stock bajo"""
        # Filtrar stocks negativos
        datos_filtrados = [p for p in datos if p['stock'] >= 0]
        
        self.tabla_reportes.setColumnCount(4)
        self.tabla_reportes.setHorizontalHeaderLabels(["Producto", "Stock", "Mínimo", "Valor"])
        
        # Alinear primer encabezado a izquierda y centro vertical
        self.tabla_reportes.horizontalHeaderItem(0).setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
        
        self.tabla_reportes.setRowCount(len(datos_filtrados))
        
        for i, p in enumerate(datos_filtrados):
            # Producto (izquierda, centro vertical)
            item_prod = QTableWidgetItem(p['nombre'])
            item_prod.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 0, item_prod)
            
            # Stock (centrado, centro vertical)
            item_stock = QTableWidgetItem(str(p['stock']))
            item_stock.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 1, item_stock)
            
            # Mínimo (centrado, centro vertical)
            stock_minimo = p['stock_minimo'] if 'stock_minimo' in p.keys() else 'N/A'
            item_min = QTableWidgetItem(str(stock_minimo))
            item_min.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 2, item_min)
            
            # Valor (centrado, centro vertical) con formato
            item_valor = QTableWidgetItem(formatear_numero(p['valor']))
            item_valor.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            self.tabla_reportes.setItem(i, 3, item_valor)
        
        self.tabla_reportes.resizeColumnsToContents()

    def exportar_csv(self):
        """Exporta la tabla actual a CSV"""
        if self.tabla_reportes.rowCount() == 0:
            QMessageBox.warning(self, "Sin datos", "No hay datos para exportar")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Guardar CSV", "", "Archivos CSV (*.csv)"
        )
        if not filename:
            return
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                
                # Escribir encabezados
                headers = []
                for col in range(self.tabla_reportes.columnCount()):
                    headers.append(self.tabla_reportes.horizontalHeaderItem(col).text())
                writer.writerow(headers)
                
                # Escribir datos
                for row in range(self.tabla_reportes.rowCount()):
                    row_data = []
                    for col in range(self.tabla_reportes.columnCount()):
                        item = self.tabla_reportes.item(row, col)
                        row_data.append(item.text() if item else '')
                    writer.writerow(row_data)
            
            QMessageBox.information(self, "Éxito", f"Reporte exportado a:\n{filename}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo exportar:\n{str(e)}")

    def exportar_pdf(self):
        """Exporta la tabla actual a PDF"""
        if self.tabla_reportes.rowCount() == 0:
            QMessageBox.warning(self, "Sin datos", "No hay datos para exportar")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Guardar PDF", "", "Archivos PDF (*.pdf)"
        )
        if not filename:
            return
        
        try:
            # Generar HTML de la tabla manualmente
            html = "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse; width: 100%;'>\n"
            
            # Encabezados
            html += "<thead><tr style='background-color: #3498db; color: white;'>\n"
            for col in range(self.tabla_reportes.columnCount()):
                header = self.tabla_reportes.horizontalHeaderItem(col)
                if header:
                    html += f"<th>{header.text()}</th>\n"
            html += "</tr></thead>\n"
            
            # Datos
            html += "<tbody>\n"
            for row in range(self.tabla_reportes.rowCount()):
                html += "<tr>"
                for col in range(self.tabla_reportes.columnCount()):
                    item = self.tabla_reportes.item(row, col)
                    texto = item.text() if item else ""
                    html += f"<td>{texto}</td>"
                html += "</tr>\n"
            html += "</tbody>\n</table>\n"
            
            # Añadir encabezado del reporte
            fecha_reporte = datetime.now().strftime("%d/%m/%Y %H:%M")
            titulo = f"<h2>Reporte: {self.cmb_tipo_reporte.currentText()}</h2>"
            periodo = f"<p>Período: {self.date_inicio.date().toString('dd/MM/yyyy')} - {self.date_fin.date().toString('dd/MM/yyyy')}</p>"
            fecha_generado = f"<p>Generado: {fecha_reporte}</p>"
            
            html_completo = f"""
            <html>
            <head>
                <meta charset="utf-8">
                <style>
                    body {{ font-family: Arial; margin: 20px; }}
                    h2 {{ color: #2c3e50; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th {{ background-color: #3498db; color: white; padding: 8px; }}
                    td {{ border: 1px solid #ddd; padding: 6px; }}
                    tr:nth-child(even) {{ background-color: #f2f2f2; }}
                </style>
            </head>
            <body>
                {titulo}
                {periodo}
                {fecha_generado}
                <br>
                {html}
            </body>
            </html>
            """
            
            # Configurar impresora PDF
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(filename)
            printer.setPageSize(QPrinter.A4)
            printer.setPageMargins(15, 15, 15, 15, QPrinter.Millimeter)
            
            # Imprimir HTML a PDF
            doc = QTextDocument()
            doc.setHtml(html_completo)
            doc.print_(printer)
            
            QMessageBox.information(self, "Éxito", f"PDF guardado en:\n{filename}")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear el PDF:\n{str(e)}")
            
            
    def actualizar_grafico(self, datos, tipo_reporte):
        """Actualiza el gráfico según los datos del reporte"""
        
        # Para los reportes que son tablas sin gráfico, limpiamos el área
        if tipo_reporte in ("General de productos", "General de clientes"):
            layout = self.grafico_ventas.layout()
            if layout is None:
                self.grafico_ventas.setLayout(QVBoxLayout())
                layout = self.grafico_ventas.layout()
            # Limpiar widgets anteriores
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
            return
        
        # Asegurar que el widget tiene un layout
        if self.grafico_ventas.layout() is None:
            self.grafico_ventas.setLayout(QVBoxLayout())
        layout = self.grafico_ventas.layout()
        
        # Limpiar widgets anteriores del layout
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # Crear el gráfico según el tipo de reporte
        if tipo_reporte == "Ventas por día":
            chart_view = self._crear_grafico_ventas_dia(datos)
        elif tipo_reporte == "Productos más vendidos":
            chart_view = self._crear_grafico_productos(datos)
        elif tipo_reporte == "Clientes frecuentes":
            chart_view = self._crear_grafico_clientes(datos)
        elif tipo_reporte == "Stock bajo":
            chart_view = self._crear_grafico_stock_bajo(datos)
        else:
            # Si no es un tipo con gráfico, no hacemos nada
            return
        
        layout.addWidget(chart_view)
 
 
    def _crear_grafico_ventas_dia(self, datos):
        """Crea y retorna QChartView para ventas por día"""
        serie = QBarSeries()
        conjunto = QBarSet("Ventas ($)")
        categorias = []
        
        for fila in datos:
            conjunto.append(fila['total'])
            categorias.append(fila['dia'])
        
        serie.append(conjunto)
        
        chart = QChart()
        chart.addSeries(serie)
        chart.setTitle("Ventas por día")
        chart.setAnimationOptions(QChart.SeriesAnimations)  # type: ignore
        
        axisX = QBarCategoryAxis()
        axisX.append(categorias)
        chart.addAxis(axisX, Qt.AlignBottom)  # type: ignore
        serie.attachAxis(axisX)
        
        axisY = QValueAxis()
        axisY.setTitleText("Monto ($)")
        chart.addAxis(axisY, Qt.AlignLeft)  # type: ignore
        serie.attachAxis(axisY)
        
        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        return chart_view

    # ========== ETIQUETAS SOBRE LAS BARRAS (rotadas 90°) ==========
    def _crear_grafico_productos(self, datos):
        """Crea un contenedor horizontal con gráfico de barras Matplotlib y tabla leyenda."""
        if not datos:
            return None

        # Preparar datos (top 10)
        top = datos[:10]
        valores = [p['unidades_vendidas'] for p in top]
        n = len(valores)

        # ========== FIGURA Y EJES ==========
        fig = Figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)

        # ========== BARRAS ==========
        x_pos = range(n)
        bars = ax.bar(x_pos, valores, color='#2196F3', edgecolor='white', linewidth=0.5)

        # ========== ETIQUETAS SOBRE LAS BARRAS ==========
        for bar, valor in zip(bars, valores):
            height = bar.get_height()
            # Colocamos el texto centrado, rotado 90°, a 3 píxeles sobre la barra
            ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    str(valor),
                    ha='center', va='bottom', rotation=90, fontsize=8, color='black')

        # ========== EJE X (solo números 1,2,3...) ==========
        ax.set_xticks(x_pos)
        ax.set_xticklabels([str(i+1) for i in range(n)])
        ax.set_xlabel('')

        # ========== EJE Y ==========
        ax.set_ylabel('Unidades vendidas')
        ax.set_ylim(0, max(valores) * 1.15 if valores else 10)

        # ========== TÍTULO ==========
        ax.set_title('🏆 Top 10 productos más vendidos', fontsize=12, pad=10)

        # ========== ESTILO LIMPIO ==========
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(axis='y', linestyle='--', alpha=0.3)

        # ========== AJUSTAR MÁRGENES ==========
        fig.tight_layout()

        # ========== CANVAS PARA PyQt5 ==========
        canvas = FigureCanvas(fig)
        canvas.setFixedHeight(300)

        # ========== CONTENEDOR PRINCIPAL ==========
        contenedor = QWidget()
        layout_h = QHBoxLayout(contenedor)
        layout_h.setContentsMargins(0, 0, 0, 0)
        layout_h.setSpacing(10)

        # Gráfico a la izquierda (ocupa más espacio)
        layout_h.addWidget(canvas, 3)

        # ========== TABLA LEYENDA (derecha) ==========
        tabla_leyenda = QTableWidget(len(top), 2)
        tabla_leyenda.setHorizontalHeaderLabels(["#", "Producto"])
        tabla_leyenda.setFixedHeight(300)
        tabla_leyenda.setFixedWidth(220)
        tabla_leyenda.verticalHeader().setVisible(False)
        tabla_leyenda.setEditTriggers(QTableWidget.NoEditTriggers)
        tabla_leyenda.setAlternatingRowColors(True)

        header = tabla_leyenda.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        tabla_leyenda.setColumnWidth(0, 35)

        for i, p in enumerate(top):
            item_num = QTableWidgetItem(str(i + 1))
            item_num.setTextAlignment(ALIGN_CENTER | ALIGN_VCENTER)
            tabla_leyenda.setItem(i, 0, item_num)

            item_prod = QTableWidgetItem(p['nombre'])
            item_prod.setTextAlignment(ALIGN_LEFT | ALIGN_VCENTER)
            item_prod.setFlags(item_prod.flags() & ~Qt.ItemIsEditable)  # type: ignore
            item_prod.setToolTip(p['nombre'])
            tabla_leyenda.setItem(i, 1, item_prod)

        tabla_leyenda.setWordWrap(True)

        layout_h.addWidget(tabla_leyenda, 1)

        return contenedor

    def _contrast_color(self, color: QColor) -> QColor: 
        """Retorna blanco o negro según el brillo del color de fondo."""
        r, g, b = color.red(), color.green(), color.blue()
        luminancia = 0.299*r + 0.587*g + 0.114*b
        return QColor(0, 0, 0) if luminancia > 128 else QColor(255, 255, 255)

    def _crear_grafico_clientes(self, datos):
        """Crea y retorna QChartView para clientes frecuentes"""
        serie = QBarSeries()
        conjunto = QBarSet("Total gastado ($)")
        categorias = []
        
        for c in datos[:10]:
            conjunto.append(c['total_gastado'])
            nombre_completo = f"{c['nombre']} {c['apellidos']}"
            etiqueta = formatear_etiqueta(nombre_completo)   # ← AHORA USA LA FUNCIÓN
            categorias.append(etiqueta)
        
        serie.append(conjunto)
        
        chart = QChart()
        chart.addSeries(serie)
        chart.setTitle("Clientes frecuentes por gasto")
        chart.setAnimationOptions(QChart.SeriesAnimations)  # type: ignore
        
        axisX = QBarCategoryAxis()
        axisX.append(categorias)
        chart.addAxis(axisX, Qt.AlignBottom)  # type: ignore
        serie.attachAxis(axisX)
        
        axisY = QValueAxis()
        axisY.setTitleText("Monto ($)")
        chart.addAxis(axisY, Qt.AlignLeft)    # type: ignore
        serie.attachAxis(axisY)
        
        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        return chart_view

    def _crear_grafico_stock_bajo(self, datos):
        """Crea y retorna QChartView para stock bajo"""
        serie = QBarSeries()
        conjunto = QBarSet("Stock actual")
        categorias = []
        
        for p in datos[:10]:
            conjunto.append(p['stock'])
            nombre = formatear_etiqueta(p['nombre'])   # ← AHORA USA LA FUNCIÓN
            categorias.append(nombre)
        
        serie.append(conjunto)
        
        chart = QChart()
        chart.addSeries(serie)
        chart.setTitle("Productos con stock bajo")
        chart.setAnimationOptions(QChart.SeriesAnimations)  # type: ignore
        
        axisX = QBarCategoryAxis()
        axisX.append(categorias)
        chart.addAxis(axisX, Qt.AlignBottom)  # type: ignore
        serie.attachAxis(axisX)
        
        axisY = QValueAxis()
        axisY.setTitleText("Unidades")
        chart.addAxis(axisY, Qt.AlignLeft)    # type: ignore
        serie.attachAxis(axisY)
        
        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        return chart_view
