# modules/configuracion.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class Configuracion:
    def __init__(self):
        self.db = Database()
        self.db.conectar()

    def obtener_configuracion(self):
        """Obtiene la configuración actual (se asume que hay una sola fila, id=1)."""
        cursor = self.db.ejecutar("SELECT * FROM configuracion WHERE id = 1")
        row = cursor.fetchone()
        if not row:
            # Si no existe, crear fila por defecto
            self.db.ejecutar("""
                INSERT INTO configuracion (id, nombre_negocio, direccion_negocio, telefono_negocio, mensaje_ticket)
                VALUES (1, 'Mi Tienda', '', '', '¡Gracias por su compra!')
            """)
            self.db.commit()
            cursor = self.db.ejecutar("SELECT * FROM configuracion WHERE id = 1")
            row = cursor.fetchone()
        return dict(row)

    def actualizar_configuracion(self, nombre, direccion, telefono, mensaje):
        self.db.ejecutar("""
            UPDATE configuracion
            SET nombre_negocio = ?, direccion_negocio = ?, telefono_negocio = ?, mensaje_ticket = ?
            WHERE id = 1
        """, (nombre, direccion, telefono, mensaje))
        self.db.commit()

    def cerrar(self):
        self.db.cerrar()