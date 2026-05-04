# ia/chatbot_ligero.py
import requests
import subprocess
import os
import time
import sys

class ChatbotPOSLigero:
    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.ollama_path = os.path.join(base_dir, 'ollama', 'ollama.exe')
        self.base_url = "http://localhost:11434"
        self.proceso = None
    
    def iniciar_servidor(self):
        """Inicia Ollama si no está corriendo"""
        try:
            requests.get(f"{self.base_url}/api/tags", timeout=2)
            print("✅ Ollama ya está corriendo")
            return True
        except:
            print("🔄 Iniciando servidor Ollama...")
            try:
                self.proceso = subprocess.Popen(
                    [self.ollama_path, "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                time.sleep(5)
                print("✅ Servidor iniciado")
                return True
            except Exception as e:
                print(f"❌ Error iniciando Ollama: {e}")
                return False
    
    def preguntar(self, pregunta, modelo="gemma2"):
        """Envía una pregunta con parámetros optimizados para bajo consumo"""
        try:
            # Agregar instrucción de idioma al prompt
            prompt_completo = f"Responde en español: {pregunta}"
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": modelo,
                    "prompt": prompt_completo,  # ← Usamos el prompt modificado
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 50,
                        "num_ctx": 512,
                        "num_batch": 1,
                        "num_thread": 2,
                        "repeat_last_n": 64,
                        "repeat_penalty": 1.1,
                        "top_k": 20,
                        "top_p": 0.7,
                        "min_p": 0.05,
                        "tfs_z": 1.0,
                        "typical_p": 1.0,
                        "presence_penalty": 0.0,
                        "frequency_penalty": 0.0,
                        "mirostat": 0,
                        "mirostat_tau": 5.0,
                        "mirostat_eta": 0.1,
                        "penalize_nl": False,
                        "seed": -1,
                        "stop": [],
                        "num_keep": 0,
                        "logit_bias": {}
                    }
                },
                timeout=60
            )
            
            if response.status_code == 200:
                return response.json()["response"]
            else:
                return f"Error {response.status_code}"
                
        except requests.exceptions.ConnectionError:
            return "❌ No se pudo conectar a Ollama"
        except Exception as e:
            return f"❌ Error: {e}"
    
    def detener(self):
        if self.proceso:
            self.proceso.terminate()
            print("🛑 Servidor detenido")

# =====================================================
# PRUEBA RÁPIDA
# =====================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🤖 CHATBOT LIGERO - MODO BAJO CONSUMO")
    print("=" * 60)
    
    bot = ChatbotPOSLigero()
    
    if not bot.iniciar_servidor():
        print("❌ No se pudo iniciar el servidor")
        sys.exit(1)
    
    print("\n🔍 Verificando modelo Gemma2...")
    try:
        response = requests.get("http://localhost:11434/api/tags")
        modelos = response.json().get('models', [])
        
        gemma_instalado = False
        for m in modelos:
            if 'gemma2' in m.get('name', '').lower():
                gemma_instalado = True
                print(f"✅ Modelo encontrado: {m['name']}")
                break
        
        if not gemma_instalado:
            print("❌ Modelo Gemma2 no encontrado")
            bot.detener()
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Error verificando modelos: {e}")
        bot.detener()
        sys.exit(1)
    
    # Preguntas de prueba
    preguntas = [
        "¿Qué productos tienes?",
        "¿Cuánto cuesta el ron?",
        "¿Aceptan tarjetas?"
    ]
    
    print("\n📝 Haciendo preguntas (modo ahorro):\n")
    
    for i, pregunta in enumerate(preguntas, 1):
        print(f"Pregunta {i}: {pregunta}")
        print("-" * 40)
        
        respuesta = bot.preguntar(pregunta)
        print(f"Respuesta: {respuesta}\n")
        
        if i < len(preguntas):
            input("Presiona Enter para continuar...")
    
    bot.detener()
    print("\n✅ Prueba completada")