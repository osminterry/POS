# package/views/ventana_principal.py
import sys
import os
import traceback
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QMainWindow, QMessageBox, QAction, QColorDialog, QApplication, QActionGroup, QDialog
from PyQt5.QtGui import QColor, QDesktopServices
from PyQt5.QtCore import QUrl
from package.ui_compiled.ventana_principal_ui import Ui_MainWindow
from package.views.pantalla_ventas import PantallaVentas
from package.views.pantalla_productos import PantallaProductos
from package.views.pantalla_clientes import PantallaClientes
from package.views.pantalla_reportes import PantallaReportes
from package.views.pantalla_chatbot import PantallaChatbot

class VentanaPrincipal(QMainWindow, Ui_MainWindow):
    # Definimos los métodos de costeo disponibles (para usar en mensajes)
    METODOS_COSTEO = {
        'PROMEDIO': 'Promedio ponderado',
        'FIFO': 'FIFO (PEPS)',
        'LIFO': 'LIFO (UEPS)'
    }    
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)

        # Conectar botones principales
        self.btn_ventas.clicked.connect(self.abrir_ventas)
        self.btn_productos.clicked.connect(self.abrir_productos)
        self.btn_clientes.clicked.connect(self.abrir_clientes)
        self.btn_reportes.clicked.connect(self.abrir_reportes)
        self.btn_chatbot.clicked.connect(self.abrir_chatbot)
        self.btn_salir.clicked.connect(self.cerrar_aplicacion)

        # Inicializar método de costeo ANTES de crear el menú
        self.metodo_costeo_actual = "FIFO"
        
        # Crear menú de configuración
        self.crear_menu_configuracion()
        self.crear_menu_editar()
        self.crear_menu_ayuda()
        
        # Cargar tema guardado (si existe)
        self.cargar_tema_guardado()
        
        # Cargar método de costeo guardado (sobrescribe el default y actualiza checks)
        self.cargar_metodo_costeo_guardado()
            
    def crear_menu_configuracion(self):
        menubar = self.menuBar()
        menu_config = menubar.addMenu("⚙️ Configuración")

        # ---- Submenú TEMAS ----
        menu_temas_principal = menu_config.addMenu("🎨 Temas")

        # Submenú de temas predefinidos (dentro de Temas)
        menu_temas_predefinidos = menu_temas_principal.addMenu("Temas predefinidos")
        tema_claro = QAction("Claro", self)
        tema_claro.triggered.connect(lambda: self.cambiar_tema("claro"))
        menu_temas_predefinidos.addAction(tema_claro)

        tema_oscuro = QAction("Oscuro", self)
        tema_oscuro.triggered.connect(lambda: self.cambiar_tema("oscuro"))
        menu_temas_predefinidos.addAction(tema_oscuro)

        tema_azul = QAction("Azul", self)
        tema_azul.triggered.connect(lambda: self.cambiar_tema("azul"))
        menu_temas_predefinidos.addAction(tema_azul)

        # Separador dentro del menú Temas
        menu_temas_principal.addSeparator()

        # Acción de color personalizado (dentro de Temas)
        selector_color = QAction("Elegir color personalizado...", self)
        selector_color.triggered.connect(self.elegir_color_personalizado)
        menu_temas_principal.addAction(selector_color)

        # Separador principal después de Temas
        menu_config.addSeparator()

        # Submenú de método de costeo
        menu_config.addSeparator()
        menu_costeo = menu_config.addMenu("📊 Método de costeo")

        # Crear grupo de acciones excluyentes
        self.grupo_costeo = QActionGroup(self)
        self.grupo_costeo.setExclusive(True)

        # Acción para PROMEDIO
        self.accion_promedio = QAction("Promedio ponderado", self)
        self.accion_promedio.setCheckable(True)
        self.accion_promedio.setData("PROMEDIO")
        self.accion_promedio.triggered.connect(lambda: self.cambiar_metodo_costeo("PROMEDIO"))
        self.grupo_costeo.addAction(self.accion_promedio)
        menu_costeo.addAction(self.accion_promedio)

        # Acción para FIFO
        self.accion_fifo = QAction("FIFO", self)
        self.accion_fifo.setCheckable(True)
        self.accion_fifo.setData("FIFO")
        self.accion_fifo.triggered.connect(lambda: self.cambiar_metodo_costeo("FIFO"))
        self.grupo_costeo.addAction(self.accion_fifo)
        menu_costeo.addAction(self.accion_fifo)

        # Acción para LIFO
        self.accion_lifo = QAction("LIFO", self)
        self.accion_lifo.setCheckable(True)
        self.accion_lifo.setData("LIFO")
        self.accion_lifo.triggered.connect(lambda: self.cambiar_metodo_costeo("LIFO"))
        self.grupo_costeo.addAction(self.accion_lifo)
        menu_costeo.addAction(self.accion_lifo)

        # No llamamos a actualizar_check_costeo aquí; lo hará cargar_metodo_costeo_guardado después

        # Después del separador y antes del selector de color, o al final
        menu_config.addSeparator()
        accion_datos_negocio = QAction("Datos del negocio", self)
        accion_datos_negocio.triggered.connect(self.configurar_datos_negocio)
        menu_config.addAction(accion_datos_negocio)


    def crear_menu_ayuda(self):
        menubar = self.menuBar()
        menu_ayuda = menubar.addMenu("❓ Ayuda")
        
        accion_manual = QAction("Manual de usuario", self)
        accion_manual.triggered.connect(self.abrir_manual)
        menu_ayuda.addAction(accion_manual)
        
        accion_acerca = QAction("Acerca de...", self)
        accion_acerca.triggered.connect(self.acerca_de)
        menu_ayuda.addAction(accion_acerca)


    def abrir_manual(self):
        
        # Subir tres niveles desde package/views/ hasta la raíz del proyecto
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        ruta_manual = os.path.join(base_dir, 'Manual de ayuda.pdf')
        if os.path.exists(ruta_manual):
            QDesktopServices.openUrl(QUrl.fromLocalFile(ruta_manual))
        else:
            QMessageBox.warning(self, "Error", f"No se encontró el manual en: {ruta_manual}")

    def acerca_de(self):
        QMessageBox.about(self, "Acerca de...",
                          "Sistema POS con IA\nVersión 1.0\n\n"
                          "Desarrollado para gestión de puntos de venta.\n"
                          "Incluye asistente virtual, gestión de lotes,\n"
                          "costeo FIFO/LIFO/Promedio y reportes integrados.\n\n"
                          "© 2026")

    def cambiar_metodo_costeo(self, metodo):
        """Cambia el método de costeo actual y lo guarda en BD"""
        if metodo != self.metodo_costeo_actual:
            self.metodo_costeo_actual = metodo
            self.guardar_preferencia("metodo_costeo", metodo)
            self.actualizar_check_costeo()
            print(f"✅ Método de costeo cambiado a: {metodo}")

    def configurar_datos_negocio(self):
        from package.views.dialogo_configuracion import DialogoConfiguracion
        dialogo = DialogoConfiguracion(self)
        if dialogo.exec_() == QDialog.Accepted:
            # Recargar título del negocio
            self.cargar_titulo_negocio()


    def cargar_titulo_negocio(self):
        try:
            from modules.configuracion import Configuracion
            config = Configuracion()
            datos = config.obtener_configuracion()
            self.lbl_titulo_negocio.setText(datos.get('nombre_negocio', 'Mi Tienda'))
            config.cerrar()
        except Exception as e:
            print(f"Error cargando título: {e}")
            self.lbl_titulo_negocio.setText("Mi Tienda")
            
    def actualizar_check_costeo(self):
        """Actualiza el check en el menú según el método actual"""
        self.accion_promedio.setChecked(self.metodo_costeo_actual == "PROMEDIO")
        self.accion_fifo.setChecked(self.metodo_costeo_actual == "FIFO")
        self.accion_lifo.setChecked(self.metodo_costeo_actual == "LIFO")

    def cargar_metodo_costeo_guardado(self):
        """Carga el método de costeo guardado en la tabla preferencias"""
        try:
            from database.conexion import Database
            db = Database()
            db.conectar()
            resultado = db.obtener_una_fila(
                "SELECT valor FROM preferencias WHERE clave = 'metodo_costeo'"
            )
            if resultado and resultado['valor']:
                self.metodo_costeo_actual = resultado['valor']
            db.cerrar()
            # Actualizar los checks después de cargar
            self.actualizar_check_costeo()
        except Exception as e:
            print(f"❌ Error cargando método de costeo: {e}")

    def cambiar_tema(self, tema):
        """Aplica un tema predefinido a TODA la aplicación"""
        ruta_tema = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'styles', f'tema_{tema}.qss')
        
        try:
            if os.path.exists(ruta_tema):
                with open(ruta_tema, 'r', encoding='utf-8') as f:
                    estilo = f.read()
                    QApplication.instance().setStyleSheet(estilo)  # type: ignore
            else:
                QMessageBox.warning(self, "Error", f"No se encontró el archivo del tema '{tema}'")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo cargar el tema: {e}")
    
    def elegir_color_personalizado(self):
        """Abre un diálogo para que el usuario seleccione un color y genera un tema completo"""
        color = QColorDialog.getColor()
        
        if color.isValid():
            color_principal = color.name()
            color_fondo = color.lighter(160).name()
            color_texto = color.darker(200).name()
            color_borde = color.darker(120).name()
            
            estilo = f"""
            QMainWindow, QDialog, QWidget {{
                background-color: {color_fondo};
                color: {color_texto};
            }}
            
            QPushButton {{
                background-color: {color_principal};
                color: white;
                border: 1px solid {color_borde};
                padding: 5px;
                border-radius: 3px;
            }}
            
            QPushButton:hover {{
                background-color: {color_principal}cc;
            }}
            
            QPushButton:pressed {{
                background-color: {color_borde};
            }}
            
            QTableWidget {{
                background-color: white;
                color: {color_texto};
                gridline-color: {color_fondo};
            }}
            
            QHeaderView::section {{
                background-color: {color_principal};
                color: white;
                padding: 4px;
                border: 1px solid {color_borde};
            }}
            
            QLineEdit, QComboBox, QTextEdit {{
                background-color: white;
                color: {color_texto};
                border: 1px solid {color_principal};
                border-radius: 3px;
                padding: 3px;
            }}
            
            QLabel {{
                color: {color_texto};
            }}
            
            QLabel#lbl_total {{
                color: {color_principal};
                font-weight: bold;
            }}
            
            QMenuBar {{
                background-color: {color_principal};
                color: white;
            }}
            
            QMenuBar::item:selected {{
                background-color: {color_principal}cc;
            }}
            
            QMenu {{
                background-color: white;
                color: {color_texto};
                border: 1px solid {color_principal};
            }}
            
            QMenu::item:selected {{
                background-color: {color_principal}cc;
                color: white;
            }}
            
            QScrollBar:vertical {{
                background-color: {color_fondo};
                width: 12px;
                border-radius: 6px;
            }}
            
            QScrollBar::handle:vertical {{
                background-color: {color_principal};
                border-radius: 6px;
                min-height: 20px;
            }}
            
            QScrollBar::handle:vertical:hover {{
                background-color: {color_principal}cc;
            }}
            
            QScrollBar:horizontal {{
                background-color: {color_fondo};
                height: 12px;
                border-radius: 6px;
            }}
            
            QScrollBar::handle:horizontal {{
                background-color: {color_principal};
                border-radius: 6px;
                min-width: 20px;
            }}
            
            QScrollBar::handle:horizontal:hover {{
                background-color: {color_principal}cc;
            }}
            """
            
            QApplication.instance().setStyleSheet(estilo)  # type: ignore
            
            # Guardar el color personalizado
            self.guardar_preferencia("color_personalizado", color_principal)
            
            # Limpiar tema predefinido si existía
            self.guardar_preferencia("tema", None)
            
            QMessageBox.information(self, "Color aplicado", 
                                   "Tema personalizado aplicado correctamente")

    def guardar_preferencia(self, clave, valor):
        """Guarda una preferencia en la base de datos (tabla preferencias)"""
        try:
            from database.conexion import Database
            db = Database()
            db.conectar()
            
            db.ejecutar("""
                INSERT INTO preferencias (clave, valor) 
                VALUES (?, ?)
                ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor
            """, (clave, valor))
            
            db.commit()
            db.cerrar()
            print(f"✅ Preferencia guardada: {clave} = {valor}")
        except Exception as e:
            print(f"❌ Error guardando preferencia: {e}")

    def cargar_tema_guardado(self):
        """Carga el tema guardado en la última sesión desde la tabla preferencias"""
        try:
            from database.conexion import Database
            db = Database()
            db.conectar()
            
            # Buscar color personalizado
            resultado = db.obtener_una_fila(
                "SELECT valor FROM preferencias WHERE clave = 'color_personalizado'"
            )
            
            if resultado and resultado['valor']:
                color_hex = resultado['valor']
                self.aplicar_color_guardado(color_hex)
                print(f"🎨 Color personalizado cargado: {color_hex}")
            else:
                # Buscar tema predefinido
                resultado_tema = db.obtener_una_fila(
                    "SELECT valor FROM preferencias WHERE clave = 'tema'"
                )
                
                if resultado_tema and resultado_tema['valor']:
                    tema = resultado_tema['valor']
                    self.cambiar_tema(tema)
                    print(f"🎨 Tema cargado: {tema}")
                else:
                    # Tema claro por defecto
                    self.cambiar_tema("claro")
                    
            db.cerrar()
        except Exception as e:
            print(f"❌ Error cargando tema: {e}")
            self.cambiar_tema("claro")

    def aplicar_color_guardado(self, color_hex):
        """Aplica un color guardado (misma lógica que el selector)"""
        color = QColor(color_hex)
        color_principal = color.name()
        color_fondo = color.lighter(160).name()
        color_texto = color.darker(200).name()
        color_borde = color.darker(120).name()
        
        estilo = f"""
        QMainWindow, QDialog, QWidget {{
            background-color: {color_fondo};
            color: {color_texto};
        }}
        
        QPushButton {{
            background-color: {color_principal};
            color: white;
            border: 1px solid {color_borde};
            padding: 5px;
            border-radius: 3px;
        }}
        
        QPushButton:hover {{
            background-color: {color_principal}cc;
        }}
        
        QPushButton:pressed {{
            background-color: {color_borde};
        }}
        
        QTableWidget {{
            background-color: white;
            color: {color_texto};
            gridline-color: {color_fondo};
        }}
        
        QHeaderView::section {{
            background-color: {color_principal};
            color: white;
            padding: 4px;
            border: 1px solid {color_borde};
        }}
        
        QLineEdit, QComboBox, QTextEdit {{
            background-color: white;
            color: {color_texto};
            border: 1px solid {color_principal};
            border-radius: 3px;
            padding: 3px;
        }}
        
        QLabel {{
            color: {color_texto};
        }}
        
        QLabel#lbl_total {{
            color: {color_principal};
            font-weight: bold;
        }}
        
        QMenuBar {{
            background-color: {color_principal};
            color: white;
        }}
        
        QMenuBar::item:selected {{
            background-color: {color_principal}cc;
        }}
        """
        
        QApplication.instance().setStyleSheet(estilo)  # type: ignore

    def abrir_ventas(self):
        self.ventana_ventas = PantallaVentas()
        self.ventana_ventas.show()
    
    def abrir_productos(self):
        self.ventana_productos = PantallaProductos()
        self.ventana_productos.show()
    
    def abrir_clientes(self):
        self.ventana_clientes = PantallaClientes()
        self.ventana_clientes.show()
    
    def abrir_reportes(self):
        try:
            print("🔄 Abriendo pantalla de reportes...")
            self.ventana_reportes = PantallaReportes()
            self.ventana_reportes.show()
            print("✅ Pantalla de reportes abierta")
        except Exception as e:
            print(f"❌ Error al abrir reportes: {e}")
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"No se pudo abrir reportes:\n{str(e)}")
    
    def abrir_chatbot(self):
        self.ventana_chatbot = PantallaChatbot()
        self.ventana_chatbot.show()
        
    def crear_menu_editar(self):
        menubar = self.menuBar()
        menu_editar = menubar.addMenu("✏️ Editar")
        
        accion_metodos_pago = QAction("Métodos de pago", self)
        accion_metodos_pago.triggered.connect(self.abrir_metodos_pago)
        menu_editar.addAction(accion_metodos_pago)
        
        # Añadir opción de lotes
        accion_lotes = QAction("Gestión de lotes", self)
        accion_lotes.triggered.connect(self.abrir_lotes)
        menu_editar.addAction(accion_lotes)

    def abrir_metodos_pago(self):
        from package.views.pantalla_metodos_pago import PantallaMetodosPago
        self.ventana_metodos_pago = PantallaMetodosPago(self)
        self.ventana_metodos_pago.exec_()  

    def abrir_lotes(self):
        from package.views.pantalla_lotes import PantallaLotes
        self.ventana_lotes = PantallaLotes(self)
        self.ventana_lotes.exec_()

    
    def cerrar_aplicacion(self):
        self.close()