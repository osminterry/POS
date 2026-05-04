# database/conexion.py
import sqlite3
import os
import sys


def get_data_dir():
    """
    Retorna la carpeta donde se guardarán los datos de la aplicación.
    Si el ejecutable está en una ubicación protegida (Program Files), usa %APPDATA%.
    En caso contrario, usa la misma carpeta del ejecutable.
    """
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
        # Verificar si está dentro de Program Files (x86) o Program Files
        program_files = os.environ.get('ProgramFiles', 'C:\\Program Files')
        program_files_x86 = os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)')
        if base_dir.startswith(program_files) or base_dir.startswith(program_files_x86):
            # Usar carpeta de datos del usuario
            appdata = os.environ.get('APPDATA', os.path.expanduser('~\\AppData\\Roaming'))
            return os.path.join(appdata, 'MiPOS')
        else:
            return base_dir
    else:
        # Modo desarrollo: raíz del proyecto (un nivel arriba de database/)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Database:
    def __init__(self, db_path=None):
        """
        Inicializa la conexión a la base de datos.
        Si no se especifica ruta, determina la ubicación según get_data_dir().
        """
        if db_path is None:
            data_dir = get_data_dir()
            # Crear la carpeta si no existe
            os.makedirs(data_dir, exist_ok=True)
            self.db_path = os.path.join(data_dir, 'pos.db')
        else:
            self.db_path = db_path
        
        self.conn = None
        self.cursor = None
        print(f"📁 Base de datos configurada: {self.db_path}")
    
    def conectar(self):
        """Establece la conexión con SQLite"""
        try:
            self.conn = sqlite3.connect(self.db_path, timeout=10.0)  # timeout de 10 segundos
            self.conn.row_factory = sqlite3.Row
            # Activar claves foráneas y modo WAL
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.execute("PRAGMA journal_mode = WAL")
            self.conn.execute("PRAGMA synchronous = NORMAL")
            self.cursor = self.conn.cursor()
            print("✅ Conexión a base de datos establecida (WAL activado)")
            return True
        except Exception as e:
            print(f"❌ Error al conectar: {e}")
            return False
    
    def cerrar(self):
        """Cierra la conexión"""
        if self.conn:
            self.conn.close()
            print("✅ Conexión cerrada")
    
    def cargar_extension(self, ruta_extension):
        """
        Carga una extensión de SQLite (como vec0.dll)
        Ejemplo: db.cargar_extension('./extensiones/vec0.dll')
        """
        try:
            self.conn.enable_load_extension(True) # type: ignore
            self.conn.load_extension(ruta_extension) # type: ignore
            print(f"✅ Extensión cargada: {ruta_extension}")
            return True
        except Exception as e:
            print(f"❌ Error cargando extensión: {e}")
            return False
    
    def ejecutar(self, consulta, parametros=()):
        """Ejecuta una consulta SQL y retorna el cursor"""
        try:
            return self.conn.execute(consulta, parametros) # type: ignore
        except Exception as e:
            print(f"❌ Error en consulta: {e}")
            print(f"Consulta: {consulta}")
            raise
    
    def ejecutar_muchos(self, consulta, lista_parametros):
        """Ejecuta una consulta con múltiples parámetros"""
        try:
            self.conn.executemany(consulta, lista_parametros) # type: ignore
        except Exception as e:
            print(f"❌ Error en ejecutar_muchos: {e}")
            raise
    
    def commit(self):
        """Confirma los cambios pendientes"""
        if self.conn:
            self.conn.commit()
    
    def rollback(self):
        """Revierte los cambios pendientes"""
        if self.conn:
            self.conn.rollback()
    
    def obtener_una_fila(self, consulta, parametros=()):
        """Ejecuta una consulta y retorna una sola fila"""
        cursor = self.ejecutar(consulta, parametros)
        return cursor.fetchone()
    
    def obtener_todas_filas(self, consulta, parametros=()):
        """Ejecuta una consulta y retorna todas las filas"""
        cursor = self.ejecutar(consulta, parametros)
        return cursor.fetchall()
    
    def obtener_valor(self, consulta, parametros=()):
        """Ejecuta una consulta y retorna el primer valor de la primera fila"""
        fila = self.obtener_una_fila(consulta, parametros)
        if fila:
            return fila[0]
        return None
    
    def tabla_existe(self, nombre_tabla):
        """Verifica si una tabla existe en la base de datos"""
        resultado = self.obtener_valor("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name=?
        """, (nombre_tabla,))
        return resultado is not None
    
    def crear_tablas(self):
        """Crea todas las tablas necesarias si no existen."""
        # Tabla productos
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_barras TEXT UNIQUE,
                nombre TEXT NOT NULL,
                descripcion TEXT,
                categoria TEXT,
                precio_compra REAL,
                precio_venta REAL NOT NULL,
                stock INTEGER DEFAULT 0 CHECK (stock >= 0),
                stock_minimo INTEGER DEFAULT 5,
                proveedor_id INTEGER,
                fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fecha_actualizacion TIMESTAMP,
                activo BOOLEAN DEFAULT 1,
                embedding BLOB
            )
        """)
        # Tabla clientes
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                apellidos TEXT,
                telefono TEXT,
                email TEXT,
                direccion TEXT,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                puntos INTEGER DEFAULT 0,
                embedding BLOB
            )
        """)
        # Tabla proveedores
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS proveedores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                contacto TEXT,
                telefono TEXT,
                email TEXT,
                direccion TEXT,
                activo INTEGER DEFAULT 1
            )
        """)
        # Tabla metodos_pago
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS metodos_pago (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE NOT NULL,
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1
            )
        """)
        # Insertar método de pago por defecto si no hay ninguno
        cursor = self.ejecutar("SELECT COUNT(*) FROM metodos_pago")
        if cursor.fetchone()[0] == 0:
            self.ejecutar("INSERT INTO metodos_pago (nombre, orden, activo) VALUES ('efectivo', 1, 1)")

        # Tabla ventas
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total REAL NOT NULL,
                cliente_id INTEGER,
                vendedor_id INTEGER,
                observaciones TEXT,
                metodo_pago_id INTEGER,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE SET NULL,
                FOREIGN KEY (vendedor_id) REFERENCES usuarios(id) ON DELETE SET NULL,
                FOREIGN KEY (metodo_pago_id) REFERENCES metodos_pago(id)
            )
        """)
        # Tabla detalle_ventas
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS detalle_ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venta_id INTEGER NOT NULL,
                producto_id INTEGER NOT NULL,
                cantidad INTEGER NOT NULL,
                precio_unitario REAL NOT NULL,
                subtotal REAL NOT NULL,
                metodo_costeo_usado TEXT CHECK(metodo_costeo_usado IN ('PROMEDIO', 'FIFO', 'LIFO')),
                FOREIGN KEY (venta_id) REFERENCES ventas(id) ON DELETE CASCADE,
                FOREIGN KEY (producto_id) REFERENCES productos(id)
            )
        """)
        # Tabla lotes
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS lotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                producto_id INTEGER NOT NULL,
                codigo_lote TEXT,
                fecha_ingreso TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cantidad_inicial INTEGER NOT NULL,
                cantidad_restante INTEGER NOT NULL,
                precio_unitario REAL NOT NULL,
                proveedor_id INTEGER,
                fecha_vencimiento TIMESTAMP,
                activo BOOLEAN DEFAULT 1,
                FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
                FOREIGN KEY (proveedor_id) REFERENCES proveedores(id)
            )
        """)
        # Tabla detalle_lotes_ventas
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS detalle_lotes_ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                detalle_venta_id INTEGER NOT NULL,
                lote_id INTEGER NOT NULL,
                cantidad INTEGER NOT NULL,
                precio_unitario REAL NOT NULL,
                FOREIGN KEY (detalle_venta_id) REFERENCES detalle_ventas(id) ON DELETE CASCADE,
                FOREIGN KEY (lote_id) REFERENCES lotes(id)
            )
        """)
        # Tabla preferencias
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS preferencias (
                clave TEXT PRIMARY KEY,
                valor TEXT,
                descripcion TEXT
            )
        """)
        # Insertar valores por defecto en preferencias si no existen
        for clave, valor, desc in [
            ('metodo_costeo', 'FIFO', 'Método de costeo por defecto'),
            ('tema', 'claro', 'Tema de la interfaz'),
            ('color_personalizado', '', 'Color personalizado (hex)')
        ]:
            self.ejecutar("""
                INSERT OR IGNORE INTO preferencias (clave, valor, descripcion)
                VALUES (?, ?, ?)
            """, (clave, valor, desc))

        # Tabla configuracion
        self.ejecutar("""
            CREATE TABLE IF NOT EXISTS configuracion (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                metodo_costeo TEXT DEFAULT 'PROMEDIO',
                nombre_negocio TEXT,
                direccion_negocio TEXT,
                telefono_negocio TEXT,
                mensaje_ticket TEXT,
                modo_chatbot TEXT DEFAULT 'automatico',
                modo_fue_manual INTEGER DEFAULT 0,
                fecha_cambio_modo TIMESTAMP,
                ignorar_sugerencia_hasta TIMESTAMP
            )
        """)
        # Insertar fila de configuración si no existe
        self.ejecutar("""
            INSERT OR IGNORE INTO configuracion (id, nombre_negocio)
            VALUES (1, 'Mi Tienda')
        """)

        self.commit()
        print("✅ Tablas creadas/verificadas correctamente")    

# =====================================================
# FUNCIÓN DE AYUDA PARA PRUEBAS RÁPIDAS
# =====================================================

def probar_conexion():
    """Función para probar que todo funciona"""
    print("🔍 Probando conexión...")
    db = Database()
    if db.conectar():
        # Verificar tablas principales
        tablas = ['productos', 'clientes', 'ventas']
        for tabla in tablas:
            if db.tabla_existe(tabla):
                count = db.obtener_valor(f"SELECT COUNT(*) FROM {tabla}")
                print(f"✅ Tabla '{tabla}': {count} registros")
            else:
                print(f"❌ Tabla '{tabla}' no encontrada")
        
        # Probar extensión vectorial - BÚSQUEDA EN MÚLTIPLES UBICACIONES
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # Lista de posibles ubicaciones para vec0.dll
        posibles_rutas = [
            os.path.join(base_dir, 'extensiones', 'vec0.dll'),           # Ubicación original
            os.path.join(base_dir, 'instalador', 'extensiones', 'vec0.dll'),  # Ubicación en instalador
            os.path.join(base_dir, 'ollama', 'lib', 'vec0.dll'),         # Podría estar aquí
            r'D:\TRABAJO\POS\extensiones\vec0.dll',                      # Ruta absoluta
            r'D:\TRABAJO\POS\instalador\extensiones\vec0.dll',           # Ruta absoluta instalador
        ]
        
        ruta_vec = None
        for ruta in posibles_rutas:
            if os.path.exists(ruta):
                ruta_vec = ruta
                print(f"📁 Extensión encontrada en: {ruta}")
                break
        
        if ruta_vec:
            db.cargar_extension(ruta_vec)
            # Verificar que las tablas virtuales existen
            if db.tabla_existe('vec_productos'):
                print("✅ Tabla virtual vec_productos disponible")
            else:
                print("⚠️  Las tablas virtuales no están creadas")
        else:
            print("⚠️  No se encontró vec0.dll en ninguna ubicación")
            print("   Ubicaciones buscadas:")
            for ruta in posibles_rutas:
                print(f"   • {ruta}")
    else:
        print("❌ No se pudo conectar")

if __name__ == "__main__":
    probar_conexion()