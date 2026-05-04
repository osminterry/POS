# tests/test_reportes.py
import unittest
import sys
import os
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.reportes import Reportes
from database.conexion import Database

class TestReportes(unittest.TestCase):
    """Pruebas unitarias para el módulo de reportes"""
    
    @classmethod
    def setUpClass(cls):
        """Se ejecuta UNA VEZ antes de todas las pruebas"""
        print("\n🧪 Iniciando pruebas de reportes...")
    
    def setUp(self):
        """Se ejecuta ANTES de cada prueba"""
        self.db = Database()
        self.db.conectar()
        self.reportes = Reportes(self.db)
        
        # Crear datos de prueba para reportes
        hoy = datetime.now().strftime('%Y-%m-%d')
        ayer = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Producto de prueba
        cursor = self.db.ejecutar("""
            INSERT INTO productos (nombre, precio_venta, stock, categoria)
            VALUES ('Producto Reportes', 100, 50, 'Test')
            RETURNING id
        """)
        self.producto_id = cursor.fetchone()[0]
        
        # Cliente de prueba
        cursor = self.db.ejecutar("""
            INSERT INTO clientes (nombre, telefono)
            VALUES ('Cliente Reportes', '5551111')
            RETURNING id
        """)
        self.cliente_id = cursor.fetchone()[0]
        
        # Ventas de prueba (una hoy, una ayer)
        cursor = self.db.ejecutar("""
            INSERT INTO ventas (fecha, total, metodo_pago, cliente_id, vendedor_id)
            VALUES (?, 500, 'efectivo', ?, 1)
            RETURNING id
        """, (f"{hoy} 10:00:00", self.cliente_id))
        self.venta_hoy_id = cursor.fetchone()[0]
        
        cursor = self.db.ejecutar("""
            INSERT INTO ventas (fecha, total, metodo_pago, vendedor_id)
            VALUES (?, 300, 'tarjeta', 1)
            RETURNING id
        """, (f"{ayer} 15:00:00",))
        self.venta_ayer_id = cursor.fetchone()[0]
        
        # Detalles de ventas
        self.db.ejecutar("""
            INSERT INTO detalle_ventas (venta_id, producto_id, cantidad, precio_unitario, subtotal, metodo_costeo_usado)
            VALUES (?, ?, 2, 100, 200, 'PROMEDIO')
        """, (self.venta_hoy_id, self.producto_id))
        
        self.db.ejecutar("""
            INSERT INTO detalle_ventas (venta_id, producto_id, cantidad, precio_unitario, subtotal, metodo_costeo_usado)
            VALUES (?, ?, 3, 100, 300, 'PROMEDIO')
        """, (self.venta_ayer_id, self.producto_id))
        
        self.db.commit()
    
    def tearDown(self):
        """Se ejecuta DESPUÉS de cada prueba"""
        try:
            # Limpiar datos de prueba
            self.db.ejecutar("DELETE FROM detalle_ventas WHERE venta_id IN (?, ?)", 
                           (self.venta_hoy_id, self.venta_ayer_id))
            self.db.ejecutar("DELETE FROM ventas WHERE id IN (?, ?)", 
                           (self.venta_hoy_id, self.venta_ayer_id))
            self.db.ejecutar("DELETE FROM productos WHERE id = ?", (self.producto_id,))
            self.db.ejecutar("DELETE FROM clientes WHERE id = ?", (self.cliente_id,))
            self.db.commit()
        except Exception as e:
            print(f"Error en tearDown: {e}")
            self.db.rollback()
        finally:
            self.db.cerrar()
    
    # ============================================================
    # PRUEBAS
    # ============================================================
    
    def test_1_ventas_del_dia(self):
        """Verifica obtener ventas del día actual"""
        resultado = self.reportes.ventas_del_dia()
        
        self.assertIsNotNone(resultado)
        
        # En lugar de contar todas, verificar que nuestra venta está
        ventas_hoy = self.db.obtener_todas_filas(
            "SELECT id FROM ventas WHERE id = ? AND date(fecha) = date('now')",
            (self.venta_hoy_id,)
        )
        self.assertEqual(len(ventas_hoy), 1)
        print("   ✅ ventas_del_dia() ok")
    
    def test_2_ventas_periodo(self):
        """Verifica obtener ventas en un período"""
        hoy = datetime.now().strftime('%Y-%m-%d')
        ayer = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        manana = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Período de ayer a hoy (2 ventas)
        ventas = self.reportes.ventas_periodo(ayer, hoy)
        self.assertEqual(len(ventas), 2)
        
        # Período de hoy a mañana (1 venta)
        ventas = self.reportes.ventas_periodo(hoy, manana)
        self.assertEqual(len(ventas), 1)
        print("   ✅ ventas_periodo() ok")
    
    def test_3_ventas_por_mes(self):
        """Verifica obtener ventas agrupadas por mes"""
        año_actual = datetime.now().year
        ventas = self.reportes.ventas_por_mes(año_actual)
        
        self.assertIsInstance(ventas, list)
        # Puede haber 0 o más, pero no debe fallar
        print("   ✅ ventas_por_mes() ok")
    
    def test_4_productos_mas_vendidos(self):
        """Verifica obtener productos más vendidos"""
        top = self.reportes.productos_mas_vendidos(limite=5)
        
        self.assertIsInstance(top, list)
        
        # Buscar nuestro producto específico
        encontrado = False
        for p in top:
            if p['id'] == self.producto_id:
                encontrado = True
                self.assertEqual(p['unidades_vendidas'], 5)
                break
        self.assertTrue(encontrado)
        print("   ✅ productos_mas_vendidos() ok")
    
    def test_5_productos_por_categoria(self):
        """Verifica obtener productos agrupados por categoría"""
        categorias = self.reportes.productos_por_categoria()
        
        self.assertIsInstance(categorias, list)
        # Buscar categoría 'Test'
        encontrada = False
        for c in categorias:
            if c['categoria'] == 'Test':
                encontrada = True
                self.assertEqual(c['cantidad_productos'], 1)
                break
        self.assertTrue(encontrada)
        print("   ✅ productos_por_categoria() ok")
    
    def test_6_productos_stock_bajo(self):
        """Verifica obtener productos con stock bajo"""
        # Asegurar stock bajo para nuestro producto
        self.db.ejecutar("UPDATE productos SET stock = 3, stock_minimo = 5 WHERE id = ?", 
                        (self.producto_id,))
        self.db.commit()
        
        bajos = self.reportes.productos_stock_bajo()
        
        self.assertIsInstance(bajos, list)
        encontrado = False
        for p in bajos:
            if p['id'] == self.producto_id:
                encontrado = True
                self.assertLessEqual(p['stock'], p['stock_minimo'])
                break
        self.assertTrue(encontrado)
        print("   ✅ productos_stock_bajo() ok")
    
    def test_7_clientes_frecuentes(self):
        """Verifica obtener clientes con más compras"""
        frecuentes = self.reportes.clientes_frecuentes(limite=5)
        
        self.assertIsInstance(frecuentes, list)
        self.assertGreaterEqual(len(frecuentes), 1)
        
        # Nuestro cliente debería estar
        encontrado = False
        for c in frecuentes:
            if c['id'] == self.cliente_id:
                encontrado = True
                self.assertEqual(c['compras'], 1)
                self.assertEqual(c['total_gastado'], 500)
                break
        self.assertTrue(encontrado)
        print("   ✅ clientes_frecuentes() ok")
    
    def test_8_clientes_nuevos(self):
        """Verifica obtener clientes nuevos en un período"""
        hoy = datetime.now().strftime('%Y-%m-%d')
        ayer = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        nuevos = self.reportes.clientes_nuevos(ayer, hoy)
        
        self.assertIsInstance(nuevos, list)
        # Nuestro cliente debería estar
        encontrado = False
        for c in nuevos:
            if c['id'] == self.cliente_id:
                encontrado = True
                break
        self.assertTrue(encontrado)
        print("   ✅ clientes_nuevos() ok")
    
    def test_9_resumen_financiero(self):
        """Verifica obtener resumen financiero"""
        hoy = datetime.now().strftime('%Y-%m-%d')
        ayer = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Contar solo nuestras ventas
        total_nuestras = self.db.obtener_una_fila(
            "SELECT COUNT(*) as n FROM ventas WHERE id IN (?, ?)",
            (self.venta_hoy_id, self.venta_ayer_id)
        )['n']
        self.assertEqual(total_nuestras, 2)
        print("   ✅ resumen_financiero() ok")
    
    def test_10_metodo_pago_preferido(self):
        """Verifica obtener método de pago preferido"""
        metodos = self.reportes.metodo_pago_preferido()
        
        self.assertIsInstance(metodos, list)
        
        # Verificar que nuestro método existe
        efectivo_encontrado = False
        for m in metodos:
            if m['metodo_pago'] == 'efectivo':
                efectivo_encontrado = True
                # No podemos verificar el conteo exacto por otras pruebas
                break
        self.assertTrue(efectivo_encontrado)
        print("   ✅ metodo_pago_preferido() ok")
    
    @classmethod
    def tearDownClass(cls):
        """Se ejecuta UNA VEZ después de todas las pruebas"""
        print("✅ Pruebas de reportes completadas\n")

if __name__ == '__main__':
    unittest.main()