# modules/reportes.py
import sys
import os
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class Reportes:
    def __init__(self, db=None):
        """Inicializa el módulo de reportes"""
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    # =====================================================
    # REPORTES DE VENTAS
    # =====================================================

    def ventas_del_dia(self, fecha=None):
        """Ventas de un día específico (por defecto hoy)"""
        if fecha is None:
            fecha = datetime.now().strftime('%Y-%m-%d')
        
        cursor = self.db.ejecutar("""
            SELECT 
                COUNT(*) as cantidad_ventas,
                SUM(total) as total_ventas,
                AVG(total) as ticket_promedio,
                SUM(CASE WHEN cliente_id IS NOT NULL THEN 1 ELSE 0 END) as ventas_con_cliente,
                SUM(CASE WHEN cliente_id IS NULL THEN 1 ELSE 0 END) as ventas_mostrador
            FROM ventas
            WHERE date(fecha) = ?
        """, (fecha,))
        
        resumen = cursor.fetchone()
        
        # Detalle por método de pago (ahora con JOIN)
        cursor = self.db.ejecutar("""
            SELECT 
                mp.nombre as metodo_pago,
                COUNT(*) as cantidad,
                SUM(v.total) as total
            FROM ventas v
            JOIN metodos_pago mp ON v.metodo_pago_id = mp.id
            WHERE date(v.fecha) = ?
            GROUP BY mp.nombre
        """, (fecha,))
        
        metodos_pago = cursor.fetchall()
        
        return {
            'fecha': fecha,
            'resumen': resumen,
            'metodos_pago': metodos_pago
        }

    def ventas_periodo(self, fecha_inicio, fecha_fin):
        """Ventas en un período de fechas"""
        cursor = self.db.ejecutar("""
            SELECT 
                date(fecha) as dia,
                COUNT(*) as ventas,
                SUM(total) as total
            FROM ventas
            WHERE date(fecha) BETWEEN ? AND ?
            GROUP BY date(fecha)
            ORDER BY dia
        """, (fecha_inicio, fecha_fin))
        
        return cursor.fetchall()

    def ventas_por_mes(self, año=None):
        """Ventas agrupadas por mes"""
        if año is None:
            año = datetime.now().year
        
        cursor = self.db.ejecutar("""
            SELECT 
                strftime('%m', fecha) as mes,
                COUNT(*) as ventas,
                SUM(total) as total
            FROM ventas
            WHERE strftime('%Y', fecha) = ?
            GROUP BY strftime('%m', fecha)
            ORDER BY mes
        """, (str(año),))
        
        return cursor.fetchall()

    # =====================================================
    # REPORTES DE PRODUCTOS
    # =====================================================

    def productos_mas_vendidos(self, limite=10, fecha_inicio=None, fecha_fin=None):
        """Top productos más vendidos en un período"""
        query = """
            SELECT 
                p.id,
                p.nombre,
                p.categoria,
                p.precio_venta,
                SUM(dv.cantidad) as unidades_vendidas,
                SUM(dv.subtotal) as total_generado,
                COUNT(DISTINCT dv.venta_id) as veces_vendido
            FROM detalle_ventas dv
            JOIN productos p ON dv.producto_id = p.id
            JOIN ventas v ON dv.venta_id = v.id
            WHERE 1=1
        """
        params = []
        
        if fecha_inicio:
            query += " AND date(v.fecha) >= ?"
            params.append(fecha_inicio)
        if fecha_fin:
            query += " AND date(v.fecha) <= ?"
            params.append(fecha_fin)
        
        query += """
            GROUP BY p.id, p.nombre, p.categoria
            ORDER BY unidades_vendidas DESC
            LIMIT ?
        """
        params.append(limite)
        
        cursor = self.db.ejecutar(query, params)
        return cursor.fetchall()

    def productos_por_categoria(self):
        """Cantidad de productos y valor por categoría"""
        cursor = self.db.ejecutar("""
            SELECT 
                categoria,
                COUNT(*) as cantidad_productos,
                SUM(stock) as stock_total,
                SUM(precio_venta * stock) as valor_inventario
            FROM productos
            WHERE categoria IS NOT NULL
            GROUP BY categoria
            ORDER BY valor_inventario DESC
        """)
        return cursor.fetchall()

    def productos_stock_bajo(self, umbral=None):
        """Productos con stock bajo (por defecto stock <= stock_minimo)"""
        print("🔍 Buscando productos con stock bajo...")
        
        if umbral:
            cursor = self.db.ejecutar("""
                SELECT 
                    id, nombre, stock, stock_minimo,
                    precio_venta,
                    (precio_venta * stock) as valor
                FROM productos
                WHERE stock <= ?
                ORDER BY stock
            """, (umbral,))
        else:
            cursor = self.db.ejecutar("""
                SELECT 
                    id, nombre, stock, stock_minimo,
                    precio_venta,
                    (precio_venta * stock) as valor
                FROM productos
                WHERE stock <= stock_minimo
                ORDER BY stock
            """)
        
        resultados = cursor.fetchall()
        print(f"   Encontrados: {len(resultados)} productos")
        
        # Convertir a diccionario para evitar problemas de .get()
        return [dict(row) for row in resultados]
    
    def reporte_general_productos(self):
        cursor = self.db.ejecutar("""
            SELECT nombre, precio_venta, stock, (precio_venta * stock) as valor_total
            FROM productos
            WHERE activo = 1
            ORDER BY nombre
        """)
        return [dict(row) for row in cursor.fetchall()]   

    # =====================================================
    # REPORTES DE CLIENTES
    # =====================================================

    def clientes_frecuentes(self, limite=5):
        """Clientes con más compras"""
        cursor = self.db.ejecutar("""
            SELECT 
                c.id,
                c.nombre,
                c.apellidos,
                COUNT(v.id) as compras,
                SUM(v.total) as total_gastado,
                AVG(v.total) as ticket_promedio,
                MAX(v.fecha) as ultima_compra
            FROM clientes c
            JOIN ventas v ON c.id = v.cliente_id
            GROUP BY c.id, c.nombre, c.apellidos
            HAVING compras > 0
            ORDER BY compras DESC, total_gastado DESC
            LIMIT ?
        """, (limite,))
        return cursor.fetchall()

    def clientes_nuevos(self, fecha_inicio=None, fecha_fin=None):
        """Clientes registrados en un período"""
        if fecha_inicio is None:
            fecha_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if fecha_fin is None:
            fecha_fin = datetime.now().strftime('%Y-%m-%d')
        
        cursor = self.db.ejecutar("""
            SELECT 
                id, nombre, apellidos, telefono, fecha_registro
            FROM clientes
            WHERE date(fecha_registro) BETWEEN ? AND ?
            ORDER BY fecha_registro DESC
        """, (fecha_inicio, fecha_fin))
        return cursor.fetchall()
    
    def reporte_general_clientes(self):
        cursor = self.db.ejecutar("""
            SELECT c.id, c.nombre, c.apellidos, c.telefono, c.puntos,
                   COALESCE(SUM(v.total), 0) as total_comprado
            FROM clientes c
            LEFT JOIN ventas v ON c.id = v.cliente_id
            GROUP BY c.id
            ORDER BY c.nombre
        """)
        return [dict(row) for row in cursor.fetchall()]    

    # =====================================================
    # REPORTES FINANCIEROS
    # =====================================================

    def resumen_financiero(self, fecha_inicio=None, fecha_fin=None):
        """Resumen financiero del período"""
        if fecha_inicio is None:
            fecha_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if fecha_fin is None:
            fecha_fin = datetime.now().strftime('%Y-%m-%d')
        
        # Ventas totales
        cursor = self.db.ejecutar("""
            SELECT 
                COUNT(*) as total_ventas,
                SUM(total) as ingresos_totales,
                AVG(total) as ticket_promedio,
                SUM(CASE WHEN mp.nombre = 'efectivo' THEN v.total ELSE 0 END) as efectivo,
                SUM(CASE WHEN mp.nombre = 'transferencia' THEN v.total ELSE 0 END) as transferencia,
                SUM(CASE WHEN mp.nombre = 'tarjeta' THEN v.total ELSE 0 END) as tarjeta,
                SUM(CASE WHEN mp.nombre = 'mlc' THEN v.total ELSE 0 END) as mlc
            FROM ventas v
            LEFT JOIN metodos_pago mp ON v.metodo_pago_id = mp.id
            WHERE date(v.fecha) BETWEEN ? AND ?
        """, (fecha_inicio, fecha_fin))
        
        ventas = cursor.fetchone()
        
        # Productos vendidos
        cursor = self.db.ejecutar("""
            SELECT 
                SUM(dv.cantidad) as unidades_vendidas,
                COUNT(DISTINCT dv.producto_id) as productos_distintos
            FROM detalle_ventas dv
            JOIN ventas v ON dv.venta_id = v.id
            WHERE date(v.fecha) BETWEEN ? AND ?
        """, (fecha_inicio, fecha_fin))
        
        productos = cursor.fetchone()
        
        return {
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'ventas': ventas,
            'productos': productos
        }

    def metodo_pago_preferido(self):
        """Método de pago más utilizado (basado en cantidad de usos)"""
        cursor = self.db.ejecutar("""
            SELECT 
                mp.nombre as metodo_pago,
                COUNT(*) as veces_usado,
                SUM(v.total) as total_procesado
            FROM ventas v
            JOIN metodos_pago mp ON v.metodo_pago_id = mp.id
            GROUP BY mp.nombre
            ORDER BY veces_usado DESC
        """)
        return cursor.fetchall()

    def obtener_metodos_pago(self):
        """Retorna lista de métodos de pago activos (usado por controladores)"""
        cursor = self.db.ejecutar(
            "SELECT id, nombre FROM metodos_pago WHERE activo = 1 ORDER BY orden, id"
        )
        return cursor.fetchall()

    def cerrar(self):
        """Cierra la conexión"""
        self.db.cerrar()


# =====================================================
# BLOQUE DE PRUEBA
# =====================================================
if __name__ == "__main__":
    print("=" * 60)
    print("📊 PRUEBA DEL MÓDULO DE REPORTES")
    print("=" * 60)

    reportes = Reportes()
    hoy = datetime.now().strftime('%Y-%m-%d')
    mes_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')

    # 1. Ventas del día
    print(f"\n📅 VENTAS DEL DÍA ({hoy}):")
    ventas_hoy = reportes.ventas_del_dia()
    if ventas_hoy['resumen']:
        r = ventas_hoy['resumen']
        total_ventas = r['total_ventas'] if r['total_ventas'] is not None else 0
        ticket_promedio = r['ticket_promedio'] if r['ticket_promedio'] is not None else 0
        print(f"   Ventas: {r['cantidad_ventas']}")
        print(f"   Total: ${total_ventas:.2f}")
        print(f"   Ticket promedio: ${ticket_promedio:.2f}")
        print(f"   Con cliente: {r['ventas_con_cliente']} | Mostrador: {r['ventas_mostrador']}")
        
        print("\n   Por método de pago:")
        for m in ventas_hoy['metodos_pago']:
            print(f"      • {m['metodo_pago']}: {m['cantidad']} ventas - ${m['total']:.2f}")

    # 2. Productos más vendidos
    print("\n🏆 TOP 5 PRODUCTOS MÁS VENDIDOS:")
    top = reportes.productos_mas_vendidos(5)
    for i, p in enumerate(top, 1):
        print(f"   {i}. {p['nombre']}: {p['unidades_vendidas']} uds - ${p['total_generado']:.2f}")

    # 3. Productos con stock bajo
    print("\n⚠️  PRODUCTOS CON STOCK BAJO:")
    bajos = reportes.productos_stock_bajo()
    if bajos:
        for p in bajos:
            print(f"   • {p['nombre']}: {p['stock']} / mínimo {p['stock_minimo']}")
    else:
        print("   No hay productos con stock bajo")

    # 4. Clientes frecuentes
    print("\n👑 CLIENTES FRECUENTES:")
    frecuentes = reportes.clientes_frecuentes(3)
    for i, c in enumerate(frecuentes, 1):
        print(f"   {i}. {c['nombre']} {c['apellidos']}: {c['compras']} compras - ${c['total_gastado']:.2f}")

    # 5. Resumen financiero del mes
    print("\n💰 RESUMEN FINANCIERO (últimos 30 días):")
    resumen = reportes.resumen_financiero(mes_inicio, hoy)
    if resumen['ventas']:
        v = resumen['ventas']
        p = resumen['productos']
        print(f"   Ventas totales: {v['total_ventas']}")
        ingresos = v['ingresos_totales'] if v['ingresos_totales'] is not None else 0
        ticket = v['ticket_promedio'] if v['ticket_promedio'] is not None else 0
        print(f"   Ingresos: ${ingresos:.2f}")
        print(f"   Ticket promedio: ${ticket:.2f}")
        print(f"   Unidades vendidas: {p['unidades_vendidas']}")
        print(f"   Productos distintos: {p['productos_distintos']}")

    reportes.cerrar()
    print("\n✅ Prueba completada")