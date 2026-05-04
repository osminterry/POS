import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from modules.lotes import Lotes

class LotesController:
    def __init__(self):
        self.model = Lotes()

    def listar_todos(self):
        return self.model.listar_todos()

    def listar_activos(self):
        return self.model.listar_activos()

    def obtener_por_id(self, lote_id):
        return self.model.obtener_por_id(lote_id)

    def guardar(self, lote_id, producto_id, cantidad_inicial, precio_unitario,
                codigo_lote, proveedor_id, fecha_vencimiento, activo):
        if lote_id is None:  # nuevo
            return self.model.insertar(
                producto_id, cantidad_inicial, precio_unitario,
                codigo_lote, proveedor_id, fecha_vencimiento, activo
            )
        else:  # actualizar
            self.model.actualizar(
                lote_id, producto_id, cantidad_inicial, precio_unitario,
                codigo_lote, proveedor_id, fecha_vencimiento, activo
            )
            return lote_id

    def eliminar(self, lote_id):
        self.model.eliminar(lote_id)

    def obtener_productos_para_combo(self):
        return self.model.obtener_productos_para_combo()

    def obtener_proveedores_para_combo(self):
        return self.model.obtener_proveedores_para_combo()
    
    def generar_siguiente_codigo_lote(self, producto_id):
        return self.model.generar_siguiente_codigo_lote(producto_id)   

    def cerrar(self):
        self.model.cerrar()