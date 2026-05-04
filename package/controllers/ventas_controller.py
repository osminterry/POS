# package/controllers/ventas_controller.py
import sys
import os

# Necesario para poder importar los módulos de 'modules' que están fuera de 'package'
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from modules.ventas import Ventas
from modules.productos import Productos

class VentasController:
    def __init__(self):
        """Inicializa el controlador y conecta con los modelos de la lógica de negocio."""
        self.ventas_model = Ventas()
        self.productos_model = Productos()

    def obtener_productos(self, filtro=""):
        if filtro:
            prods = self.productos_model.buscar_por_nombre(filtro)
        else:
            prods = self.productos_model.listar_todos()
        print("🔍 Controlador - primer producto:", prods[0] if prods else "Ninguno")
        return prods

       
    def obtener_productos_por_nombre(self, nombre):
        return self.productos_model.buscar_por_nombre(nombre)

    def obtener_productos_por_codigo(self, codigo):
        return self.productos_model.buscar_por_codigo(codigo)
    
    def obtener_metodos_pago_con_id(self):
        """Retorna lista de tuplas (id, nombre) de métodos de pago activos."""
        from modules.reportes import Reportes
        reportes = Reportes()
        return reportes.obtener_metodos_pago()

    def obtener_producto_por_id(self, producto_id):
        return self.productos_model.buscar_por_id(producto_id)
    
    
# En controllers/ventas_controller.py, dentro de la clase VentasController

    def obtener_metodo_costeo_actual(self):
        """Retorna el método de costeo guardado en preferencias (PROMEDIO, FIFO, LIFO)"""
        try:
            from database.conexion import Database
            db = Database()
            db.conectar()
            resultado = db.obtener_una_fila(
                "SELECT valor FROM preferencias WHERE clave = 'metodo_costeo'"
            )
            db.cerrar()
            if resultado and resultado['valor']:
                return resultado['valor']
        except Exception as e:
            print(f"Error obteniendo método de costeo: {e}")
        return 'PROMEDIO'  # valor por defecto

    def registrar_venta(self, carrito, metodo_pago_id, metodo_costeo, cliente_id=None):
        """
        Toma los items del carrito, el id del método de pago, el método de costeo y opcionalmente el cliente.
        Retorna (bool, int or None) donde bool indica éxito y int es el ID de venta o None.
        """
        items = []
        for item in carrito:
            items.append({
                'producto_id': item['id'],
                'cantidad': item['cantidad'],
                'precio': item['precio']
            })
        venta_id = self.ventas_model.registrar_venta(
            items, metodo_pago_id, metodo_costeo, cliente_id=cliente_id, vendedor_id=1
        )
        return (venta_id is not None, venta_id)
