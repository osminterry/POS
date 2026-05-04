# test_principal.py
import sys
from PyQt5.QtWidgets import QApplication
from package.views.ventana_principal import VentanaPrincipal
from database.conexion import Database

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Crear tablas si no existen (antes de que la ventana las necesite)
    db = Database()
    db.conectar()
    db.crear_tablas()   # ← método que definiste
    db.cerrar()

    ventana = VentanaPrincipal()
    ventana.show()
    sys.exit(app.exec_())
