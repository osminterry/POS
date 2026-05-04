import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class MetodosPago:
    def __init__(self, db=None):
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    def listar_activos(self):
        """Retorna todos los métodos de pago activos ordenados por 'orden'."""
        cursor = self.db.ejecutar("""
            SELECT id, nombre, orden, activo 
            FROM metodos_pago 
            WHERE activo = 1 
            ORDER BY orden
        """)
        return [dict(row) for row in cursor.fetchall()]

    def listar_todos(self):
        """Retorna todos los métodos de pago (para administración)."""
        cursor = self.db.ejecutar("""
            SELECT id, nombre, orden, activo 
            FROM metodos_pago 
            ORDER BY orden
        """)
        return [dict(row) for row in cursor.fetchall()]

    def obtener_por_id(self, id):
        cursor = self.db.ejecutar(
            "SELECT id, nombre, orden, activo FROM metodos_pago WHERE id = ?",
            (id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def insertar(self, nombre, orden=0, activo=1):
        self.db.ejecutar(
            "INSERT INTO metodos_pago (nombre, orden, activo) VALUES (?, ?, ?)",
            (nombre, orden, activo)
        )
        self.db.commit()
        return self.db.cursor.lastrowid

    def actualizar(self, id, nombre, orden, activo):
        self.db.ejecutar(
            "UPDATE metodos_pago SET nombre = ?, orden = ?, activo = ? WHERE id = ?",
            (nombre, orden, activo, id)
        )
        self.db.commit()

    def eliminar(self, id):
        """Elimina un método de pago (o se puede optar por desactivar)."""
        # Aquí decidimos si realmente borramos o solo desactivamos
        # Por ahora, lo eliminamos físicamente (cuidado con FK en ventas)
        self.db.ejecutar("DELETE FROM metodos_pago WHERE id = ?", (id,))
        self.db.commit()

    def cerrar(self):
        self.db.cerrar()