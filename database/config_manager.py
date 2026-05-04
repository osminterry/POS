# database/config_manager.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from database.conexion import Database

class ConfigManager:
    """Gestiona las preferencias de configuración del sistema"""
    
    def __init__(self, db: Optional[Database] = None):
        """
        Inicializa el gestor de configuración.
        
        Args:
            db: Conexión existente a la base de datos (opcional)
        """
        self.db = db if db else Database()
        self._conexion_propia = (db is None)
    
    def _conectar(self):
        """Conecta a la base de datos si es necesario"""
        if self._conexion_propia:
            self.db.conectar()
    
    def _cerrar(self):
        """Cierra la conexión si fue creada por esta instancia"""
        if self._conexion_propia:
            self.db.cerrar()
    
    def obtener_configuracion_completa(self) -> Dict[str, Any]:
        """
        Obtiene toda la configuración actual del sistema.
        
        Returns:
            Dict con todos los campos de la tabla configuracion
        """
        self._conectar()
        try:
            config = self.db.obtener_una_fila("SELECT * FROM configuracion WHERE id = 1")
            return dict(config) if config else {}
        finally:
            self._cerrar()
    
    def actualizar_configuracion(self, **kwargs) -> bool:
        """
        Actualiza campos específicos de la configuración.
        
        Args:
            **kwargs: Pares campo=valor a actualizar
        
        Returns:
            True si se actualizó correctamente
        """
        if not kwargs:
            return False
        
        self._conectar()
        try:
            # Construir SET dinámicamente
            sets = []
            valores = []
            for campo, valor in kwargs.items():
                sets.append(f"{campo} = ?")
                valores.append(valor)
            
            query = f"UPDATE configuracion SET {', '.join(sets)} WHERE id = 1"
            self.db.ejecutar(query, valores)
            self.db.commit()
            return True
        except Exception as e:
            print(f"Error actualizando configuración: {e}")
            return False
        finally:
            self._cerrar()
    
    # =====================================================
    # MÉTODOS ESPECÍFICOS PARA CHATBOT
    # =====================================================
    
    def obtener_modo_chatbot(self) -> Dict[str, Any]:
        """
        Obtiene el modo actual del chatbot y metadatos asociados.
        
        Returns:
            Dict con: modo_chatbot, modo_fue_manual, fecha_cambio_modo
        """
        self._conectar()
        try:
            resultado = self.db.obtener_una_fila("""
                SELECT 
                    modo_chatbot, 
                    modo_fue_manual, 
                    fecha_cambio_modo,
                    ignorar_sugerencia_hasta
                FROM configuracion 
                WHERE id = 1
            """)
            
            if resultado:
                return dict(resultado)
            else:
                # Valores por defecto si no hay registro
                return {
                    'modo_chatbot': 'automatico',
                    'modo_fue_manual': 0,
                    'fecha_cambio_modo': None,
                    'ignorar_sugerencia_hasta': None
                }
        finally:
            self._cerrar()
    
    def actualizar_modo_chatbot(self, modo: str, fue_manual: bool = False):
        """
        Actualiza el modo del chatbot y registra el cambio.
        
        Args:
            modo: 'automatico', 'instantaneo', 'balanceado', 'conversacional'
            fue_manual: True si fue cambio manual del usuario
        """
        self._conectar()
        try:
            ahora = datetime.now().isoformat()
            self.db.ejecutar("""
                UPDATE configuracion SET 
                    modo_chatbot = ?,
                    modo_fue_manual = ?,
                    fecha_cambio_modo = ?
                WHERE id = 1
            """, (modo, 1 if fue_manual else 0, ahora))
            self.db.commit()
            print(f"✅ Modo chatbot actualizado a: {modo} (manual={fue_manual})")
        except Exception as e:
            print(f"❌ Error actualizando modo chatbot: {e}")
        finally:
            self._cerrar()
    
    def establecer_ignorar_sugerencia(self, dias: int = 7):
        """
        Establece un período para ignorar sugerencias de cambio de modo.
        
        Args:
            dias: Número de días para ignorar sugerencias
        """
        self._conectar()
        try:
            hasta = (datetime.now() + timedelta(days=dias)).isoformat()
            self.db.ejecutar("""
                UPDATE configuracion SET ignorar_sugerencia_hasta = ? WHERE id = 1
            """, (hasta,))
            self.db.commit()
            print(f"✅ Sugerencias ignoradas hasta: {hasta}")
        except Exception as e:
            print(f"❌ Error estableciendo ignorar_sugerencia: {e}")
        finally:
            self._cerrar()
    
    def debe_mostrar_sugerencia(self) -> bool:
        """
        Verifica si es momento de mostrar sugerencia de cambio de modo.
        
        Returns:
            True si debe mostrar sugerencia, False si está en período de ignorar
        """
        self._conectar()
        try:
            resultado = self.db.obtener_una_fila("""
                SELECT ignorar_sugerencia_hasta FROM configuracion WHERE id = 1
            """)
            
            if resultado and resultado['ignorar_sugerencia_hasta']:
                hasta = datetime.fromisoformat(resultado['ignorar_sugerencia_hasta'])
                return datetime.now() > hasta
            return True
        except Exception as e:
            print(f"Error verificando sugerencia: {e}")
            return True  # Por defecto, mostrar sugerencia
        finally:
            self._cerrar()
    
    def limpiar_ignorar_sugerencia(self):
        """Limpia el período de ignorar sugerencias (para pruebas)"""
        self._conectar()
        try:
            self.db.ejecutar("""
                UPDATE configuracion SET ignorar_sugerencia_hasta = NULL WHERE id = 1
            """)
            self.db.commit()
            print("✅ Período de ignorar sugerencias limpiado")
        except Exception as e:
            print(f"❌ Error limpiando ignorar_sugerencia: {e}")
        finally:
            self._cerrar()
    
    # =====================================================
    # MÉTODOS PARA GESTIÓN GENERAL
    # =====================================================
    
    def reiniciar_a_valores_default(self):
        """Reinicia toda la configuración a valores por defecto"""
        self._conectar()
        try:
            self.db.ejecutar("""
                UPDATE configuracion SET 
                    metodo_costeo = 'PROMEDIO',
                    nombre_negocio = NULL,
                    direccion_negocio = NULL,
                    telefono_negocio = NULL,
                    mensaje_ticket = NULL,
                    modo_chatbot = 'automatico',
                    modo_fue_manual = 0,
                    fecha_cambio_modo = NULL,
                    ignorar_sugerencia_hasta = NULL
                WHERE id = 1
            """)
            self.db.commit()
            print("✅ Configuración reiniciada a valores por defecto")
        except Exception as e:
            print(f"❌ Error reiniciando configuración: {e}")
        finally:
            self._cerrar()
    
    def obtener_historial_cambios(self) -> List[Dict[str, Any]]:
        """
        Obtiene el historial de cambios de configuración.
        NOTA: Esto requeriría una tabla separada de auditoría.
        Por ahora, solo devuelve el último cambio registrado.
        """
        self._conectar()
        try:
            resultado = self.db.obtener_una_fila("""
                SELECT 
                    modo_chatbot as nuevo_valor,
                    fecha_cambio_modo as fecha_cambio,
                    modo_fue_manual as fue_manual
                FROM configuracion 
                WHERE id = 1 AND fecha_cambio_modo IS NOT NULL
            """)
            
            if resultado:
                return [dict(resultado)]
            return []
        finally:
            self._cerrar()