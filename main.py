# main.py
import sys
import os

# Asegurar que Python encuentra los módulos
sys.path.append(os.path.dirname(__file__))

from PyQt5.QtWidgets import QApplication
from package.views.ventana_principal import VentanaPrincipal

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = VentanaPrincipal()
    ventana.show()
    sys.exit(app.exec_())