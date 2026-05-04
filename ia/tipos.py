# ia/tipos.py
from typing import Optional
from dataclasses import dataclass
from enum import Enum

class ModoOperacion(Enum):
    INSTANTANEO = "instantaneo"
    BALANCEADO = "balanceado"
    CONVERSACIONAL = "conversacional"

class FuenteRespuesta(Enum):
    SQL = "sql"                    # Datos reales de BD
    TEMPLATE = "template"          # Respuesta predefinida
    LLM_CACHE = "llm_cache"        # Respuesta LLM previa guardada
    LLM_GENERADO = "llm_generado"  # LLM en tiempo real
    FALLBACK = "fallback"          # Mensaje de contingencia

@dataclass
class RespuestaChatbot:
    texto: str
    intencion: str
    confianza: float
    fuente: FuenteRespuesta
    tiempo_ms: int
    requiere_llm: bool = False
    error: Optional[str] = None