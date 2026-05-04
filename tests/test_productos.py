# tests/test_productos.py
import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.productos import Productos
from database.conexion import Database

class TestProductos(unittest.TestCase):
    """Pruebas unitarias para el módulo de productos"""
    
    @classmethod
    def setUpClass(cls):
        """Se ejecuta UNA VEZ antes de todas las pruebas"""
        print("\n🧪 Iniciando pruebas de productos...")
    
    def setUp(self):
        """Se ejecuta ANTES de cada prueba"""
        self.db = Database()
        self.db.conectar()
        self.productos = Productos(self.db)
        
        # Insertar un producto de prueba
        try:
            cursor = self.db.ejecutar("""
                INSERT INTO productos (nombre, precio_venta, stock, categoria)
                VALUES ('Producto Test Unitario', 150, 20, 'Pruebas')
                RETURNING id
            """)
            self.producto_test_id = cursor.fetchone()[0]
            self.db.commit()
        except Exception as e:
            print(f"Error en setUp: {e}")
            self.db.rollback()
            raise
    
    def tearDown(self):
        """Se ejecuta DESPUÉS de cada prueba"""
        try:
            # Eliminar el producto de prueba
            self.db.ejecutar("DELETE FROM productos WHERE nombre = 'Producto Test Unitario'")
            self.db.commit()
        except Exception as e:
            print(f"Error en tearDown: {e}")
            self.db.rollback()
        finally:
            self.db.cerrar()
    
    # ============================================================
    # PRUEBAS
    # ============================================================
    
    def test_1_listar_todos(self):
        """Verifica que listar_todos() devuelva una lista"""
        productos = self.productos.listar_todos()
        self.assertIsInstance(productos, list)
        self.assertGreaterEqual(len(productos), 1)
        print("   ✅ listar_todos() ok")
    
    def test_2_buscar_por_id(self):
        """Verifica buscar un producto por ID existente"""
        producto = self.productos.buscar_por_id(self.producto_test_id)
        self.assertIsNotNone(producto)
        self.assertEqual(producto['nombre'], 'Producto Test Unitario')
        print("   ✅ buscar_por_id() ok")
    
    def test_3_buscar_por_id_inexistente(self):
        """Verifica buscar un producto con ID que no existe"""
        producto = self.productos.buscar_por_id(999999)
        self.assertIsNone(producto)
        print("   ✅ buscar_por_id() con ID inexistente ok")
    
    def test_4_buscar_por_nombre(self):
        """Verifica buscar productos por nombre (parcial)"""
        resultados = self.productos.buscar_por_nombre('Test Unitario')
        self.assertGreaterEqual(len(resultados), 1)
        print("   ✅ buscar_por_nombre() ok")
    
    def test_5_actualizar_stock(self):
        """Verifica actualizar el stock de un producto"""
        self.productos.actualizar_stock(self.producto_test_id, 30)
        producto = self.productos.buscar_por_id(self.producto_test_id)
        self.assertEqual(producto['stock'], 30)
        print("   ✅ actualizar_stock() ok")
    
    def test_6_incrementar_stock(self):
        """Verifica incrementar stock"""
        producto = self.productos.buscar_por_id(self.producto_test_id)
        stock_inicial = producto['stock']
        
        self.productos.incrementar_stock(self.producto_test_id, 5)
        
        producto = self.productos.buscar_por_id(self.producto_test_id)
        self.assertEqual(producto['stock'], stock_inicial + 5)
        print("   ✅ incrementar_stock() ok")
    
    def test_7_decrementar_stock_suficiente(self):
        """Verifica decrementar stock cuando hay suficiente"""
        # Asegurar stock suficiente
        self.productos.actualizar_stock(self.producto_test_id, 10)
        
        resultado = self.productos.decrementar_stock(self.producto_test_id, 3)
        self.assertTrue(resultado)
        
        producto = self.productos.buscar_por_id(self.producto_test_id)
        self.assertEqual(producto['stock'], 7)
        print("   ✅ decrementar_stock() ok")
    
    def test_8_decrementar_stock_insuficiente(self):
        """Verifica decrementar stock cuando NO hay suficiente"""
        self.productos.actualizar_stock(self.producto_test_id, 2)
        
        resultado = self.productos.decrementar_stock(self.producto_test_id, 5)
        self.assertFalse(resultado)
        
        producto = self.productos.buscar_por_id(self.producto_test_id)
        self.assertEqual(producto['stock'], 2)
        print("   ✅ decrementar_stock() insuficiente ok")
    
    def test_9_productos_stock_bajo(self):
        """Verifica la lista de productos con stock bajo"""
        self.productos.actualizar_stock(self.producto_test_id, 2)
        self.productos.actualizar_stock_minimo(self.producto_test_id, 5)  # Necesitarás este método
        
        bajos = self.productos.productos_stock_bajo()
        ids = [p['id'] for p in bajos]
        self.assertIn(self.producto_test_id, ids)
        print("   ✅ productos_stock_bajo() ok")
    
    def test_10_actualizar_precio(self):
        """Verifica actualizar precio de venta"""
        self.productos.actualizar_precio(self.producto_test_id, 200)
        producto = self.productos.buscar_por_id(self.producto_test_id)
        self.assertEqual(producto['precio_venta'], 200)
        print("   ✅ actualizar_precio() ok")
    
    def test_11_crear_producto(self):
        """Verifica crear un nuevo producto"""
        db_temp = Database()
        db_temp.conectar()
        productos_temp = Productos(db_temp)
        
        try:
            nuevo_id = productos_temp.crear_producto(
                codigo_barras='TEST123',
                nombre='Producto Creado en Test',
                descripcion='Descripción de prueba',
                categoria='Test',
                precio_compra=50,
                precio_venta=120,
                stock=15,
                stock_minimo=5
            )
            
            self.assertIsNotNone(nuevo_id)
            # No hacer commit aquí (ya se hizo en crear_producto)
            
            # Verificar
            producto = productos_temp.buscar_por_id(nuevo_id)
            self.assertEqual(producto['nombre'], 'Producto Creado en Test')
            
            # Limpiar
            productos_temp.eliminar_producto(nuevo_id)
            # No hacer commit aquí (ya se hace en eliminar_producto)
            
            print("   ✅ crear_producto() ok")
            
        finally:
            db_temp.cerrar()
    
    def test_12_eliminar_producto_sin_ventas(self):
        """Verifica eliminar un producto que no tiene ventas"""
        db_temp = Database()
        db_temp.conectar()
        productos_temp = Productos(db_temp)
        
        try:
            # Crear producto temporal con TODOS los argumentos
            temp_id = productos_temp.crear_producto(
                codigo_barras='TEMP999',      # ← AGREGAR
                nombre='Producto Temporal',
                descripcion='Temp desc',       # ← AGREGAR
                categoria='Test',              # ← AGREGAR
                precio_compra=30,              # ← AGREGAR
                precio_venta=100,
                stock=5,
                stock_minimo=2
            )
            db_temp.commit()
            
            resultado = productos_temp.eliminar_producto(temp_id)
            self.assertTrue(resultado)
            db_temp.commit()
            
            # Verificar que ya no existe
            producto = productos_temp.buscar_por_id(temp_id)
            self.assertIsNone(producto)
            print("   ✅ eliminar_producto() sin ventas ok")
            
        finally:
            db_temp.cerrar()
    
    @classmethod
    def tearDownClass(cls):
        """Se ejecuta UNA VEZ después de todas las pruebas"""
        print("✅ Pruebas de productos completadas\n")

if __name__ == '__main__':
    unittest.main()