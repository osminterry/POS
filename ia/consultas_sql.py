# ia/consultas_sql.py
import sys
import os
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class ConsultasSQL:
    def __init__(self):
        self.db = Database()
        self.db.conectar()

    # =====================================================
    # VENTAS
    # =====================================================

    def ventas_dia(self, fecha=None):
        """Total de ventas de un día (por defecto hoy)"""
        if fecha is None:
            fecha = datetime.now().strftime('%Y-%m-%d')
        try:
            cursor = self.db.ejecutar("""
                SELECT COALESCE(SUM(total), 0) as total
                FROM ventas
                WHERE date(fecha) = ?
            """, (fecha,))
            row = cursor.fetchone()
            return row['total'] if row else 0
        except Exception as e:
            print(f"Error en ventas_dia: {e}")
            return 0

    def ventas_dia_fecha(self, fecha):
        """Total de ventas en una fecha específica (formato YYYY-MM-DD)"""
        return self.ventas_dia(fecha)  # alias

    def ventas_periodo(self, fecha_inicio, fecha_fin):
        """Ventas agrupadas por día en un período"""
        try:
            cursor = self.db.ejecutar("""
                SELECT date(fecha) as dia, COUNT(*) as ventas, SUM(total) as total
                FROM ventas
                WHERE date(fecha) BETWEEN ? AND ?
                GROUP BY date(fecha)
                ORDER BY dia
            """, (fecha_inicio, fecha_fin))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error en ventas_periodo: {e}")
            return []

    def ultimas_ventas(self, limite=5):
        """Últimas N ventas con fecha, total y cliente"""
        try:
            cursor = self.db.ejecutar("""
                SELECT v.id, v.fecha, v.total,
                       COALESCE(c.nombre || ' ' || c.apellidos, 'Mostrador') as cliente
                FROM ventas v
                LEFT JOIN clientes c ON v.cliente_id = c.id
                ORDER BY v.fecha DESC
                LIMIT ?
            """, (limite,))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error en ultimas_ventas: {e}")
            return []

    def ventas_cliente(self, cliente_id, fecha_inicio=None, fecha_fin=None):
        """Suma de ventas de un cliente en un período (por defecto último mes)"""
        if fecha_inicio is None:
            fecha_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if fecha_fin is None:
            fecha_fin = datetime.now().strftime('%Y-%m-%d')
        try:
            cursor = self.db.ejecutar("""
                SELECT COALESCE(SUM(total), 0) as total
                FROM ventas
                WHERE cliente_id = ? AND date(fecha) BETWEEN ? AND ?
            """, (cliente_id, fecha_inicio, fecha_fin))
            row = cursor.fetchone()
            return row['total'] if row else 0
        except Exception as e:
            print(f"Error en ventas_cliente: {e}")
            return 0

    # =====================================================
    # PRODUCTOS
    # =====================================================

    def producto_mas_vendido(self, fecha_inicio=None, fecha_fin=None):
        """Producto con más unidades vendidas en un período (últimos 30 días por defecto)"""
        if fecha_inicio is None:
            fecha_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if fecha_fin is None:
            fecha_fin = datetime.now().strftime('%Y-%m-%d')
        try:
            cursor = self.db.ejecutar("""
                SELECT p.nombre, SUM(dv.cantidad) as unidades
                FROM detalle_ventas dv
                JOIN ventas v ON dv.venta_id = v.id
                JOIN productos p ON dv.producto_id = p.id
                WHERE date(v.fecha) BETWEEN ? AND ?
                GROUP BY p.id
                ORDER BY unidades DESC
                LIMIT 1
            """, (fecha_inicio, fecha_fin))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error en producto_mas_vendido: {e}")
            return None

    def productos_sin_ventas_recientes(self, dias=30):
        """Productos que no han tenido ventas en los últimos N días"""
        try:
            fecha_limite = (datetime.now() - timedelta(days=dias)).strftime('%Y-%m-%d')
            cursor = self.db.ejecutar("""
                SELECT p.id, p.nombre, p.precio_venta, p.stock
                FROM productos p
                WHERE p.activo = 1 AND NOT EXISTS (
                    SELECT 1 FROM detalle_ventas dv
                    JOIN ventas v ON dv.venta_id = v.id
                    WHERE dv.producto_id = p.id AND date(v.fecha) >= ?
                )
                ORDER BY p.nombre
            """, (fecha_limite,))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error en productos_sin_ventas_recientes: {e}")
            return []

    def stock_bajo(self, limite=5):
        """Productos con stock menor o igual al stock mínimo"""
        try:
            cursor = self.db.ejecutar("""
                SELECT nombre, stock, stock_minimo
                FROM productos
                WHERE stock <= stock_minimo AND activo = 1
                ORDER BY stock ASC
                LIMIT ?
            """, (limite,))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error en stock_bajo: {e}")
            return []

    def productos_sin_stock(self):
        """Productos con stock igual a 0"""
        try:
            cursor = self.db.ejecutar("""
                SELECT nombre, precio_venta
                FROM productos
                WHERE stock = 0 AND activo = 1
                ORDER BY nombre
            """)
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error en productos_sin_stock: {e}")
            return []

    def producto_mas_caro(self):
        """Producto con precio de venta más alto"""
        try:
            cursor = self.db.ejecutar("""
                SELECT nombre, precio_venta
                FROM productos
                WHERE activo = 1
                ORDER BY precio_venta DESC
                LIMIT 1
            """)
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error en producto_mas_caro: {e}")
            return None

    def producto_mas_barato(self):
        """Producto con precio de venta más bajo (excluyendo 0)"""
        try:
            cursor = self.db.ejecutar("""
                SELECT nombre, precio_venta
                FROM productos
                WHERE activo = 1 AND precio_venta > 0
                ORDER BY precio_venta ASC
                LIMIT 1
            """)
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error en producto_mas_barato: {e}")
            return None

    # =====================================================
    # CLIENTES
    # =====================================================

    def clientes_frecuentes(self, limite=5, fecha_inicio=None, fecha_fin=None):
        """Clientes con más compras en un período (últimos 30 días por defecto)"""
        if fecha_inicio is None:
            fecha_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if fecha_fin is None:
            fecha_fin = datetime.now().strftime('%Y-%m-%d')
        try:
            cursor = self.db.ejecutar("""
                SELECT c.nombre, c.apellidos, COUNT(v.id) as compras, SUM(v.total) as total_gastado
                FROM clientes c
                JOIN ventas v ON c.id = v.cliente_id
                WHERE date(v.fecha) BETWEEN ? AND ?
                GROUP BY c.id
                ORDER BY compras DESC, total_gastado DESC
                LIMIT ?
            """, (fecha_inicio, fecha_fin, limite))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error en clientes_frecuentes: {e}")
            return []

    def ultimo_cliente(self):
        """Cliente de la venta más reciente"""
        try:
            cursor = self.db.ejecutar("""
                SELECT c.id, c.nombre, c.apellidos, c.puntos, v.fecha
                FROM ventas v
                JOIN clientes c ON v.cliente_id = c.id
                ORDER BY v.fecha DESC
                LIMIT 1
            """)
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error en ultimo_cliente: {e}")
            return None

    def clientes_nuevos(self, fecha_inicio=None, fecha_fin=None):
        """Clientes registrados en un período (por defecto último mes)"""
        if fecha_inicio is None:
            fecha_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if fecha_fin is None:
            fecha_fin = datetime.now().strftime('%Y-%m-%d')
        try:
            cursor = self.db.ejecutar("""
                SELECT id, nombre, apellidos, telefono, fecha_registro
                FROM clientes
                WHERE date(fecha_registro) BETWEEN ? AND ?
                ORDER BY fecha_registro DESC
            """, (fecha_inicio, fecha_fin))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error en clientes_nuevos: {e}")
            return []

    def buscar_cliente_por_telefono(self, telefono):
        """Busca cliente por teléfono"""
        try:
            cursor = self.db.ejecutar("""
                SELECT id, nombre, apellidos, puntos
                FROM clientes
                WHERE telefono = ?
            """, (telefono,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error en buscar_cliente_por_telefono: {e}")
            return None

    # =====================================================
    # UTILIDADES
    # =====================================================

    def cerrar(self):
        """Cierra la conexión a la base de datos"""
        self.db.cerrar()