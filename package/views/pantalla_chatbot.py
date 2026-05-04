# package/views/pantalla_chatbot.py
import sys
import os
from PyQt5 import QtGui
from datetime import datetime
from html import escape
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from PyQt5.QtWidgets import QWidget, QMessageBox
from PyQt5.QtCore import pyqtSlot, QThread, pyqtSignal
from package.ui_compiled.pantalla_chatbot_ui import Ui_PantallaChatbot
from ia.chatbot_integrado import ChatbotIntegrado
from ia.detector_modo import DetectorModo
from database.config_manager import ConfigManager


class WorkerRespuesta(QThread):
    respuesta_completa = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, chatbot, mensaje, modo="instantaneo"):
        super().__init__()
        self.chatbot = chatbot
        self.mensaje = mensaje
        self.modo = modo
    
    def run(self):
        try:
            respuesta = self.chatbot.preguntar(self.mensaje, modo=self.modo)
            self.respuesta_completa.emit(respuesta)
        except Exception as e:
            self.error.emit(str(e))


class PantallaChatbot(QWidget, Ui_PantallaChatbot):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        
        self.chatbot = ChatbotIntegrado()
        self._configurar_ui_segun_hardware()
        # Inicializar componentes
        self.chatbot = ChatbotIntegrado()
        self.detector = DetectorModo()
        self.config_mgr = ConfigManager()
        
        # Valor por defecto para el modo de respuesta
        self.modo_respuesta = "instantaneo"
        
        # Conectar botones básicos
        self.btn_enviar.clicked.connect(self.enviar_mensaje)
        self.btn_limpiar.clicked.connect(self.limpiar_chat)
        self.txt_mensaje.returnPressed.connect(self.enviar_mensaje)
        
        # Inicializar selector de modo
        self.inicializar_selector_modo()
        self.conectar_eventos_modo()
        
        # Verificar conexión y mostrar bienvenida
        self.verificar_conexion()
        self.mostrar_bienvenida()
        
        # Configurar frame de advertencia (sin duplicar)
        self.frame_advertencia.setVisible(False)
        self.conectar_eventos_advertencia()
        
        # Verificar advertencia inicial
        self.verificar_advertencia_inicial()


    def _configurar_ui_segun_hardware(self):
        """Ajusta la UI según las capacidades detectadas."""
        capacidad = self.chatbot.capacidad
        recomendacion = capacidad["recomendacion"]
        
        if recomendacion == "instantaneo_forzado":
            # Ocultar selector de modo (solo permitir Instantáneo)
            self.cmb_modo_chatbot.clear()
            self.cmb_modo_chatbot.addItem("⚡ Instantáneo (Recomendado)")
            self.cmb_modo_chatbot.setEnabled(False)
            # Mostrar mensaje informativo
            self.lbl_info_modo.setText("Modo optimizado para este equipo")
            self.lbl_estado_modo.setText("⚠️ Hardware limitado")
            self.lbl_estado_modo.setStyleSheet("color: #ff6600;")
        elif recomendacion == "llm_lento_permitido":
            # Mantener selector pero con advertencia
            self.lbl_info_modo.setText("Modo Conversacional lento (20-30s)")
            self.lbl_estado_modo.setText("🐌 Hardware moderado")
            self.lbl_estado_modo.setStyleSheet("color: #ff6600;")
        else:
            # Hardware óptimo, sin mensajes especiales
            pass


    def verificar_conexion(self):
        try:
            if self.chatbot.iniciar_servidor():
                self.lbl_estado.setText("✅ Conectado")
                self.lbl_estado.setStyleSheet("color: green;")
            else:
                self.lbl_estado.setText("❌ Error de conexión")
                self.lbl_estado.setStyleSheet("color: red;")
        except Exception as e:
            print(f"Error de conexión: {e}")
            self.lbl_estado.setText("❌ Error")
            self.lbl_estado.setStyleSheet("color: red;")
    
    def mostrar_bienvenida(self):
        self.agregar_mensaje_sistema("🧑", "¡Hola! Soy el asistente virtual. Pregúntame sobre productos, precios o disponibilidad.")
    
    def enviar_mensaje(self):
        mensaje = self.txt_mensaje.text().strip()
        if not mensaje or len(mensaje) > 500:
            return

        self.agregar_mensaje_usuario(mensaje)
        self.txt_mensaje.clear()
        self.txt_mensaje.setFocus()
        self.set_controles_habilitados(False)

        # Obtener modo del combo
        texto_modo = self.cmb_modo_chatbot.currentText()
        modo_map = {
            "🤖 Automático": "automatico",
            "⚡ Instantáneo": "instantaneo",
            "⚖️ Balanceado": "balanceado",
            "🎭 Conversacional": "conversacional"
        }
        modo_seleccionado = modo_map.get(texto_modo, "instantaneo")
        self.modo_respuesta = modo_seleccionado  # actualizar variable para uso futuro

        # Mostrar estado
        self.lbl_estado.setText(f"⏳ {modo_seleccionado}...")

        # Worker con modo
        self.worker = WorkerRespuesta(self.chatbot, mensaje, self.modo_respuesta)
        self.worker.respuesta_completa.connect(self.mostrar_respuesta_completa) # type: ignore[arg-type]
        self.worker.error.connect(self.mostrar_error) # type: ignore[arg-type]
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()
    
    @pyqtSlot(str)
    def mostrar_respuesta_completa(self, respuesta: str):
        """Muestra la respuesta completa del chatbot"""
        self.agregar_mensaje_chatbot(respuesta)
        self.set_controles_habilitados(True)
        self.lbl_estado.setText("✅ Conectado")
        self.txt_mensaje.setFocus()
    
    @pyqtSlot(str)
    def mostrar_error(self, error_msg: str):
        self.agregar_mensaje_sistema("❌ Error", error_msg)
        self.set_controles_habilitados(True)
        self.lbl_estado.setText("❌ Error")
        self.scroll_al_final()
        self.txt_mensaje.setFocus()
    
    def agregar_mensaje_usuario(self, mensaje: str):
        timestamp = datetime.now().strftime("%H:%M")
        mensaje_seguro = escape(mensaje).replace('\n', '<br>')
        
        html = f"""
        <div style='margin: 5px; text-align: right;'>
            <span style='background-color: #DCF8C6; padding: 8px; border-radius: 10px; display: inline-block; max-width: 70%; word-wrap: break-word;'>
                <b>Tú</b> ({timestamp})<br>{mensaje_seguro}
            </span>
        </div>
        """
        self.txt_chat.append(html)
        self.scroll_al_final()
    
    def agregar_mensaje_chatbot(self, mensaje: str):
        timestamp = datetime.now().strftime("%H:%M")
        mensaje_seguro = escape(mensaje).replace('\n', '<br>')
        
        html = f"""
        <div style='margin: 5px; text-align: left;'>
            <span style='background-color: #E5E5EA; padding: 8px; border-radius: 10px; display: inline-block; max-width: 70%; word-wrap: break-word;'>
                <b>🧑 Asistente</b> ({timestamp})<br>{mensaje_seguro}
            </span>
        </div>
        """
        self.txt_chat.append(html)
        self.scroll_al_final()
    
    def agregar_mensaje_sistema(self, titulo: str, mensaje: str):
        timestamp = datetime.now().strftime("%H:%M")
        mensaje_seguro = escape(mensaje).replace('\n', '<br>')
        
        html = f"""
        <div style='margin: 5px; text-align: center;'>
            <span style='background-color: #F0F0F0; padding: 5px; border-radius: 5px; font-style: italic; display: inline-block; max-width: 90%;'>
                <b>{escape(titulo)}</b> ({timestamp})<br>{mensaje_seguro}
            </span>
        </div>
        """
        self.txt_chat.append(html)
        self.scroll_al_final()
    
    def scroll_al_final(self):
        scrollbar = self.txt_chat.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def limpiar_chat(self):
        respuesta = QMessageBox.question(
            self, "Limpiar chat",
            "¿Borrar todo el historial de la conversación?",
            QMessageBox.Yes | QMessageBox.No
        )
        if respuesta == QMessageBox.Yes:
            self.txt_chat.clear()
            self.mostrar_bienvenida()
    
    def set_controles_habilitados(self, habilitado: bool):
        self.txt_mensaje.setEnabled(habilitado)
        self.btn_enviar.setEnabled(habilitado)
    
    def closeEvent(self, event):
        self.chatbot.detener()
        event.accept()
        
    def _crear_selector_modo(self):
        """Crea combo box para seleccionar modo de respuesta"""
        from PyQt5.QtWidgets import QComboBox, QLabel
        
        # Label
        self.lbl_modo = QLabel("⚡ Modo:", self)
        self.lbl_modo.setGeometry(20, 5, 50, 20)
        font = QtGui.QFont("Arial", 9)
        self.lbl_modo.setFont(font)
        self.lbl_modo.show()
        
        # Combo box
        self.combo_modo = QComboBox(self)
        self.combo_modo.setGeometry(75, 2, 120, 25)
        self.combo_modo.setFont(font)
        self.combo_modo.addItem("Instantáneo", "instantaneo")
        self.combo_modo.addItem("Balanceado", "balanceado")
        self.combo_modo.addItem("Conversacional", "conversacional")
        self.combo_modo.setToolTip(
            "Instantáneo: rápido y directo\n"
            "Balanceado: rápido con toque personal\n"
            "Conversacional: creativo pero lento"
        )
        self.combo_modo.show()
        
        # Mover chat hacia abajo para hacer espacio
        self.txt_chat.setGeometry(20, 35, 601, 476)  # Antes: y=20, height=491
        
        # Conectar
        self.combo_modo.currentIndexChanged.connect(self._cambiar_modo)
        self.modo_respuesta = "instantaneo"
    
    def _cambiar_modo(self, index=None):
        _ = index
        """Cambia el modo de respuesta"""
        self.modo_respuesta = self.combo_modo.currentData()
        print(f"🔄 Modo cambiado a: {self.modo_respuesta}")
        
        
    def conectar_eventos_advertencia(self):
        """Conecta los botones del banner de advertencia"""
        self.btn_cambiar_modo.clicked.connect(self.aceptar_cambio_modo)
        self.btn_recordar_despues.clicked.connect(self.ignorar_advertencia)
        self.btn_cerrar_advertencia.clicked.connect(lambda: self.frame_advertencia.setVisible(False))

    def verificar_advertencia_inicial(self):
        """Verifica si debe mostrar advertencia al abrir el chat"""
        try:
            # Obtener diagnóstico
            diagnostico = self.detector.obtener_diagnostico_completo()
            
            # Guardar en atributos para usar después
            self.diagnostico_actual = diagnostico
            self.modo_recomendado = diagnostico['modo_recomendado']
            
            # Determinar si debe mostrar según severidad y período de ignorar
            if diagnostico['severidad'] >= 2:  # ADVERTENCIA o CRÍTICO
                if self.config_mgr.debe_mostrar_sugerencia():
                    self.mostrar_advertencia(diagnostico)
            elif diagnostico['severidad'] == 1 and not diagnostico['fue_manual']:  # SUGERENCIA y no manual
                if self.config_mgr.debe_mostrar_sugerencia():
                    self.mostrar_sugerencia(diagnostico)
        except Exception as e:
            print(f"Error verificando advertencia: {e}")

    def mostrar_advertencia(self, diagnostico):
        """Muestra banner de advertencia (amarillo/naranja)"""
        mensaje = f"⚠️ {diagnostico['razon']}"
        self.lbl_mensaje_advertencia.setText(mensaje)
        
        # Color según severidad
        if diagnostico['severidad'] == 3:  # CRÍTICO
            self.frame_advertencia.setStyleSheet("background-color: #f8d7da; border: 1px solid #f5c6cb;")
        else:  # ADVERTENCIA
            self.frame_advertencia.setStyleSheet("background-color: #fff3cd; border: 1px solid #ffeeba;")
        
        self.frame_advertencia.setVisible(True)

    def mostrar_sugerencia(self, diagnostico):
        """Muestra banner de sugerencia (azul claro)"""
        mensaje = f"💡 {diagnostico['razon']}"
        self.lbl_mensaje_advertencia.setText(mensaje)
        self.frame_advertencia.setStyleSheet("background-color: #d1ecf1; border: 1px solid #bee5eb;")
        self.frame_advertencia.setVisible(True)

    def aceptar_cambio_modo(self):
        """Acepta el cambio al modo recomendado"""
        if hasattr(self, 'modo_recomendado'):
            # Actualizar modo en configuración
            self.config_mgr.actualizar_modo_chatbot(self.modo_recomendado, fue_manual=True)
            
            # Actualizar el chatbot (esto dependerá de cómo implementes el modo)
            # self.chatbot.cambiar_modo(self.modo_recomendado)
            
            # Ocultar banner
            self.frame_advertencia.setVisible(False)
            
            # Mostrar confirmación
            QMessageBox.information(self, "Modo actualizado", 
                                   f"Modo cambiado a '{self.modo_recomendado}'. Algunos cambios aplicarán en la próxima interacción.")

    def ignorar_advertencia(self):
        """Ignora la advertencia por 7 días"""
        self.config_mgr.establecer_ignorar_sugerencia(7)
        self.frame_advertencia.setVisible(False)
        QMessageBox.information(self, "Recordatorio", 
                               "No volveremos a mostrar esta sugerencia por 7 días.")
        
        
        
        
    def inicializar_selector_modo(self):
        """Configura el combo box con los modos disponibles"""
        self.cmb_modo_chatbot.addItems([
            "🔄 Automático",
            "⚡ Instantáneo",
            "⚖️ Balanceado",
            "🎭 Conversacional"
        ])
        
        # Cargar modo guardado
        modo_actual_dict = self.config_mgr.obtener_modo_chatbot()
        modo_actual = modo_actual_dict.get('modo_chatbot', 'automatico')
        
        # Mapeo de modos a índices
        indices = {
            'automatico': 0,
            'instantaneo': 1,
            'balanceado': 2,
            'conversacional': 3
        }
        
        # Seleccionar el modo actual
        idx = indices.get(modo_actual, 0)
        self.cmb_modo_chatbot.setCurrentIndex(idx)
        
        # Actualizar estado visual
        self.actualizar_estado_modo()

    def conectar_eventos_modo(self):
        """Conecta el cambio de modo con la lógica"""
        self.cmb_modo_chatbot.currentIndexChanged.connect(self.cambio_modo_manual)

    def cambio_modo_manual(self, index):
        modos = ['automatico', 'instantaneo', 'balanceado', 'conversacional']
        modo_seleccionado = modos[index]
        
        # Guardar en configuración
        self.config_mgr.actualizar_modo_chatbot(modo_seleccionado, fue_manual=True)
        
        # Cambiar modo en el chatbot
        if hasattr(self, 'chatbot'):
            self.chatbot.cambiar_modo(modo_seleccionado)  # ← NUEVO
        
        # Actualizar estado visual
        self.actualizar_estado_modo()
        self.lbl_info_modo.setText("(seleccionado por ti)")

    def actualizar_estado_modo(self):
        """Actualiza el label de estado según el modo actual y recomendación"""
        try:
            # Obtener diagnóstico del detector
            diagnostico = self.detector.obtener_diagnostico_completo()
            
            _ = diagnostico['modo_actual']  # Ignorar explícitamente
            modo_recomendado = diagnostico['modo_recomendado']
            severidad = diagnostico['severidad']
            fue_manual = diagnostico.get('fue_manual', False)
            
            # Texto del modo actual en combo (ya está seleccionado)
            
            # Actualizar estado según severidad
            if severidad == 0:
                self.lbl_estado_modo.setText("✅ Óptimo")
                self.lbl_estado_modo.setStyleSheet("color: green;")
                self.lbl_info_modo.setText(f"recomendado: {modo_recomendado}")
            elif severidad == 1:
                self.lbl_estado_modo.setText("💡 Sugerencia")
                self.lbl_estado_modo.setStyleSheet("color: #17a2b8;")
                self.lbl_info_modo.setText(f"recomendado: {modo_recomendado}")
            elif severidad == 2:
                self.lbl_estado_modo.setText("⚠️ Advertencia")
                self.lbl_estado_modo.setStyleSheet("color: orange;")
                self.lbl_info_modo.setText(f"recomendado: {modo_recomendado}")
            elif severidad == 3:
                self.lbl_estado_modo.setText("❌ Crítico")
                self.lbl_estado_modo.setStyleSheet("color: red;")
                self.lbl_info_modo.setText(f"cambia a {modo_recomendado}")
            
            # Si fue manual, indicarlo
            if fue_manual:
                self.lbl_info_modo.setText(self.lbl_info_modo.text() + " (manual)")
                
        except Exception as e:
            print(f"Error actualizando estado del modo: {e}")
            self.lbl_estado_modo.setText("⚙️ Modo")
            self.lbl_info_modo.setText("")        
            
    
