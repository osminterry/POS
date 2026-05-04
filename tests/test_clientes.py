# tests/test_clientes.py
import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.clientes import Clientes
from database.conexion import Database

class TestClientes(unittest.TestCase):
    """Pruebas unitarias para el módulo de clientes"""
    
    @classmethod
    def setUpClass(cls):
        """Se ejecuta UNA VEZ antes de todas las pruebas"""
        print("\n🧪 Iniciando pruebas de clientes...")
    
    def setUp(self):
        """Se ejecuta ANTES de cada prueba"""
        self.db = Database()
        self.db.conectar()
        self.clientes = Clientes(self.db)
        
        # Crear un cliente de prueba
        cursor = self.db.ejecutar("""
            INSERT INTO clientes (nombre, apellidos, telefono, email, puntos)
            VALUES ('Cliente', 'Test Prueba', '5551234', 'test@prueba.com', 100)
            RETURNING id
        """)
        self.cliente_test_id = cursor.fetchone()[0]
        self.db.commit()
    
    def tearDown(self):
        """Se ejecuta DESPUÉS de cada prueba"""
        try:
            # Eliminar cliente de prueba
            self.db.ejecutar("DELETE FROM clientes WHERE id = ?", (self.cliente_test_id,))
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
        clientes = self.clientes.listar_todos()
        self.assertIsInstance(clientes, list)
        self.assertGreaterEqual(len(clientes), 1)
        print("   ✅ listar_todos() ok")
    
    def test_2_buscar_por_id(self):
        """Verifica buscar un cliente por ID existente"""
        cliente = self.clientes.buscar_por_id(self.cliente_test_id)
        self.assertIsNotNone(cliente)
        self.assertEqual(cliente['nombre'], 'Cliente')
        self.assertEqual(cliente['apellidos'], 'Test Prueba')
        self.assertEqual(cliente['puntos'], 100)
        print("   ✅ buscar_por_id() ok")
    
    def test_3_buscar_por_id_inexistente(self):
        """Verifica buscar un cliente con ID que no existe"""
        cliente = self.clientes.buscar_por_id(999999)
        self.assertIsNone(cliente)
        print("   ✅ buscar_por_id() inexistente ok")
    
    def test_4_buscar_por_telefono(self):
        """Verifica buscar un cliente por teléfono"""
        cliente = self.clientes.buscar_por_telefono('5551234')
        self.assertIsNotNone(cliente)
        self.assertEqual(cliente['nombre'], 'Cliente')
        print("   ✅ buscar_por_telefono() ok")
    
    def test_5_buscar_por_nombre(self):
        """Verifica buscar clientes por nombre o apellidos"""
        resultados = self.clientes.buscar_por_nombre('Test')
        self.assertGreaterEqual(len(resultados), 1)
        
        # Verificar que nuestro cliente de prueba está en los resultados
        encontrado = False
        for c in resultados:
            if c['id'] == self.cliente_test_id:
                encontrado = True
                break
        self.assertTrue(encontrado)
        print("   ✅ buscar_por_nombre() ok")
    
    def test_6_crear_cliente(self):
        """Verifica crear un nuevo cliente"""
        nuevo_id = self.clientes.crear_cliente(
            nombre='Nuevo',
            apellidos='Cliente Test',
            telefono='5559999',
            email='nuevo@test.com',
            direccion='Calle Falsa 123'
        )
        
        self.assertIsNotNone(nuevo_id)
        
        # Verificar que se creó correctamente
        cliente = self.clientes.buscar_por_id(nuevo_id)
        self.assertEqual(cliente['nombre'], 'Nuevo')
        self.assertEqual(cliente['apellidos'], 'Cliente Test')
        self.assertEqual(cliente['puntos'], 0)  # Por defecto
        
        # Limpiar
        self.clientes.eliminar_cliente(nuevo_id)
        print("   ✅ crear_cliente() ok")
    
    def test_7_actualizar_cliente(self):
        """Verifica actualizar datos de un cliente"""
        resultado = self.clientes.actualizar_cliente(
            self.cliente_test_id,
            nombre='NombreActualizado',
            telefono='5557777'
        )
        
        self.assertTrue(resultado)
        
        cliente = self.clientes.buscar_por_id(self.cliente_test_id)
        self.assertEqual(cliente['nombre'], 'NombreActualizado')
        self.assertEqual(cliente['telefono'], '5557777')
        self.assertEqual(cliente['apellidos'], 'Test Prueba')  # Sin cambios
        print("   ✅ actualizar_cliente() ok")
    
    def test_8_agregar_puntos(self):
        """Verifica agregar puntos a un cliente"""
        cliente = self.clientes.buscar_por_id(self.cliente_test_id)
        puntos_iniciales = cliente['puntos']
        
        resultado = self.clientes.agregar_puntos(self.cliente_test_id, 50)
        self.assertTrue(resultado)
        
        cliente_actualizado = self.clientes.buscar_por_id(self.cliente_test_id)
        self.assertEqual(cliente_actualizado['puntos'], puntos_iniciales + 50)
        print("   ✅ agregar_puntos() ok")
    
    def test_9_usar_puntos_suficientes(self):
        """Verifica usar puntos cuando hay suficientes"""
        # Asegurar puntos suficientes
        self.clientes.agregar_puntos(self.cliente_test_id, 30)
        
        resultado = self.clientes.usar_puntos(self.cliente_test_id, 20)
        self.assertTrue(resultado)
        
        cliente = self.clientes.buscar_por_id(self.cliente_test_id)
        self.assertEqual(cliente['puntos'], 110)  # 100 inicial + 30 - 20
        print("   ✅ usar_puntos() suficiente ok")
    
    def test_10_usar_puntos_insuficientes(self):
        """Verifica que falle al usar puntos insuficientes"""
        cliente = self.clientes.buscar_por_id(self.cliente_test_id)
        puntos_iniciales = cliente['puntos']
        
        resultado = self.clientes.usar_puntos(self.cliente_test_id, puntos_iniciales + 100)
        self.assertFalse(resultado)
        
        # Los puntos no deben haber cambiado
        cliente_actualizado = self.clientes.buscar_por_id(self.cliente_test_id)
        self.assertEqual(cliente_actualizado['puntos'], puntos_iniciales)
        print("   ✅ usar_puntos() insuficiente ok")
    
    def test_11_historial_compras(self):
        """Verifica obtener historial de compras"""
        # Crear una venta de prueba para este cliente
        cursor = self.db.ejecutar("""
            INSERT INTO ventas (fecha, total, metodo_pago, cliente_id, vendedor_id)
            VALUES (datetime('now', 'localtime'), 500, 'efectivo', ?, 1)
            RETURNING id
        """, (self.cliente_test_id,))
        venta_id = cursor.fetchone()[0]
        self.db.commit()
        
        # Obtener historial
        historial = self.clientes.historial_compras(self.cliente_test_id)
        
        self.assertIsInstance(historial, list)
        self.assertGreaterEqual(len(historial), 1)
        
        # Limpiar
        self.db.ejecutar("DELETE FROM ventas WHERE id = ?", (venta_id,))
        self.db.commit()
        print("   ✅ historial_compras() ok")
    
    def test_12_cliente_destacado(self):
        """Verifica obtener el cliente con más compras"""
        destacado = self.clientes.cliente_destacado()
        
        # Puede ser None si no hay ventas, pero debe ejecutarse sin error
        if destacado:
            self.assertIn('nombre', destacado)
            self.assertIn('total_gastado', destacado)
        print("   ✅ cliente_destacado() ok")
    
    def test_13_top_clientes(self):
        """Verifica obtener top de clientes"""
        top = self.clientes.top_clientes(3)
        self.assertIsInstance(top, list)
        self.assertLessEqual(len(top), 3)
        print("   ✅ top_clientes() ok")
    
    def test_14_eliminar_cliente_sin_ventas(self):
        """Verifica eliminar un cliente que no tiene ventas"""
        # Crear cliente temporal sin ventas
        temp_id = self.clientes.crear_cliente(
            nombre='Temp',
            apellidos='Para Eliminar',
            telefono='5550000'
        )
        
        resultado = self.clientes.eliminar_cliente(temp_id)
        self.assertTrue(resultado)
        
        # Verificar que ya no existe
        cliente = self.clientes.buscar_por_id(temp_id)
        self.assertIsNone(cliente)
        print("   ✅ eliminar_cliente() sin ventas ok")
    
    def test_15_eliminar_cliente_con_ventas(self):
        """Verifica que NO se pueda eliminar un cliente con ventas"""
        # Crear venta para el cliente de prueba
        cursor = self.db.ejecutar("""
            INSERT INTO ventas (fecha, total, metodo_pago, cliente_id, vendedor_id)
            VALUES (datetime('now', 'localtime'), 500, 'efectivo', ?, 1)
            RETURNING id
        """, (self.cliente_test_id,))
        venta_id = cursor.fetchone()[0]
        self.db.commit()
        
        # Intentar eliminar (debe fallar)
        resultado = self.clientes.eliminar_cliente(self.cliente_test_id)
        self.assertFalse(resultado)
        
        # Limpiar
        self.db.ejecutar("DELETE FROM ventas WHERE id = ?", (venta_id,))
        self.db.commit()
        print("   ✅ eliminar_cliente() con ventas falla ok")
    
    @classmethod
    def tearDownClass(cls):
        """Se ejecuta UNA VEZ después de todas las pruebas"""
        print("✅ Pruebas de clientes completadas\n")

if __name__ == '__main__':
    unittest.main()