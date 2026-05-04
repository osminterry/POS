# tests/test_ventas.py
import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.ventas import Ventas
from modules.productos import Productos
from database.conexion import Database

class TestVentas(unittest.TestCase):
    """Pruebas unitarias para el módulo de ventas"""
    
    @classmethod
    def setUpClass(cls):
        """Se ejecuta UNA VEZ antes de todas las pruebas"""
        print("\n🧪 Iniciando pruebas de ventas...")
    
    def setUp(self):
        """Se ejecuta ANTES de cada prueba"""
        self.db = Database()
        self.db.conectar()
        self.ventas = Ventas(self.db)
        self.productos = Productos(self.db)
        
        # Usar transacción separada para evitar locks
        self.db.ejecutar("BEGIN TRANSACTION")
        
        try:
            # Crear un producto de prueba para usar en ventas
            cursor = self.db.ejecutar("""
                INSERT INTO productos (nombre, precio_venta, stock, categoria)
                VALUES ('Producto Test Ventas', 200, 50, 'Pruebas')
                RETURNING id
            """)
            self.producto_test_id = cursor.fetchone()[0]
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            raise e
    
    def tearDown(self):
        """Se ejecuta DESPUÉS de cada prueba"""
        try:
            # Primero eliminar las ventas asociadas
            self.db.ejecutar("""
                DELETE FROM detalle_ventas 
                WHERE venta_id IN (
                    SELECT id FROM ventas 
                    WHERE observaciones = 'venta_test' OR total = 400
                )
            """)
            
            self.db.ejecutar("""
                DELETE FROM ventas 
                WHERE observaciones = 'venta_test' OR total = 400
            """)
            
            # Ahora sí eliminar el producto
            self.db.ejecutar("DELETE FROM productos WHERE id = ?", (self.producto_test_id,))
            
            self.db.commit()
        except Exception as e:
            print(f"Error en tearDown: {e}")
            self.db.rollback()
        finally:
            self.db.cerrar()
    
    # ============================================================
    # PRUEBAS
    # ============================================================
    
    def test_1_registrar_venta_basica(self):
        """Verifica registrar una venta básica (sin cliente)"""
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 2,
            'precio': 200
        }]
        
        venta_id = self.ventas.registrar_venta(
            items, 'efectivo', vendedor_id=1
        )
        
        self.assertIsNotNone(venta_id)
        self.assertIsInstance(venta_id, int)
        print("   ✅ registrar_venta() básica ok")
    
    def test_2_registrar_venta_con_cliente(self):
        """Verifica registrar una venta con cliente"""
        # Crear un cliente de prueba
        cursor = self.db.ejecutar("""
            INSERT INTO clientes (nombre, telefono) 
            VALUES ('Cliente Test', '5550000')
            RETURNING id
        """)
        cliente_id = cursor.fetchone()[0]
        self.db.commit()
        
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 1,
            'precio': 200
        }]
        
        venta_id = self.ventas.registrar_venta(
            items, 'efectivo', cliente_id=cliente_id, 
            vendedor_id=1
        )
        
        self.assertIsNotNone(venta_id)
        
        # Limpiar cliente
        self.db.ejecutar("DELETE FROM clientes WHERE id = ?", (cliente_id,))
        self.db.commit()
        print("   ✅ registrar_venta() con cliente ok")
    
    def test_3_registrar_venta_sin_stock(self):
        """Verifica que falle al intentar vender sin stock suficiente"""
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 100,  # Stock es 50
            'precio': 200
        }]
        
        venta_id = self.ventas.registrar_venta(items, 'efectivo')
        
        self.assertIsNone(venta_id)  # Debe fallar
        print("   ✅ venta sin stock falla correctamente ok")
    
    def test_4_obtener_ventas_del_dia(self):
        """Verifica obtener ventas del día actual"""
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 1,
            'precio': 200
        }]
        
        self.ventas.registrar_venta(items, 'efectivo', vendedor_id=1)
        
        ventas = self.ventas.obtener_ventas_del_dia()
        
        self.assertIsInstance(ventas, list)
        self.assertGreaterEqual(len(ventas), 1)
        print("   ✅ obtener_ventas_del_dia() ok")
    
    def test_5_obtener_detalle_venta(self):
        """Verifica obtener el detalle de una venta específica"""
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 3,
            'precio': 200
        }]
        
        venta_id = self.ventas.registrar_venta(
            items, 'efectivo', vendedor_id=1
        )
        
        detalle = self.ventas.obtener_detalle_venta(venta_id)
        
        self.assertIsInstance(detalle, list)
        self.assertEqual(len(detalle), 1)
        self.assertEqual(detalle[0]['nombre'], 'Producto Test Ventas')
        self.assertEqual(detalle[0]['cantidad'], 3)
        print("   ✅ obtener_detalle_venta() ok")
    
    def test_6_actualizacion_stock_despues_venta(self):
        """Verifica que el stock se actualice después de una venta"""
        producto = self.productos.buscar_por_id(self.producto_test_id)
        stock_inicial = producto['stock']
        
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 2,
            'precio': 200
        }]
        
        self.ventas.registrar_venta(items, 'efectivo', vendedor_id=1)
        
        producto_actualizado = self.productos.buscar_por_id(self.producto_test_id)
        self.assertEqual(producto_actualizado['stock'], stock_inicial - 2)
        print("   ✅ actualización de stock ok")
    
    def test_7_venta_con_items_vacios(self):
        """Verifica que falle al intentar registrar venta sin items"""
        venta_id = self.ventas.registrar_venta([], 'efectivo')
        self.assertIsNone(venta_id)
        print("   ✅ venta sin items falla ok")
    
    def test_8_venta_con_metodo_pago_invalido(self):
        """Verifica que falle con método de pago inválido"""
        items = [{
            'producto_id': self.producto_test_id,
            'cantidad': 1,
            'precio': 200
        }]
        
        # El método debe fallar por constraint de BD
        venta_id = self.ventas.registrar_venta(items, 'bitcoin', vendedor_id=1)
        self.assertIsNone(venta_id)
        print("   ✅ método de pago inválido falla ok")
    
    @classmethod
    def tearDownClass(cls):
        """Se ejecuta UNA VEZ después de todas las pruebas"""
        print("✅ Pruebas de ventas completadas\n")

if __name__ == '__main__':
    unittest.main()