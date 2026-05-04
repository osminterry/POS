# test_unitario.py
import sys
import os
from datetime import datetime, timedelta

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ----------------------------------------------------------------------
# Funciones auxiliares
# ----------------------------------------------------------------------
def print_test(nombre, resultado):
    estado = "✅ PASÓ" if resultado else "❌ FALLÓ"
    print(f"{estado} - {nombre}")

# ----------------------------------------------------------------------
# 1. Conexión a la base de datos
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("🔌 PRUEBA DE CONEXIÓN A BASE DE DATOS")
print("="*60)
try:
    from database.conexion import Database
    db = Database()
    if db.conectar():
        print_test("Conexión a la base de datos", True)
        # Probar consulta simple
        cursor = db.ejecutar("SELECT 1 as prueba")
        row = cursor.fetchone()
        if row and row['prueba'] == 1:
            print_test("Consulta simple", True)
        else:
            print_test("Consulta simple", False)
        db.cerrar()
    else:
        print_test("Conexión a la base de datos", False)
except Exception as e:
    print_test("Conexión a la base de datos", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 2. Módulo Productos
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("📦 PRUEBAS DEL MÓDULO PRODUCTOS")
print("="*60)

try:
    from modules.productos import Productos
    prod = Productos()

    # Listar todos (debería funcionar)
    todos = prod.listar_todos()
    print_test("listar_todos()", todos is not None)

    # Buscar por nombre (con un nombre que exista, ej. 'Ron')
    buscados = prod.buscar_por_nombre("Ron")
    print_test("buscar_por_nombre('Ron')", isinstance(buscados, list))

    # Buscar por código (con un código que exista)
    codigo = "7891234567890"
    por_codigo = prod.buscar_por_codigo(codigo)
    print_test(f"buscar_por_codigo('{codigo}')", por_codigo is not None)

    # Crear un producto temporal y luego eliminarlo
    # Usamos una transacción para no dejar basura
    nombre_test = "Producto Test Unitario"
    try:
        nuevo_id = prod.crear_producto(
            codigo_barras="TEST999",
            nombre=nombre_test,
            descripcion="Prueba unitaria",
            categoria="Test",
            precio_compra=100,
            precio_venta=200,
            stock=0,
            stock_minimo=5,
            proveedor_id=None
        )
        if nuevo_id:
            print_test("crear_producto()", True)
            # Buscar por ID
            prod.buscar_por_id(nuevo_id)
            print_test("buscar_por_id()", True)
            # Actualizar
            datos_actualizar = {
                'id': nuevo_id,
                'nombre': nombre_test + " Modificado",
                'codigo_barras': "TEST999",
                'descripcion': "Prueba modificada",
                'categoria': "Test",
                'precio_compra': None,
                'precio_venta': 250,
                'stock_minimo': 10,
                'proveedor_id': None,
                'activo': 1
            }
            prod.actualizar_producto(datos_actualizar)
            print_test("actualizar_producto()", True)
            # Eliminar
            if prod.eliminar_producto(nuevo_id):
                print_test("eliminar_producto()", True)
            else:
                print_test("eliminar_producto()", False)
        else:
            print_test("crear_producto()", False)
    except Exception as e:
        print_test("crear_producto()", False)
        print(f"   Error: {e}")

    prod.cerrar()
except Exception as e:
    print_test("Módulo Productos", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 3. Módulo Clientes
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("👥 PRUEBAS DEL MÓDULO CLIENTES")
print("="*60)

try:
    from modules.clientes import Clientes
    cli = Clientes()

    # Listar todos
    todos = cli.listar_todos()
    print_test("listar_todos()", todos is not None)

    # Buscar por nombre
    buscados = cli.buscar_por_nombre("Juan")
    print_test("buscar_por_nombre('Juan')", isinstance(buscados, list))

    # Crear cliente temporal y luego eliminar
    nombre_test = "Cliente Test Unitario"
    try:
        nuevo_id = cli.crear_cliente(
            nombre=nombre_test,
            apellidos="Apellido",
            telefono="99999999",
            email="test@test.com",
            direccion="Calle Falsa 123"
        )
        if nuevo_id:
            print_test("crear_cliente()", True)
            # Buscar por ID
            cli.buscar_por_id(nuevo_id)
            print_test("buscar_por_id()", True)
            # Actualizar
            cli.actualizar_cliente(
                cliente_id=nuevo_id,
                nombre=nombre_test + " Mod",
                apellidos="Apellido Mod",
                telefono="88888888",
                email="mod@test.com",
                direccion="Calle Mod",
                # puntos=10
            )
            print_test("actualizar_cliente()", True)
            # Historial de compras (puede estar vacío, pero debe ejecutarse)
            historial = cli.historial_compras(nuevo_id)
            print_test("historial_compras()", isinstance(historial, list))
            # Eliminar
            if cli.eliminar_cliente(nuevo_id):
                print_test("eliminar_cliente()", True)
            else:
                print_test("eliminar_cliente()", False)
        else:
            print_test("crear_cliente()", False)
    except Exception as e:
        print_test("crear_cliente()", False)
        print(f"   Error: {e}")

    cli.cerrar()
except Exception as e:
    print_test("Módulo Clientes", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 4. Módulo Lotes
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("🏷️ PRUEBAS DEL MÓDULO LOTES")
print("="*60)

try:
    from modules.lotes import Lotes
    from modules.productos import Productos
    lot = Lotes()
    prod = Productos()

    # Necesitamos un producto real para asociar lotes. Usaremos uno existente (ID 1)
    # o creamos uno temporal.
    # Usaremos el producto ID 1 (Ron Havana Club) porque ya existe y tiene lotes.
    # Si no existe, podemos crearlo temporalmente, pero asumimos que existe.

    producto_id = 1
    # Listar lotes de producto
    lotes = lot.listar_por_producto(producto_id)
    print_test("listar_por_producto()", lotes is not None)

    # Generar siguiente código
    try:
        codigo = lot.generar_siguiente_codigo_lote(producto_id)
        print_test("generar_siguiente_codigo_lote()", codigo is not None and codigo.startswith("LOTE"))
    except Exception as e:
        print_test("generar_siguiente_codigo_lote()", False)
        print(f"   Error: {e}")

    # Insertar un lote temporal y luego eliminarlo (no tenemos método eliminar, pero podemos desactivarlo)
    try:
        nuevo_lote_id = lot.insertar(
            producto_id=producto_id,
            cantidad_inicial=5,
            precio_unitario=100,
            codigo_lote="TEST001",
            proveedor_id=None,
            fecha_vencimiento=None,
            activo=1
        )
        if nuevo_lote_id:
            print_test("insertar()", True)
            # Verificar que se haya insertado
            lote = lot.obtener_por_id(nuevo_lote_id)
            print_test("obtener_por_id()", lote is not None)
            # Descontar lote (simular venta)
            # Nota: usar detalle_venta_id=None para no registrar
            if lot.descontar_lote(nuevo_lote_id, 2, None):
                print_test("descontar_lote()", True)
                # Verificar cantidad restante
                lote2 = lot.obtener_por_id(nuevo_lote_id)
                if lote2 and lote2['cantidad_restante'] == 3:
                    print_test("descontar_lote() cantidad correcta", True)
                else:
                    print_test("descontar_lote() cantidad correcta", False)
            else:
                print_test("descontar_lote()", False)
            # Eliminar lote (no hay método, lo desactivamos)
            # Podríamos llamar a eliminar si existe, pero no lo tenemos; mejor actualizar activo=0
            # Por ahora, lo dejamos; no afecta.
        else:
            print_test("insertar()", False)
    except Exception as e:
        print_test("insertar()", False)
        print(f"   Error: {e}")

    # Probar obtener_lotes_para_venta con FIFO y LIFO
    try:
        fifo = lot.obtener_lotes_para_venta(producto_id, "FIFO")
        lifo = lot.obtener_lotes_para_venta(producto_id, "LIFO")
        print_test("obtener_lotes_para_venta(FIFO)", isinstance(fifo, list))
        print_test("obtener_lotes_para_venta(LIFO)", isinstance(lifo, list))
        # Opcional: verificar orden
        if len(fifo) > 1 and len(lifo) > 1:
            if fifo[0]['fecha_ingreso'] <= fifo[1]['fecha_ingreso']:
                print_test("orden FIFO correcto", True)
            else:
                print_test("orden FIFO correcto", False)
            if lifo[0]['fecha_ingreso'] >= lifo[1]['fecha_ingreso']:
                print_test("orden LIFO correcto", True)
            else:
                print_test("orden LIFO correcto", False)
    except Exception as e:
        print_test("obtener_lotes_para_venta()", False)
        print(f"   Error: {e}")

    lot.cerrar()
    prod.cerrar()
except Exception as e:
    print_test("Módulo Lotes", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 5. Módulo Ventas
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("💰 PRUEBAS DEL MÓDULO VENTAS")
print("="*60)

try:
    from modules.ventas import Ventas
    ventas = Ventas()

    # Simular una venta con items existentes (usar producto 1, cantidad 1, precio 500)
    items = [
        {'producto_id': 1, 'cantidad': 1, 'precio': 500}
    ]
    try:
        venta_id = ventas.registrar_venta(
            items=items,
            metodo_pago_id=1,  # asumimos que el método de pago 1 existe (efectivo)
            metodo_costeo="FIFO",
            cliente_id=None,
            vendedor_id=1
        )
        if venta_id:
            print_test("registrar_venta()", True)
            # Obtener detalle de la venta
            detalle = ventas.obtener_detalle_venta(venta_id)
            print_test("obtener_detalle_venta()", isinstance(detalle, list))
            # Obtener ventas del día
            ventas_dia = ventas.obtener_ventas_del_dia()
            print_test("obtener_ventas_del_dia()", isinstance(ventas_dia, list))
        else:
            print_test("registrar_venta()", False)
    except Exception as e:
        print_test("registrar_venta()", False)
        print(f"   Error: {e}")

    ventas.cerrar()
except Exception as e:
    print_test("Módulo Ventas", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 6. Módulo Reportes
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("📊 PRUEBAS DEL MÓDULO REPORTES")
print("="*60)

try:
    from modules.reportes import Reportes
    rep = Reportes()

    hoy = datetime.now().strftime('%Y-%m-%d')
    mes_inicio = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')

    # Ventas del día
    ventas_dia = rep.ventas_del_dia()
    print_test("ventas_del_dia()", ventas_dia is not None)

    # Ventas período
    ventas_periodo = rep.ventas_periodo(mes_inicio, hoy)
    print_test("ventas_periodo()", isinstance(ventas_periodo, list))

    # Productos más vendidos
    top = rep.productos_mas_vendidos(5)
    print_test("productos_mas_vendidos()", isinstance(top, list))

    # Productos por categoría
    prod_cat = rep.productos_por_categoria()
    print_test("productos_por_categoria()", isinstance(prod_cat, list))

    # Stock bajo
    stock_bajo = rep.productos_stock_bajo()
    print_test("productos_stock_bajo()", isinstance(stock_bajo, list))

    # Clientes frecuentes
    clientes_frec = rep.clientes_frecuentes(3)
    print_test("clientes_frecuentes()", isinstance(clientes_frec, list))

    # Resumen financiero
    resumen = rep.resumen_financiero(mes_inicio, hoy)
    print_test("resumen_financiero()", resumen is not None)

    # Método de pago preferido
    metodo_pref = rep.metodo_pago_preferido()
    print_test("metodo_pago_preferido()", isinstance(metodo_pref, list))

    rep.cerrar()
except Exception as e:
    print_test("Módulo Reportes", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 7. Intenciones (detector)
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("🎯 PRUEBAS DEL DETECTOR DE INTENCIONES")
print("="*60)

try:
    from ia.intenciones import detectar_intencion

    pruebas = [
        ("ventas de hoy", "consultar_ventas_dia"),
        ("producto más vendido", "consultar_producto_mas_vendido"),
        ("clientes frecuentes", "consultar_clientes_frecuentes"),
        ("stock bajo", "consultar_stock_bajo"),
        ("hola", "saludo"),
        ("gracias", "despedida"),
        ("qué productos tienes", "listar_productos"),
        ("cuánto cuesta el ron", "consultar_precio"),
        ("cual fue la ultima venta", "consultar_ultimas_ventas")
    ]
    for pregunta, esperada in pruebas:
        res = detectar_intencion(pregunta, modo="instantaneo")
        ok = (res['intencion'] == esperada)
        print_test(f"'{pregunta}' -> {esperada}", ok)

except Exception as e:
    print_test("Detector de intenciones", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# 8. Chatbot Integrado (respuestas rápidas)
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("🤖 PRUEBAS DEL CHATBOT (MODO INSTANTÁNEO)")
print("="*60)

try:
    from ia.chatbot_integrado import ChatbotIntegrado
    bot = ChatbotIntegrado()

    # Lista de preguntas que deben ser respondidas sin LLM
    preguntas = [
        "ventas de hoy",
        "producto más vendido",
        "clientes frecuentes",
        "stock bajo",
        "hola",
        "qué productos tienes",
        "precio del ron",
        "últimas ventas"
    ]
    for p in preguntas:
        try:
            resp = bot.preguntar(p, guardar_historial=False)
            if resp and len(resp) > 0:
                print_test(f"'{p}' (obtuvo respuesta)", True)
            else:
                print_test(f"'{p}' (obtuvo respuesta)", False)
        except Exception as e:
            print_test(f"'{p}' (obtuvo respuesta)", False)
            print(f"   Error: {e}")

    bot.detener()
except Exception as e:
    print_test("Chatbot Integrado", False)
    print(f"   Error: {e}")

# ----------------------------------------------------------------------
# Fin de las pruebas
# ----------------------------------------------------------------------
print("\n" + "="*60)
print("🏁 PRUEBAS UNITARIAS FINALIZADAS")
print("="*60)