# test_chatbot.py
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ia.chatbot_integrado import ChatbotIntegrado

def pruebas_automaticas():
    """Pruebas automáticas de intenciones, templates y BD."""
    print("=" * 60)
    print("🤖 PRUEBAS AUTOMÁTICAS DEL CHATBOT")
    print("=" * 60)

    passed = 0
    failed = 0

    # Test 1: Intenciones
    try:
        from ia.intenciones import detectar_intencion

        tests = [
            ("Hola", "saludo"),
            ("Qué productos tienes", "listar_productos"),
            ("Gracias", "despedida"),
        ]

        for pregunta, esperada in tests:
            resultado = detectar_intencion(pregunta)
            if resultado['intencion'] == esperada:
                print(f"✅ '{pregunta}' → {esperada}")
                passed += 1
            else:
                print(f"❌ '{pregunta}' → {resultado['intencion']} (esperaba {esperada})")
                failed += 1

    except Exception as e:
        print(f"❌ Error en intenciones: {e}")
        failed += 3

    # Test 2: Templates
    try:
        from ia.templates import template_saludo, template_productos

        saludo = template_saludo()
        # Aceptar cualquiera de las variantes de saludo
        if saludo and any(g in saludo for g in ["Hola", "Buenas", "Saludos", "Bienvenido"]):
            print("✅ template_saludo")
            passed += 1
        else:
            print("❌ template_saludo")
            failed += 1

        productos = [{'nombre': 'Test', 'precio_venta': 100, 'stock': 5, 'categoria': 'test'}]
        resp = template_productos(productos, 1)
        if resp and "$100" in resp:
            print("✅ template_productos")
            passed += 1
        else:
            print("❌ template_productos")
            failed += 1

    except Exception as e:
        print(f"❌ Error en templates: {e}")
        failed += 2

    # Test 3: BD
    try:
        from database.conexion import Database
        db = Database()
        db.conectar()
        result = db.obtener_una_fila("SELECT 1 as test")
        db.cerrar()

        if result:
            print("✅ Conexión BD")
            passed += 1
        else:
            print("❌ BD sin respuesta")
            failed += 1

    except Exception as e:
        print(f"❌ Error BD: {e}")
        failed += 1

    # Resumen
    print("=" * 60)
    total = passed + failed
    print(f"Resultado: {passed}/{total} ({passed/total*100:.0f}%)")

    if failed == 0:
        print("🎉 ¡Todas las pruebas pasaron!")
        return True
    else:
        print(f"⚠️  {failed} pruebas fallaron. Revisar antes de continuar.")
        return False


def pruebas_chatbot():
    """Prueba el chatbot completo en diferentes modos"""
    print("\n" + "=" * 60)
    print("🤖 PRUEBAS DEL CHATBOT COMPLETO")
    print("=" * 60)

    bot = ChatbotIntegrado()

    # 1. Modo Instantáneo (por defecto)
    print("\n⚡ Modo Instantáneo (debe responder rápido con SQL o mensaje de ayuda)")
    preguntas_instantaneas = [
        "hola",
        "cuál fue la ultima venta",
        "ventas de hoy",
        "qué debo hacer para vender mas"
    ]
    for pregunta in preguntas_instantaneas:
        print(f"\n>>> {pregunta}")
        respuesta = bot.preguntar(pregunta, guardar_historial=False)
        print(f"Respuesta: {respuesta}")

    # 2. Modo Conversacional
    print("\n\n🎭 Modo Conversacional (puede usar LLM, puede ser lento)")
    bot.cambiar_modo("conversacional")
    preguntas_conversacionales = [
        "hola",
        "de qué color es el cielo",
        "qué debo hacer para vender mas"
    ]
    for pregunta in preguntas_conversacionales:
        print(f"\n>>> {pregunta}")
        respuesta = bot.preguntar(pregunta, guardar_historial=False)
        print(f"Respuesta: {respuesta}")

    print("\n✅ Pruebas del chatbot completadas")


def pruebas_interactivas():
    """Bucle interactivo para probar el chatbot manualmente"""
    print("\n" + "=" * 60)
    print("🧪 MODO INTERACTIVO DEL CHATBOT")
    print("Escribe 'salir' para terminar, o 'modo <instantaneo|balanceado|conversacional>' para cambiar.")
    print("=" * 60)

    bot = ChatbotIntegrado()
    print(f"Modo actual: {bot.modo_actual}")

    while True:
        try:
            entrada = input("\nTú: ").strip()
            if not entrada:
                continue
            if entrada.lower() == "salir":
                break
            if entrada.startswith("modo "):
                modo = entrada.split()[1].lower()
                if modo in ["instantaneo", "balanceado", "conversacional"]:
                    bot.cambiar_modo(modo)
                    print(f"Modo cambiado a {modo}")
                else:
                    print("Modo no válido. Opciones: instantaneo, balanceado, conversacional")
                continue

            respuesta = bot.preguntar(entrada, guardar_historial=False)
            print(f"Bot: {respuesta}")
        except KeyboardInterrupt:
            print("\nInterrumpido.")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    # Primero pruebas automáticas
    if pruebas_automaticas():
        # Bucle principal del menú
        while True:
            print("\n¿Qué deseas hacer?")
            print("1. Probar chatbot con preguntas predefinidas")
            print("2. Modo interactivo (escribe tus preguntas)")
            print("3. Abrir interfaz gráfica")
            print("0. Salir")
            opcion = input("Opción (0/1/2/3): ").strip()
            if opcion == "1":
                pruebas_chatbot()
                input("\nPresiona Enter para volver al menú...")
            elif opcion == "2":
                pruebas_interactivas()
                input("\nPresiona Enter para volver al menú...")
            elif opcion == "3":
                from PyQt5.QtWidgets import QApplication
                from package.views.pantalla_chatbot import PantallaChatbot
                app = QApplication(sys.argv)
                ventana = PantallaChatbot()
                ventana.show()
                # Cuando se cierre la ventana, el script sigue al menú
                sys.exit(app.exec_())
            elif opcion == "0":
                print("¡Hasta luego!")
                break
            else:
                print("Opción no válida. Intenta de nuevo.")
    else:
        print("\n🔴 Corrige los errores antes de continuar.")
        sys.exit(1)