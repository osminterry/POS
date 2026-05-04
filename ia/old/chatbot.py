# ia/chatbot.py
import requests
import subprocess
import os
import time
import sys

class ChatbotPOS:
    def __init__(self):
        # Buscar ollama.exe en la carpeta del proyecto
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.ollama_path = os.path.join(base_dir, 'ollama', 'ollama.exe')
        self.base_url = "http://localhost:11434"
        self.proceso = None
    
    def iniciar_servidor(self):
        """Inicia Ollama si no está corriendo"""
        try:
            # Verificar si ya responde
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
                # Esperar a que inicie
                time.sleep(5)
                print("✅ Servidor iniciado")
                return True
            except Exception as e:
                print(f"❌ Error iniciando Ollama: {e}")
                return False
    
    def preguntar(self, pregunta, modelo="gemma2"):
        """Envía una pregunta al chatbot"""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": modelo,
                    "prompt": pregunta,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 200
                    }
                },
                timeout=60
            )
            
            if response.status_code == 200:
                return response.json()["response"]
            else:
                return f"Error {response.status_code}: {response.text}"
                
        except requests.exceptions.ConnectionError:
            return "❌ No se pudo conectar a Ollama. ¿Está el servidor corriendo?"
        except Exception as e:
            return f"❌ Error: {e}"
    
    def detener(self):
        """Detiene el servidor si fue iniciado por nosotros"""
        if self.proceso:
            self.proceso.terminate()
            print("🛑 Servidor detenido")

# =====================================================
# PRUEBA RÁPIDA
# =====================================================

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 PRUEBA DEL CHATBOT CON GEMMA 2")
    print("=" * 60)
    
    bot = ChatbotPOS()
    
    # 1. Iniciar servidor
    if not bot.iniciar_servidor():
        print("❌ No se pudo iniciar el servidor")
        sys.exit(1)
    
    # 2. Verificar que Gemma está disponible
    print("\n🔍 Verificando modelo Gemma...")
    try:
        response = requests.get("http://localhost:11434/api/tags")
        modelos = response.json().get('models', [])
        
        gemma_instalado = False
        for m in modelos:
            if 'gemma' in m.get('name', '').lower():
                gemma_instalado = True
                print(f"✅ Modelo encontrado: {m['name']}")
                break
        
        if not gemma_instalado:
            print("❌ Modelo Gemma no encontrado")
            print("   Ejecuta en terminal: ollama run gemma3")
            bot.detener()
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Error verificando modelos: {e}")
        bot.detener()
        sys.exit(1)
    
    # 3. Hacer preguntas de prueba
    preguntas = [
        "¿Qué productos tienes disponibles?",
        "¿Cuánto cuesta el ron?",
        "¿Aceptan tarjetas de crédito?"
    ]
    
    print("\n📝 Haciendo preguntas de prueba:\n")
    
    for i, pregunta in enumerate(preguntas, 1):
        print(f"Pregunta {i}: {pregunta}")
        print("-" * 40)
        
        respuesta = bot.preguntar(pregunta)
        print(f"Respuesta: {respuesta}\n")
        
        if i < len(preguntas):
            input("Presiona Enter para la siguiente pregunta...")
    
    # 4. Pregunta personalizada
    print("\n💬 Ahora puedes hacer tu propia pregunta:")
    pregunta_user = input("> ")
    if pregunta_user:
        respuesta = bot.preguntar(pregunta_user)
        print(f"\nRespuesta: {respuesta}")
    
    # 5. Detener servidor
    bot.detener()
    print("\n✅ Prueba completada")