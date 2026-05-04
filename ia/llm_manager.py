# ia/llm_manager.py
import requests
import time
from typing import Optional, Callable
from dataclasses import dataclass

@dataclass
class LLMConfig:
    modelo: str = "tinyllama"
    timeout_segundos: int = 8
    max_tokens: int = 50
    temperatura: float = 0.5
    max_fallos_consecutivos: int = 2
    tiempo_enfriamiento_segundos: int = 60  # 1 minuto

class LLMManager:
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig()
        self.base_url = "http://localhost:11434"
        self.fallos_consecutivos = 0
        self.ultimo_fallo = 0.0
        self.esta_disponible = True
        self._cache_respuestas: dict[int, str] = {}   # <-- anotación añadida

    def _en_periodo_enfriamiento(self) -> bool:
        if self.fallos_consecutivos >= self.config.max_fallos_consecutivos:
            tiempo_transcurrido = time.time() - self.ultimo_fallo
            if tiempo_transcurrido < self.config.tiempo_enfriamiento_segundos:
                return True
            else:
                # Resetear después del enfriamiento
                self.fallos_consecutivos = 0
                self.esta_disponible = True
        return False

    def generar(self, prompt: str, _callback_stream: Optional[Callable] = None) -> Optional[str]:
        """
        Genera texto con LLM. Retorna None si falla o está en enfriamiento.
        El parámetro _callback_stream está reservado para futura implementación de streaming.
        """
        # Verificar circuit breaker
        if self._en_periodo_enfriamiento():
            print("🔴 LLM en período de enfriamiento por fallos previos")
            return None

        # Cache simple para evitar llamadas repetidas
        cache_key = hash(prompt) % 1000
        if cache_key in self._cache_respuestas:
            return self._cache_respuestas[cache_key]

        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.config.modelo,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.config.temperatura,
                        "num_predict": self.config.max_tokens,
                        "num_ctx": 256
                    }
                },
                timeout=self.config.timeout_segundos
            )

            if response.status_code == 200:
                texto = response.json().get("response", "").strip()
                if texto:
                    # Guardar en cache (simple, evita guardar demasiado)
                    if len(self._cache_respuestas) > 20:
                        self._cache_respuestas.popitem()
                    self._cache_respuestas[cache_key] = texto
                    # Resetear contador de fallos
                    self.fallos_consecutivos = 0
                    return texto

            # Si llegó aquí, respuesta vacía o error HTTP
            self._registrar_fallo()
            return None

        except requests.exceptions.Timeout:
            print(f"⏱️ Timeout LLM después de {self.config.timeout_segundos}s")
            self._registrar_fallo()
            return None
        except Exception as e:
            print(f"❌ Error LLM: {e}")
            self._registrar_fallo()
            return None

    def _registrar_fallo(self):
        self.fallos_consecutivos += 1
        self.ultimo_fallo = time.time()
        if self.fallos_consecutivos >= self.config.max_fallos_consecutivos:
            self.esta_disponible = False
            print(f"🔴 Circuit breaker activado: LLM desactivado por {self.config.tiempo_enfriamiento_segundos}s")