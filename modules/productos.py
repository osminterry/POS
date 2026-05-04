# modules/productos.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class Productos:
    def __init__(self, db=None):
        """Inicializa el módulo de productos"""
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    def listar_todos(self, limite=50):
        """Lista todos los productos"""
        cursor = self.db.ejecutar("""
            SELECT id, codigo_barras, nombre, categoria, precio_venta, stock, stock_minimo
            FROM productos
            ORDER BY nombre
            LIMIT ?
        """, (limite,))
        return cursor.fetchall()

    def buscar_por_id(self, producto_id):
        """Busca un producto por su ID"""
        cursor = self.db.ejecutar("""
            SELECT id, codigo_barras, nombre, descripcion, categoria,
                   precio_compra, precio_venta, stock, stock_minimo, proveedor_id,
                   activo
            FROM productos
            WHERE id = ?
        """, (producto_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def buscar_por_codigo(self, codigo):
        cursor = self.db.ejecutar(
            "SELECT id, codigo_barras, nombre, precio_venta, stock FROM productos WHERE codigo_barras LIKE ?",
            (f'%{codigo}%',)
        )
        return cursor.fetchall() 

    def buscar_por_nombre(self, texto):
        """Busca productos que contengan el texto en el nombre"""
        cursor = self.db.ejecutar("""
            SELECT id, codigo_barras, nombre, categoria, precio_venta, stock
            FROM productos
            WHERE nombre LIKE ?
            ORDER BY nombre
            LIMIT 20
        """, (f'%{texto}%',))
        return cursor.fetchall()


    def actualizar_stock(self, producto_id, nuevo_stock):
        """Actualiza el stock de un producto (no permite negativos)"""
        if nuevo_stock < 0:
            print(f"❌ No se puede establecer stock negativo: {nuevo_stock}")
            return False
        
        self.db.ejecutar("""
            UPDATE productos
            SET stock = ?
            WHERE id = ?
        """, (nuevo_stock, producto_id))
        self.db.commit()
        return True

    def incrementar_stock(self, producto_id, cantidad):
        if cantidad < 0:
            print(f"❌ No se puede incrementar con cantidad negativa: {cantidad}")
            return False
        self.db.ejecutar("""
            UPDATE productos
            SET stock = stock + ?
            WHERE id = ?
        """, (cantidad, producto_id))
        self.db.commit()
        return True

    def productos_stock_bajo(self):
        """Lista productos con stock menor o igual al mínimo"""
        cursor = self.db.ejecutar("""
            SELECT id, nombre, stock, stock_minimo
            FROM productos
            WHERE stock <= stock_minimo
            ORDER BY stock
        """)
        return cursor.fetchall()

    def actualizar_precio(self, producto_id, nuevo_precio):
        """Actualiza el precio de venta de un producto"""
        self.db.ejecutar("""
            UPDATE productos
            SET precio_venta = ?
            WHERE id = ?
        """, (nuevo_precio, producto_id))
        self.db.commit()
        return True

    def crear_producto(self, codigo_barras, nombre, descripcion, categoria,
                       precio_compra, precio_venta, stock, stock_minimo, proveedor_id=None):
        """Crea un nuevo producto"""
        try:
            cursor = self.db.ejecutar("""
                INSERT INTO productos
                (codigo_barras, nombre, descripcion, categoria, precio_compra,
                 precio_venta, stock, stock_minimo, proveedor_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id
            """, (codigo_barras, nombre, descripcion, categoria, precio_compra,
                  precio_venta, stock, stock_minimo, proveedor_id))
            
            # Obtener el ID antes del commit
            nuevo_id = cursor.fetchone()[0]
            
            # Hacer commit DESPUÉS de obtener el ID
            self.db.commit()
            
            return nuevo_id
        except Exception as e:
            self.db.rollback()
            print(f"❌ Error creando producto: {e}")
            raise

    def eliminar_producto(self, producto_id):
        """Elimina un producto (si no tiene ventas asociadas)"""
        try:
            self.db.ejecutar("DELETE FROM productos WHERE id = ?", (producto_id,))
            self.db.commit()
            return True
        except Exception as e:
            print(f"❌ No se puede eliminar: {e}")
            return False

    def actualizar_producto(self, datos):
        """Actualiza un producto existente. datos debe contener las claves: id, nombre, codigo_barras, descripcion, categoria, precio_venta, stock_minimo, proveedor_id, activo."""
        cursor = self.db.ejecutar("""
            UPDATE productos
            SET nombre = ?, codigo_barras = ?, descripcion = ?, categoria = ?,
                precio_venta = ?, stock_minimo = ?, proveedor_id = ?, activo = ?
            WHERE id = ?
        """, (datos['nombre'], datos['codigo_barras'], datos['descripcion'],
              datos['categoria'], datos['precio_venta'], datos['stock_minimo'],
              datos['proveedor_id'], datos['activo'], datos['id']))
        if cursor.rowcount == 0:
            return False
        self.db.commit()
        return True
  

    def cerrar(self):
        """Cierra la conexión"""
        self.db.cerrar()


# =====================================================
# GESTIÓN DE LOTES (FIFO)
# =====================================================

    def listar_lotes(self, producto_id=None):
        """Lista todos los lotes, opcionalmente filtrados por producto"""
        if producto_id:
            cursor = self.db.ejecutar("""
                SELECT id, codigo_lote, fecha_ingreso, cantidad_inicial, 
                       cantidad_restante, precio_unitario, proveedor_id, fecha_vencimiento
                FROM lotes
                WHERE producto_id = ? AND cantidad_restante > 0
                ORDER BY fecha_ingreso ASC
            """, (producto_id,))
        else:
            cursor = self.db.ejecutar("""
                SELECT l.id, p.nombre as producto, l.codigo_lote, l.fecha_ingreso, 
                       l.cantidad_restante, l.precio_unitario
                FROM lotes l
                JOIN productos p ON l.producto_id = p.id
                WHERE l.cantidad_restante > 0
                ORDER BY l.fecha_ingreso ASC
            """)
        return cursor.fetchall()

    def agregar_lote(self, producto_id, cantidad, precio_unitario, 
                     codigo_lote=None, proveedor_id=None, fecha_vencimiento=None):
        """Agrega un nuevo lote de producto"""
        cursor = self.db.ejecutar("""
            INSERT INTO lotes 
            (producto_id, codigo_lote, fecha_ingreso, cantidad_inicial, 
             cantidad_restante, precio_unitario, proveedor_id, fecha_vencimiento)
            VALUES (?, ?, datetime('now', 'localtime'), ?, ?, ?, ?, ?)
            RETURNING id
        """, (producto_id, codigo_lote, cantidad, cantidad, precio_unitario, 
              proveedor_id, fecha_vencimiento))
        
        # Actualizar stock total del producto
        self.db.ejecutar("""
            UPDATE productos
            SET stock = stock + ?, precio_compra = ?
            WHERE id = ?
        """, (cantidad, precio_unitario, producto_id))
        
        self.db.commit()
        return cursor.fetchone()[0]

    def consumir_lote_fifo(self, producto_id, cantidad):
        """
        Consume unidades de un producto usando FIFO
        Retorna el costo total y los detalles de consumo por lote
        """
        # Obtener lotes disponibles ordenados por fecha (más antiguos primero)
        lotes = self.db.ejecutar("""
            SELECT id, cantidad_restante, precio_unitario
            FROM lotes
            WHERE producto_id = ? AND cantidad_restante > 0
            ORDER BY fecha_ingreso ASC
        """, (producto_id,)).fetchall()
        
        if not lotes:
            raise Exception(f"No hay stock disponible para producto {producto_id}")
        
        cantidad_por_consumir = cantidad
        costo_total = 0
        consumos = []
        
        for lote in lotes:
            if cantidad_por_consumir <= 0:
                break
                
            disponible = lote['cantidad_restante']
            tomar = min(cantidad_por_consumir, disponible)
            
            # Registrar consumo
            consumos.append({
                'lote_id': lote['id'],
                'cantidad': tomar,
                'precio_unitario': lote['precio_unitario'],
                'subtotal': tomar * lote['precio_unitario']
            })
            
            # Actualizar cantidad restante del lote
            nueva_cantidad = disponible - tomar
            self.db.ejecutar("""
                UPDATE lotes
                SET cantidad_restante = ?
                WHERE id = ?
            """, (nueva_cantidad, lote['id']))
            
            costo_total += tomar * lote['precio_unitario']
            cantidad_por_consumir -= tomar
        
        if cantidad_por_consumir > 0:
            raise Exception(f"Stock insuficiente. Faltan {cantidad_por_consumir} unidades")
        
        return {
            'costo_total': costo_total,
            'consumos': consumos
        }

    def valor_inventario_por_lotes(self):
        """Calcula el valor total del inventario usando costos por lote"""
        cursor = self.db.ejecutar("""
            SELECT 
                p.nombre,
                SUM(l.cantidad_restante) as stock,
                SUM(l.cantidad_restante * l.precio_unitario) as valor_costo,
                p.precio_venta,
                SUM(l.cantidad_restante * p.precio_venta) as valor_venta
            FROM lotes l
            JOIN productos p ON l.producto_id = p.id
            WHERE l.cantidad_restante > 0
            GROUP BY p.id, p.nombre, p.precio_venta
            ORDER BY p.nombre
        """)
        return cursor.fetchall()
    
    def actualizar_stock_minimo(self, producto_id, nuevo_minimo):
        """Actualiza el stock mínimo de un producto"""
        self.db.ejecutar("""
            UPDATE productos
            SET stock_minimo = ?
            WHERE id = ?
        """, (nuevo_minimo, producto_id))
        self.db.commit()
        return True



# =====================================================
# BLOQUE DE PRUEBA
# =====================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🧪 PRUEBA DE GESTIÓN DE LOTES")
    print("=" * 60)

    productos = Productos()

    # 1. Listar lotes actuales
    print("\n📦 LOTES DISPONIBLES:")
    lotes = productos.listar_lotes()
    for l in lotes:
        print(f"   • {l['producto']}: Lote {l['codigo_lote']} - {l['cantidad_restante']} uds a ${l['precio_unitario']}")

    # 2. Agregar un lote nuevo (simulado)
    print("\n➕ AGREGAR LOTE NUEVO (simulado):")
    # nuevo_lote = productos.agregar_lote(
    #     producto_id=1, 
    #     cantidad=50, 
    #     precio_unitario=320, 
    #     codigo_lote='LOTE004',
    #     proveedor_id=4
    # )
    # print(f"   Lote creado ID: {nuevo_lote}")
    print("   (comentado para no modificar datos)")

    # 3. Simular consumo FIFO
    print("\n🔄 SIMULAR CONSUMO FIFO (producto 1, 25 unidades):")
    try:
        consumo = productos.consumir_lote_fifo(1, 25)
        print(f"   Costo total: ${consumo['costo_total']}")
        print("   Detalle por lote:")
        for detalle in consumo['consumos']:
            print(f"      • Lote {detalle['lote_id']}: {detalle['cantidad']} uds x ${detalle['precio_unitario']} = ${detalle['subtotal']}")
    except Exception as e:
        print(f"   Error: {e}")

    # 4. Valor del inventario por lotes
    print("\n💰 VALOR DEL INVENTARIO (por lotes):")
    valor = productos.valor_inventario_por_lotes()
    for v in valor:
        print(f"   • {v['nombre']}: {v['stock']} uds | Costo: ${v['valor_costo']:.2f} | Venta: ${v['valor_venta']:.2f}")

    productos.cerrar()
    print("\n✅ Prueba completada")

# =====================================================
# GESTIÓN DE LOTES (FIFO)
# =====================================================

    def listar_lotes(self, producto_id=None):
        """Lista todos los lotes, opcionalmente filtrados por producto"""
        if producto_id:
            cursor = self.db.ejecutar("""
                SELECT id, codigo_lote, fecha_ingreso, cantidad_inicial, 
                       cantidad_restante, precio_unitario, proveedor_id, fecha_vencimiento
                FROM lotes
                WHERE producto_id = ? AND cantidad_restante > 0
                ORDER BY fecha_ingreso ASC
            """, (producto_id,))
        else:
            cursor = self.db.ejecutar("""
                SELECT l.id, p.nombre as producto, l.codigo_lote, l.fecha_ingreso, 
                       l.cantidad_restante, l.precio_unitario
                FROM lotes l
                JOIN productos p ON l.producto_id = p.id
                WHERE l.cantidad_restante > 0
                ORDER BY l.fecha_ingreso ASC
            """)
        return cursor.fetchall()

    def agregar_lote(self, producto_id, cantidad, precio_unitario, 
                     codigo_lote=None, proveedor_id=None, fecha_vencimiento=None):
        """Agrega un nuevo lote de producto"""
        cursor = self.db.ejecutar("""
            INSERT INTO lotes 
            (producto_id, codigo_lote, fecha_ingreso, cantidad_inicial, 
             cantidad_restante, precio_unitario, proveedor_id, fecha_vencimiento)
            VALUES (?, ?, datetime('now', 'localtime'), ?, ?, ?, ?, ?)
            RETURNING id
        """, (producto_id, codigo_lote, cantidad, cantidad, precio_unitario, 
              proveedor_id, fecha_vencimiento))
        
        # Actualizar stock total del producto
        self.db.ejecutar("""
            UPDATE productos
            SET stock = stock + ?, precio_compra = ?
            WHERE id = ?
        """, (cantidad, precio_unitario, producto_id))
        
        self.db.commit()
        return cursor.fetchone()[0]

    def consumir_lote_fifo(self, producto_id, cantidad):
        """
        Consume unidades de un producto usando FIFO
        Retorna el costo total y los detalles de consumo por lote
        """
        # Obtener lotes disponibles ordenados por fecha (más antiguos primero)
        lotes = self.db.ejecutar("""
            SELECT id, cantidad_restante, precio_unitario
            FROM lotes
            WHERE producto_id = ? AND cantidad_restante > 0
            ORDER BY fecha_ingreso ASC
        """, (producto_id,)).fetchall()
        
        if not lotes:
            raise Exception(f"No hay stock disponible para producto {producto_id}")
        
        cantidad_por_consumir = cantidad
        costo_total = 0
        consumos = []
        
        for lote in lotes:
            if cantidad_por_consumir <= 0:
                break
                
            disponible = lote['cantidad_restante']
            tomar = min(cantidad_por_consumir, disponible)
            
            # Registrar consumo
            consumos.append({
                'lote_id': lote['id'],
                'cantidad': tomar,
                'precio_unitario': lote['precio_unitario'],
                'subtotal': tomar * lote['precio_unitario']
            })
            
            # Actualizar cantidad restante del lote
            nueva_cantidad = disponible - tomar
            self.db.ejecutar("""
                UPDATE lotes
                SET cantidad_restante = ?
                WHERE id = ?
            """, (nueva_cantidad, lote['id']))
            
            costo_total += tomar * lote['precio_unitario']
            cantidad_por_consumir -= tomar
        
        if cantidad_por_consumir > 0:
            raise Exception(f"Stock insuficiente. Faltan {cantidad_por_consumir} unidades")
        
        return {
            'costo_total': costo_total,
            'consumos': consumos
        }

    def registrar_venta_con_lotes(self, items, metodo_pago, cliente_id=None, vendedor_id=1):
        """
        Registra una venta usando FIFO para calcular costos
        Similar a ventas.registrar_venta pero con manejo de lotes
        """
        try:
            # Calcular total de venta
            total_venta = sum(item['cantidad'] * item['precio'] for item in items)
            
            # Insertar cabecera de venta
            cursor = self.db.ejecutar("""
                INSERT INTO ventas (fecha, total, metodo_pago, cliente_id, vendedor_id)
                VALUES (datetime('now', 'localtime'), ?, ?, ?, ?)
                RETURNING id
            """, (total_venta, metodo_pago, cliente_id, vendedor_id))
            
            venta_id = cursor.fetchone()[0]
            
            # Procesar cada item
            for item in items:
                producto_id = item['producto_id']
                cantidad = item['cantidad']
                precio_venta = item['precio']
                
                # Consumir usando FIFO
                consumo = self.consumir_lote_fifo(producto_id, cantidad)
                
                # Insertar detalle de venta
                self.db.ejecutar("""
                    INSERT INTO detalle_ventas 
                    (venta_id, producto_id, cantidad, precio_unitario, subtotal, metodo_costeo_usado)
                    VALUES (?, ?, ?, ?, ?, 'FIFO')
                """, (venta_id, producto_id, cantidad, precio_venta, 
                      cantidad * precio_venta))
                
                # Registrar consumo de lotes
                for detalle in consumo['consumos']:
                    self.db.ejecutar("""
                        INSERT INTO detalle_lotes_ventas
                        (detalle_venta_id, lote_id, cantidad, precio_unitario)
                        VALUES (?, ?, ?, ?)
                    """, (venta_id, detalle['lote_id'], detalle['cantidad'], 
                          detalle['precio_unitario']))
            
            self.db.commit()
            print(f"✅ Venta FIFO #{venta_id} registrada - Total: ${total_venta}")
            return venta_id
            
        except Exception as e:
            self.db.rollback()
            print(f"❌ Error en venta FIFO: {e}")
            return None

    def valor_inventario_por_lotes(self):
        """Calcula el valor total del inventario usando costos por lote"""
        cursor = self.db.ejecutar("""
            SELECT 
                p.nombre,
                SUM(l.cantidad_restante) as stock,
                SUM(l.cantidad_restante * l.precio_unitario) as valor_costo,
                p.precio_venta,
                SUM(l.cantidad_restante * p.precio_venta) as valor_venta
            FROM lotes l
            JOIN productos p ON l.producto_id = p.id
            WHERE l.cantidad_restante > 0
            GROUP BY p.id, p.nombre, p.precio_venta
            ORDER BY p.nombre
        """)
        return cursor.fetchall()

# =====================================================
# CLASE PROVEEDORES
# =====================================================

class Proveedores:
    def __init__(self, db=None):
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    def obtener_todos_activos(self):
        cursor = self.db.ejecutar("SELECT id, nombre FROM proveedores WHERE activo = 1 ORDER BY nombre")
        return [dict(row) for row in cursor.fetchall()]

    def obtener_id_proveedor_generico(self):
        cursor = self.db.ejecutar("SELECT id FROM proveedores WHERE nombre = 'Proveedor general' AND activo = 1")
        row = cursor.fetchone()
        return row['id'] if row else None

    def cerrar(self):
        self.db.cerrar()
        
        
        