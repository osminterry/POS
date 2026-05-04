# modules/ventas.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class Ventas:
    def __init__(self, db=None):
        """Inicializa el módulo de ventas"""
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    def registrar_venta(self, items, metodo_pago_id, metodo_costeo, cliente_id=None, vendedor_id=1):
        """
        Registra una nueva venta usando el método de costeo especificado.
        """
        try:
            # Calcular total
            total = sum(item['cantidad'] * item['precio'] for item in items)
            
            # Insertar cabecera de venta
            cursor = self.db.ejecutar("""
                INSERT INTO ventas (fecha, total, metodo_pago_id, cliente_id, vendedor_id)
                VALUES (datetime('now', 'localtime'), ?, ?, ?, ?)
                RETURNING id
            """, (total, metodo_pago_id, cliente_id, vendedor_id))
            
            venta_id = cursor.fetchone()[0]
            
            # Instanciar módulo de lotes
            from modules.lotes import Lotes
            lotes_model = Lotes(self.db)
            
            # Insertar detalles y descontar stock por lotes
            for item in items:
                print(f"DEBUG registrar_venta: producto {item['producto_id']}, cantidad {item['cantidad']}, precio {item['precio']}")

                # Insertar detalle de venta
                cursor_detalle = self.db.ejecutar("""
                    INSERT INTO detalle_ventas 
                    (venta_id, producto_id, cantidad, precio_unitario, subtotal, metodo_costeo_usado)
                    VALUES (?, ?, ?, ?, ?, ?)
                    RETURNING id
                """, (venta_id, item['producto_id'], item['cantidad'], 
                      item['precio'], item['cantidad'] * item['precio'], metodo_costeo))
                
                detalle_id = cursor_detalle.fetchone()[0]
                
                # Obtener lotes disponibles ordenados según método
                lotes_disponibles = lotes_model.obtener_lotes_para_venta(item['producto_id'], metodo_costeo)
                print(f"DEBUG: Lotes disponibles para producto {item['producto_id']}:")
                for l in lotes_disponibles:
                    print(f"   ID {l['id']}: restante={l['cantidad_restante']}, precio={l['precio_unitario']}, fecha={l['fecha_ingreso']}")

                cantidad_por_vender = item['cantidad']
                print(f"DEBUG: Cantidad a vender: {cantidad_por_vender}")
                
                # Si es PROMEDIO, calcular precio promedio una vez
                precio_promedio = None
                if metodo_costeo == 'PROMEDIO':
                    precio_promedio = lotes_model.calcular_precio_promedio(item['producto_id'])
                    print(f"DEBUG: Precio promedio calculado: {precio_promedio}")
                
                for lote in lotes_disponibles:
                    if cantidad_por_vender <= 0:
                        break
                    
                    # Cantidad a tomar de este lote
                    tomar = min(lote['cantidad_restante'], cantidad_por_vender)
                    print(f"DEBUG: Tomando {tomar} del lote {lote['id']} (restante {lote['cantidad_restante']})")
                    
                    # Descontar del lote y registrar en detalle_lotes_ventas
                    lotes_model.descontar_lote(lote['id'], tomar, detalle_id, precio_promedio)
                    
                    cantidad_por_vender -= tomar
                
                if cantidad_por_vender > 0:
                    raise Exception(f"Stock insuficiente para producto {item['producto_id']}")
            
            self.db.commit()
            print(f"✅ Venta #{venta_id} registrada - Total: ${total} (método: {metodo_costeo})")
            
            # Actualizar puntos del cliente si corresponde
            if cliente_id is not None:
                try:
                    puntos_ganados = int(total // 1000)
                    if puntos_ganados > 0:
                        from modules.clientes import Clientes
                        clientes_model = Clientes()
                        clientes_model.db.ejecutar("""
                            UPDATE clientes SET puntos = puntos + ? WHERE id = ?
                        """, (puntos_ganados, cliente_id))
                        clientes_model.db.commit()
                        clientes_model.cerrar()
                        print(f"✅ {puntos_ganados} puntos acumulados para cliente {cliente_id}")
                except Exception as e:
                    print(f"⚠️ No se pudieron actualizar los puntos del cliente: {e}")
            
            return venta_id
            
        except Exception as e:
            self.db.rollback()
            print(f"❌ Error en venta: {e}")
            import traceback
            traceback.print_exc()
            return None

    def obtener_ventas_del_dia(self):
        """Retorna las ventas del día actual con nombre del método de pago"""
        cursor = self.db.ejecutar("""
            SELECT v.id, v.fecha, v.total, mp.nombre as metodo_pago,
                   (SELECT nombre FROM clientes WHERE id = v.cliente_id) as cliente
            FROM ventas v
            LEFT JOIN metodos_pago mp ON v.metodo_pago_id = mp.id
            WHERE date(v.fecha) = date('now', 'localtime')
            ORDER BY v.fecha DESC
        """)
        return cursor.fetchall()

    def obtener_detalle_venta(self, venta_id):
        """Retorna los productos de una venta específica"""
        cursor = self.db.ejecutar("""
            SELECT p.nombre, dv.cantidad, dv.precio_unitario, dv.subtotal
            FROM detalle_ventas dv
            JOIN productos p ON dv.producto_id = p.id
            WHERE dv.venta_id = ?
        """, (venta_id,))
        return cursor.fetchall()

    def cerrar(self):
        """Cierra la conexión a la base de datos"""
        self.db.cerrar()


# =====================================================
# BLOQUE DE PRUEBA - Se ejecuta solo si llamamos este archivo directamente
# =====================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🧪 PRUEBA DEL MÓDULO DE VENTAS")
    print("=" * 60)
    
    # Crear instancia
    ventas = Ventas()
    
    # Mostrar productos disponibles para probar
    cursor = ventas.db.ejecutar("SELECT id, nombre, precio_venta, stock FROM productos LIMIT 5")
    print("\n📦 Productos disponibles para prueba:")
    for p in cursor:
        print(f"   ID {p['id']}: {p['nombre']} - ${p['precio_venta']} (stock: {p['stock']})")
    
    # Ejemplo de venta de prueba (usando IDs reales)
    print("\n🛒 Simulando venta de prueba...")
    items_prueba = [
        {'producto_id': 1, 'cantidad': 2, 'precio': 500},  # Ron 3 años
        {'producto_id': 3, 'cantidad': 3, 'precio': 150},  # Cerveza
    ]
    
    # Suponiendo que el id de 'efectivo' es 1
    venta_id = ventas.registrar_venta(items_prueba, 1, 'PROMEDIO', cliente_id=1, vendedor_id=1)
    
    if venta_id:
        print(f"\n📋 Detalle de la venta #{venta_id}:")
        detalles = ventas.obtener_detalle_venta(venta_id)
        for d in detalles:
            print(f"   • {d['nombre']}: {d['cantidad']} x ${d['precio_unitario']} = ${d['subtotal']}")
    
    print("\n📊 Ventas del día:")
    ventas_dia = ventas.obtener_ventas_del_dia()
    for v in ventas_dia:
        print(f"   • Venta #{v['id']}: ${v['total']} - {v['metodo_pago']} - {v['cliente'] or 'Mostrador'}")
    
    ventas.cerrar()
    print("\n✅ Prueba completada")