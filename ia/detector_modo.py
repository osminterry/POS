# ia/detector_modo.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))  # Agregar esta línea

import psutil
from typing import Dict, Tuple
from database.config_manager import ConfigManager

class DetectorModo:
    """Detecta el modo óptimo del chatbot según hardware y tamaño del negocio"""
    
    # Umbrales de RAM (en GB)
    UMBRALES_RAM = {
        'instantaneo': 4.0,      # <4GB → Instantáneo
        'balanceado': 6.0,        # 4-6GB → Balanceado  
        'conversacional': float('inf')  # >6GB → Conversacional
    }
    
    # Umbrales de productos
    UMBRALES_PRODUCTOS = {
        'instantaneo': 50,        # <50 → Instantáneo
        'balanceado': 200,         # 50-200 → Balanceado
        'conversacional': float('inf')  # >200 → Conversacional
    }
    
    # Niveles de severidad
    SEVERIDAD = {
        'info': 0,
        'sugerencia': 1,
        'advertencia': 2,
        'critico': 3
    }
    
    def __init__(self):
        self.config = ConfigManager()
    
    def obtener_ram_disponible(self) -> float:
        """Retorna la RAM disponible en GB"""
        mem = psutil.virtual_memory()
        return mem.available / (1024**3)  # Convertir a GB
    
    def obtener_total_productos(self) -> int:
        """Retorna el total de productos activos en la BD"""
        # Esta función necesitará acceso a la BD
        # Por ahora, retornamos un valor simulado
        # TODO: Implementar consulta real
        return 100  # Valor simulado
    
    def modo_segun_ram(self, ram_gb: float) -> str:
        """Determina el modo según RAM disponible"""
        if ram_gb < self.UMBRALES_RAM['instantaneo']:
            return 'instantaneo'
        elif ram_gb < self.UMBRALES_RAM['balanceado']:
            return 'balanceado'
        else:
            return 'conversacional'
    
    def modo_segun_productos(self, total_productos: int) -> str:
        """Determina el modo según cantidad de productos"""
        if total_productos < self.UMBRALES_PRODUCTOS['instantaneo']:
            return 'instantaneo'
        elif total_productos < self.UMBRALES_PRODUCTOS['balanceado']:
            return 'balanceado'
        else:
            return 'conversacional'
    
    def recomendar_modo(self) -> Tuple[str, str, int]:
        """
        Determina el modo óptimo combinando RAM y productos.
        
        Returns:
            Tuple[str, str, int]: (modo_recomendado, razon, nivel_severidad)
        """
        ram = self.obtener_ram_disponible()
        productos = self.obtener_total_productos()
        
        modo_ram = self.modo_segun_ram(ram)
        modo_productos = self.modo_segun_productos(productos)
        
        # Obtener modo actual
        modo_actual_dict = self.config.obtener_modo_chatbot()
        modo_actual = modo_actual_dict.get('modo_chatbot', 'automatico')
        fue_manual = modo_actual_dict.get('modo_fue_manual', 0)
        
        # Si es manual, respetar pero sugerir
        if fue_manual:
            if modo_actual != 'automatico':
                return (modo_actual, 
                       "Modo manual seleccionado por usuario", 
                       self.SEVERIDAD['info'])
        
        # Determinar modo recomendado (el más restrictivo)
        orden_modos = {'instantaneo': 0, 'balanceado': 1, 'conversacional': 2}
        modo_recomendado = modo_ram if orden_modos[modo_ram] <= orden_modos[modo_productos] else modo_productos
        
        # Calcular severidad de la diferencia
        if modo_actual == 'automatico' or modo_actual == modo_recomendado:
            return (modo_recomendado, 
                   f"Modo óptimo según hardware ({ram:.1f}GB RAM, {productos} productos)", 
                   self.SEVERIDAD['info'])
        
        diff = orden_modos[modo_recomendado] - orden_modos.get(modo_actual, 0)
        
        if diff <= -2:
            severidad = self.SEVERIDAD['critico']
            razon = f"⚠️ MODO CRÍTICO: Tu hardware ({ram:.1f}GB RAM) no soporta el modo {modo_actual}. Riesgo de fallos."
        elif diff <= -1:
            severidad = self.SEVERIDAD['advertencia']
            razon = f"⚠️ ADVERTENCIA: El modo {modo_actual} puede ser lento con {ram:.1f}GB RAM."
        elif diff >= 2:
            severidad = self.SEVERIDAD['sugerencia']
            razon = f"💡 SUGERENCIA: Podrías usar modo {modo_recomendado} para mejor experiencia ({ram:.1f}GB RAM)."
        elif diff >= 1:
            severidad = self.SEVERIDAD['sugerencia']
            razon = f"💡 SUGERENCIA: Modo {modo_recomendado} sería más rápido con {ram:.1f}GB RAM."
        else:
            severidad = self.SEVERIDAD['info']
            razon = f"Modo actual adecuado para {ram:.1f}GB RAM"
        
        return (modo_recomendado, razon, severidad)
    
    def obtener_diagnostico_completo(self) -> Dict:
        """Retorna un diagnóstico completo del sistema"""
        ram = self.obtener_ram_disponible()
        productos = self.obtener_total_productos()
        modo_recomendado, razon, severidad = self.recomendar_modo()
        
        modo_actual_dict = self.config.obtener_modo_chatbot()
        modo_actual = modo_actual_dict.get('modo_chatbot', 'automatico')
        
        return {
            'ram_gb': round(ram, 2),
            'total_productos': productos,
            'modo_actual': modo_actual,
            'modo_recomendado': modo_recomendado,
            'razon': razon,
            'severidad': severidad,
            'severidad_texto': ['info', 'sugerencia', 'advertencia', 'critico'][severidad],
            'fue_manual': modo_actual_dict.get('modo_fue_manual', 0) == 1
        }

# =====================================================
# PRUEBA RÁPIDA
# =====================================================
if __name__ == "__main__":
    detector = DetectorModo()
    diagnostico = detector.obtener_diagnostico_completo()
    
    print("="*60)
    print("🔍 DIAGNÓSTICO DEL SISTEMA")
    print("="*60)
    print(f"💾 RAM disponible: {diagnostico['ram_gb']} GB")
    print(f"📦 Productos en BD: {diagnostico['total_productos']}")
    print(f"⚙️  Modo actual: {diagnostico['modo_actual']}")
    print(f"🎯 Modo recomendado: {diagnostico['modo_recomendado']}")
    print(f"📊 Severidad: {diagnostico['severidad_texto'].upper()}")
    print(f"💬 {diagnostico['razon']}")