import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from modules.metodos_pago import MetodosPago

class MetodosPagoController:
    def __init__(self):
        self.model = MetodosPago()

    def obtener_todos(self):
        return self.model.listar_todos()

    def obtener_activos(self):
        return self.model.listar_activos()

    def guardar(self, id, nombre, orden, activo):
        if id is None:  # nuevo
            return self.model.insertar(nombre, orden, activo)
        else:
            self.model.actualizar(id, nombre, orden, activo)
            return id

    def eliminar(self, id):
        # Verificar si el método está siendo usado en ventas usando la misma conexión
        cursor = self.model.db.ejecutar(
            "SELECT COUNT(*) as total FROM ventas WHERE metodo_pago_id = ?",
            (id,)
        )
        row = cursor.fetchone()
        if row and row['total'] > 0:
            raise Exception("No se puede eliminar un método de pago con ventas asociadas.")
        self.model.eliminar(id)

    def cerrar(self):
        self.model.cerrar()