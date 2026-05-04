# test_integracion.py (versión final)
import sys
import os
import time
from typing import Dict, List

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.conexion import Database
from modules.productos import Productos
from modules.lotes import Lotes
from modules.ventas import Ventas
from modules.clientes import Clientes

# ============================================================================
# Configuración
# ============================================================================
NOMBRE_PRODUCTO_BASE = "Producto Integración "
CODIGO_BARRAS_BASE = "INT9999"
CLIENTE_TEST_NOMBRE = "Cliente Test Integración"
CLIENTE_TEST_TELEFONO = "999888777"
METODO_PAGO_ID = 1  # Asumimos que existe efectivo con id 1

# ============================================================================
# Funciones auxiliares
# ============================================================================
def obtener_metodo_pago_id():
    db = Database()
    db.conectar()
    cursor = db.ejecutar("SELECT id FROM metodos_pago WHERE activo = 1 LIMIT 1")
    row = cursor.fetchone()
    db.cerrar()
    return row['id'] if row else None

# ============================================================================
# Pruebas independientes
# ============================================================================
def test_crear_producto_con_lote():
    print("\n🔧 Creando producto con lote...")
    prod = Productos()
    lot = Lotes()

    nombre = NOMBRE_PRODUCTO_BASE + "BASE_" + str(int(time.time()))
    codigo = CODIGO_BARRAS_BASE + "BASE" + str(int(time.time()))[-4:]

    prod_id = prod.crear_producto(
        codigo_barras=codigo,
        nombre=nombre,
        descripcion="Prueba integración",
        categoria="Prueba",
        precio_compra=100,
        precio_venta=200,
        stock=0,
        stock_minimo=5,
        proveedor_id=None
    )
    if not prod_id:
        raise Exception("No se pudo crear producto")

    lote_id = lot.insertar(
        producto_id=prod_id,
        cantidad_inicial=50,
        precio_unitario=120,
        codigo_lote="INT_LOTE1",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )
    if not lote_id:
        raise Exception("No se pudo crear lote")

    producto = prod.buscar_por_id(prod_id)
    if producto['stock'] != 50:
        raise Exception(f"Stock incorrecto: {producto['stock']} (esperado 50)")

    print("✅ Producto y lote creados correctamente")
    return prod_id, lote_id, None  # No hay venta

def test_venta_fifo():
    print("\n📦 Probando venta FIFO...")
    prod = Productos()
    nombre = NOMBRE_PRODUCTO_BASE + "FIFO_" + str(int(time.time()))
    codigo = CODIGO_BARRAS_BASE + "FIFO" + str(int(time.time()))[-4:]
    prod_id = prod.crear_producto(
        codigo_barras=codigo,
        nombre=nombre,
        descripcion="Prueba FIFO",
        categoria="Prueba",
        precio_compra=100,
        precio_venta=200,
        stock=0,
        stock_minimo=5,
        proveedor_id=None
    )
    if not prod_id:
        raise Exception("No se pudo crear producto para FIFO")

    db = Database()
    db.conectar()
    db.ejecutar("INSERT OR REPLACE INTO preferencias (clave, valor) VALUES ('metodo_costeo', 'FIFO')")
    db.commit()
    db.cerrar()

    lot = Lotes()
    lote_antiguo = lot.insertar(
        producto_id=prod_id,
        cantidad_inicial=30,
        precio_unitario=110,
        codigo_lote="FIFO_ANT",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )
    time.sleep(1)
    lote_nuevo = lot.insertar(
        producto_id=prod_id,
        cantidad_inicial=20,
        precio_unitario=130,
        codigo_lote="FIFO_NEW",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )

    items = [{'producto_id': prod_id, 'cantidad': 25, 'precio': 200}]
    ventas = Ventas()
    venta_id = ventas.registrar_venta(items, METODO_PAGO_ID, 'FIFO', cliente_id=None, vendedor_id=1)
    if not venta_id:
        raise Exception("Error al registrar venta FIFO")

    lote_ant = lot.obtener_por_id(lote_antiguo)
    lote_nue = lot.obtener_por_id(lote_nuevo)
    if lote_ant['cantidad_restante'] != 5:
        raise Exception(f"FIFO: Lote antiguo restante {lote_ant['cantidad_restante']} (esperado 5)")
    if lote_nue['cantidad_restante'] != 20:
        raise Exception(f"FIFO: Lote nuevo restante {lote_nue['cantidad_restante']} (esperado 20)")

    print("✅ Venta FIFO correcta")
    return prod_id, [lote_antiguo, lote_nuevo], venta_id

def test_venta_lifo():
    print("\n📦 Probando venta LIFO...")
    prod = Productos()
    nombre = NOMBRE_PRODUCTO_BASE + "LIFO_" + str(int(time.time()))
    codigo = CODIGO_BARRAS_BASE + "LIFO" + str(int(time.time()))[-4:]
    prod_id = prod.crear_producto(
        codigo_barras=codigo,
        nombre=nombre,
        descripcion="Prueba LIFO",
        categoria="Prueba",
        precio_compra=100,
        precio_venta=200,
        stock=0,
        stock_minimo=5,
        proveedor_id=None
    )
    if not prod_id:
        raise Exception("No se pudo crear producto para LIFO")

    db = Database()
    db.conectar()
    db.ejecutar("INSERT OR REPLACE INTO preferencias (clave, valor) VALUES ('metodo_costeo', 'LIFO')")
    db.commit()
    db.cerrar()

    lot = Lotes()
    lote_antiguo = lot.insertar(
        producto_id=prod_id,
        cantidad_inicial=30,
        precio_unitario=110,
        codigo_lote="LIFO_ANT",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )
    time.sleep(1)
    lote_nuevo = lot.insertar(
        producto_id=prod_id,
        cantidad_inicial=20,
        precio_unitario=130,
        codigo_lote="LIFO_NEW",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )

    items = [{'producto_id': prod_id, 'cantidad': 25, 'precio': 200}]
    ventas = Ventas()
    venta_id = ventas.registrar_venta(items, METODO_PAGO_ID, 'LIFO', cliente_id=None, vendedor_id=1)
    if not venta_id:
        raise Exception("Error al registrar venta LIFO")

    lote_ant = lot.obtener_por_id(lote_antiguo)
    lote_nue = lot.obtener_por_id(lote_nuevo)
    if lote_nue['cantidad_restante'] != 0:
        raise Exception(f"LIFO: Lote nuevo restante {lote_nue['cantidad_restante']} (esperado 0)")
    if lote_ant['cantidad_restante'] != 25:
        raise Exception(f"LIFO: Lote antiguo restante {lote_ant['cantidad_restante']} (esperado 25)")

    print("✅ Venta LIFO correcta")
    return prod_id, [lote_antiguo, lote_nuevo], venta_id

def test_venta_promedio():
    print("\n📦 Probando venta Promedio ponderado...")
    db = Database()
    db.conectar()
    db.ejecutar("INSERT OR REPLACE INTO preferencias (clave, valor) VALUES ('metodo_costeo', 'PROMEDIO')")
    db.commit()
    db.cerrar()

    prod = Productos()
    nombre = NOMBRE_PRODUCTO_BASE + "PROM_" + str(int(time.time()))
    codigo = CODIGO_BARRAS_BASE + "PROM" + str(int(time.time()))[-4:]
    prod_id_prom = prod.crear_producto(
        codigo_barras=codigo,
        nombre=nombre,
        descripcion="Prueba promedio",
        categoria="Prueba",
        precio_compra=100,
        precio_venta=200,
        stock=0,
        stock_minimo=5,
        proveedor_id=None
    )
    if not prod_id_prom:
        raise Exception("No se pudo crear producto para promedio")

    lot = Lotes()
    lote1 = lot.insertar(
        producto_id=prod_id_prom,
        cantidad_inicial=100,
        precio_unitario=100,
        codigo_lote="PROM_LOTE1",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )
    lote2 = lot.insertar(
        producto_id=prod_id_prom,
        cantidad_inicial=50,
        precio_unitario=120,
        codigo_lote="PROM_LOTE2",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )

    
    items = [{'producto_id': prod_id_prom, 'cantidad': 30, 'precio': 200}]
    ventas = Ventas()
    venta_id = ventas.registrar_venta(items, METODO_PAGO_ID, 'PROMEDIO', cliente_id=None, vendedor_id=1)
    if not venta_id:
        raise Exception("Error al registrar venta PROMEDIO")

    lote1_info = lot.obtener_por_id(lote1)
    lote2_info = lot.obtener_por_id(lote2)
    if lote1_info['cantidad_restante'] != 70:
        raise Exception(f"Lote1 restante {lote1_info['cantidad_restante']} (esperado 70)")
    if lote2_info['cantidad_restante'] != 50:
        raise Exception(f"Lote2 restante {lote2_info['cantidad_restante']} (esperado 50)")

    print("✅ Venta PROMEDIO correcta")
    return prod_id_prom, [lote1, lote2], venta_id

def test_puntos_cliente():
    print("\n💰 Probando acumulación de puntos...")
    cli = Clientes()
    nombre = CLIENTE_TEST_NOMBRE + " " + str(int(time.time()))
    cliente_id = cli.crear_cliente(
        nombre=nombre,
        apellidos="Test",
        telefono=CLIENTE_TEST_TELEFONO,
        email="test@integracion.com",
        direccion="Calle Test"
    )
    if not cliente_id:
        raise Exception("No se pudo crear cliente de prueba")

    prod = Productos()
    nombre_prod = NOMBRE_PRODUCTO_BASE + "PUNTOS_" + str(int(time.time()))
    codigo = CODIGO_BARRAS_BASE + "PTS" + str(int(time.time()))[-4:]
    prod_id = prod.crear_producto(
        codigo_barras=codigo,
        nombre=nombre_prod,
        descripcion="Prueba puntos",
        categoria="Prueba",
        precio_compra=50,
        precio_venta=200,
        stock=0,
        stock_minimo=5,
        proveedor_id=None
    )
    if not prod_id:
        raise Exception("No se pudo crear producto para puntos")

    lot = Lotes()
    lote_id = lot.insertar(
        producto_id=prod_id,
        cantidad_inicial=100,
        precio_unitario=80,
        codigo_lote="PTS_LOTE",
        proveedor_id=None,
        fecha_vencimiento=None,
        activo=1
    )
    if not lote_id:
        raise Exception("No se pudo crear lote para puntos")

    items = [{'producto_id': prod_id, 'cantidad': 6, 'precio': 200}]
    ventas = Ventas()
    venta_id = ventas.registrar_venta(items, METODO_PAGO_ID, 'FIFO', cliente_id=cliente_id, vendedor_id=1)
    if not venta_id:
        raise Exception("Error al registrar venta para puntos")

    cliente = cli.buscar_por_id(cliente_id)
    if not cliente:
        raise Exception("Cliente no encontrado después de la venta")
    puntos_esperados = 1
    if cliente['puntos'] != puntos_esperados:
        raise Exception(f"Puntos incorrectos: {cliente['puntos']} (esperado {puntos_esperados})")

    print("✅ Acumulación de puntos correcta")
    return cliente_id, prod_id, lote_id, venta_id

def cleanup(ids):
    print("\n🧹 Limpiando datos temporales...")
    venta_ids = ids.get('ventas', [])
    lote_ids = ids.get('lotes', [])
    prod_ids = ids.get('productos', [])
    cliente_ids = ids.get('clientes', [])

    # 1. Eliminar ventas (ON DELETE CASCADE eliminará detalles)
    for vid in venta_ids:
        try:
            db = Database()
            db.conectar()
            db.ejecutar("DELETE FROM ventas WHERE id = ?", (vid,))
            db.commit()
            db.cerrar()
        except Exception as e:
            print(f"   Error eliminando venta {vid}: {e}")

    # 2. Eliminar lotes
    for lid in lote_ids:
        try:
            db = Database()
            db.conectar()
            db.ejecutar("DELETE FROM lotes WHERE id = ?", (lid,))
            db.commit()
            db.cerrar()
        except Exception as e:
            print(f"   Error eliminando lote {lid}: {e}")

    # 3. Eliminar productos
    prod = Productos()
    for pid in prod_ids:
        try:
            prod.eliminar_producto(pid)
        except Exception as e:
            print(f"   Error eliminando producto {pid}: {e}")

    # 4. Eliminar clientes
    cli = Clientes()
    for cid in cliente_ids:
        try:
            cli.eliminar_cliente(cid)
        except Exception as e:
            print(f"   Error eliminando cliente {cid}: {e}")

    print("✅ Limpieza completada")

def main():
    print("="*60)
    print("🧪 INICIANDO PRUEBAS DE INTEGRACIÓN")
    print("="*60)

    global METODO_PAGO_ID
    METODO_PAGO_ID = obtener_metodo_pago_id()
    if not METODO_PAGO_ID:
        print("❌ No hay métodos de pago configurados. Cree al menos uno.")
        return

    ids_registrados: Dict[str, List[int]] = {
        'productos': [], 'lotes': [], 'clientes': [], 'ventas': []
    }

    try:
        # Prueba 1
        prod_id, lote_id, _ = test_crear_producto_con_lote()
        ids_registrados['productos'].append(prod_id)
        ids_registrados['lotes'].append(lote_id)

        # Prueba 2: FIFO
        prod_fifo, lotes_fifo, venta_fifo = test_venta_fifo()
        ids_registrados['productos'].append(prod_fifo)
        ids_registrados['lotes'].extend(lotes_fifo)
        ids_registrados['ventas'].append(venta_fifo)

        # Prueba 3: LIFO
        prod_lifo, lotes_lifo, venta_lifo = test_venta_lifo()
        ids_registrados['productos'].append(prod_lifo)
        ids_registrados['lotes'].extend(lotes_lifo)
        ids_registrados['ventas'].append(venta_lifo)

        # Prueba 4: Promedio
        prod_prom, lotes_prom, venta_prom = test_venta_promedio()
        ids_registrados['productos'].append(prod_prom)
        ids_registrados['lotes'].extend(lotes_prom)
        ids_registrados['ventas'].append(venta_prom)

        # Prueba 5: Puntos
        cliente_id, prod_pts, lote_pts, venta_pts = test_puntos_cliente()
        ids_registrados['clientes'].append(cliente_id)
        ids_registrados['productos'].append(prod_pts)
        ids_registrados['lotes'].append(lote_pts)
        ids_registrados['ventas'].append(venta_pts)

    except Exception as e:
        print(f"\n❌ Prueba fallida: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cleanup(ids_registrados)

    print("\n" + "="*60)
    print("🏁 PRUEBAS DE INTEGRACIÓN FINALIZADAS")
    print("="*60)

if __name__ == "__main__":
    main()