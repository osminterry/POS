# modules/lotes.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class Lotes:
    def __init__(self, db=None):
        """Inicializa el módulo de lotes. Si no se pasa db, crea una conexión nueva."""
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    # =====================================================
    # MÉTODOS PARA LISTAR CON INFORMACIÓN COMBINADA
    # =====================================================

    def listar_todos(self):
        """
        Retorna todos los lotes con información de producto y proveedor.
        """
        cursor = self.db.ejecutar("""
            SELECT 
                l.id,
                l.producto_id,
                p.nombre as producto_nombre,
                p.codigo_barras,
                l.codigo_lote,
                l.fecha_ingreso,
                l.cantidad_inicial,
                l.cantidad_restante,
                l.precio_unitario,
                l.proveedor_id,
                prov.nombre as proveedor_nombre,
                l.fecha_vencimiento,
                l.activo
            FROM lotes l
            JOIN productos p ON l.producto_id = p.id
            LEFT JOIN proveedores prov ON l.proveedor_id = prov.id
            ORDER BY l.fecha_ingreso DESC, l.id DESC
        """)
        return [dict(row) for row in cursor.fetchall()]

    def listar_activos(self):
        """Retorna solo lotes activos y con cantidad restante > 0."""
        cursor = self.db.ejecutar("""
            SELECT 
                l.id,
                l.producto_id,
                p.nombre as producto_nombre,
                p.codigo_barras,
                l.codigo_lote,
                l.fecha_ingreso,
                l.cantidad_restante,
                l.precio_unitario,
                prov.nombre as proveedor_nombre,
                l.fecha_vencimiento
            FROM lotes l
            JOIN productos p ON l.producto_id = p.id
            LEFT JOIN proveedores prov ON l.proveedor_id = prov.id
            WHERE l.activo = 1 AND l.cantidad_restante > 0
            ORDER BY l.fecha_ingreso
        """)
        return [dict(row) for row in cursor.fetchall()]

    # =====================================================
    # CRUD BÁSICO
    # =====================================================

    def obtener_por_id(self, lote_id):
        cursor = self.db.ejecutar("""
            SELECT 
                l.*,
                p.nombre as producto_nombre,
                prov.nombre as proveedor_nombre
            FROM lotes l
            JOIN productos p ON l.producto_id = p.id
            LEFT JOIN proveedores prov ON l.proveedor_id = prov.id
            WHERE l.id = ?
        """, (lote_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def insertar(self, producto_id, cantidad_inicial, precio_unitario, 
                 codigo_lote=None, proveedor_id=None, fecha_vencimiento=None, activo=1):
        try:
            cursor = self.db.ejecutar("""
                INSERT INTO lotes 
                    (producto_id, codigo_lote, cantidad_inicial, cantidad_restante, 
                     precio_unitario, proveedor_id, fecha_vencimiento, activo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id
            """, (producto_id, codigo_lote, cantidad_inicial, cantidad_inicial,
                  precio_unitario, proveedor_id, fecha_vencimiento, activo))
            lote_id = cursor.fetchone()[0]

            # Actualizar stock del producto
            self.db.ejecutar("""
                UPDATE productos SET stock = stock + ? WHERE id = ?
            """, (cantidad_inicial, producto_id))

            self.db.commit()
            return lote_id
        except Exception as e:
            self.db.rollback()
            print(f"Error insertando lote: {e}")
            return None

    def actualizar(self, lote_id, producto_id, cantidad_inicial, precio_unitario,
                   codigo_lote=None, proveedor_id=None, fecha_vencimiento=None, activo=1):
        """Actualiza un lote existente. NOTA: cantidad_restante no se modifica aquí."""
        self.db.ejecutar("""
            UPDATE lotes SET
                producto_id = ?,
                codigo_lote = ?,
                cantidad_inicial = ?,
                precio_unitario = ?,
                proveedor_id = ?,
                fecha_vencimiento = ?,
                activo = ?
            WHERE id = ?
        """, (producto_id, codigo_lote, cantidad_inicial, precio_unitario,
              proveedor_id, fecha_vencimiento, activo, lote_id))
        self.db.commit()

    def eliminar(self, lote_id):
        """Elimina físicamente un lote (solo si no tiene ventas asociadas)."""
        # Primero verificar si tiene ventas
        cursor = self.db.ejecutar(
            "SELECT COUNT(*) as count FROM detalle_lotes_ventas WHERE lote_id = ?",
            (lote_id,)
        )
        row = cursor.fetchone()
        if row and row['count'] > 0:
            raise Exception("No se puede eliminar un lote con ventas asociadas.")
        self.db.ejecutar("DELETE FROM lotes WHERE id = ?", (lote_id,))
        self.db.commit()

    # =====================================================
    # MÉTODOS PARA COMBOS (productos y proveedores)
    # =====================================================

    def obtener_productos_para_combo(self):
        """Retorna lista de (id, nombre) de productos activos."""
        cursor = self.db.ejecutar(
            "SELECT id, nombre FROM productos WHERE activo = 1 ORDER BY nombre"
        )
        return [(row['id'], row['nombre']) for row in cursor.fetchall()]

    def obtener_proveedores_para_combo(self):
        """Retorna lista de (id, nombre) de proveedores activos."""
        cursor = self.db.ejecutar(
            "SELECT id, nombre FROM proveedores WHERE activo = 1 ORDER BY nombre"
        )
        return [(row['id'], row['nombre']) for row in cursor.fetchall()]

    # =====================================================
    # MÉTODOS PARA LA LÓGICA DE VENTAS (ya existentes)
    # =====================================================

    def obtener_lotes_para_venta(self, producto_id, metodo):
        """
        Retorna una lista de lotes disponibles (con cantidad>0) para un producto,
        ordenados según el método de costeo.
        """
        # Definir orden según método
        if metodo == 'FIFO':
            orden = "ASC"
        elif metodo == 'LIFO':
            orden = "DESC"
        else:  # PROMEDIO
            orden = "ASC"
        
        consulta = f"""
            SELECT id, cantidad_restante, precio_unitario, fecha_ingreso
            FROM lotes
            WHERE producto_id = ? AND cantidad_restante > 0
            ORDER BY fecha_ingreso {orden}
        """
        cursor = self.db.ejecutar(consulta, (producto_id,))
        filas = cursor.fetchall()
        print(f"DEBUG obtener_lotes_para_venta: producto={producto_id}, metodo={metodo}, orden={orden}")
        print(f"DEBUG: lotes encontrados: {len(filas)}")
        for l in filas:
            print(f"   Lote {l['id']}: cant={l['cantidad_restante']}, precio={l['precio_unitario']}, fecha={l['fecha_ingreso']}")
        return [dict(fila) for fila in filas] if filas else []

    def calcular_precio_promedio(self, producto_id):
        """
        Calcula el precio promedio ponderado de los lotes disponibles de un producto.
        Retorna el promedio o 0 si no hay stock.
        """
        cursor = self.db.ejecutar("""
            SELECT SUM(cantidad_restante * precio_unitario) as costo_total,
                   SUM(cantidad_restante) as cantidad_total
            FROM lotes
            WHERE producto_id = ? AND cantidad_restante > 0
        """, (producto_id,))
        row = cursor.fetchone()
        if row and row['cantidad_total'] and row['cantidad_total'] > 0:
            return row['costo_total'] / row['cantidad_total']
        return 0

    def descontar_lote(self, lote_id, cantidad, detalle_venta_id=None, precio_opcional=None):
        """
        Descuenta una cantidad de un lote y opcionalmente registra el detalle.
        """
        # Verificar stock actual
        cursor = self.db.ejecutar(
            "SELECT cantidad_restante, precio_unitario FROM lotes WHERE id = ?",
            (lote_id,)
        )
        row = cursor.fetchone()
        if not row:
            return False
        if row['cantidad_restante'] < cantidad:
            return False

        print(f"DEBUG descontar_lote: lote {lote_id}, descontando {cantidad}, restante actual={row['cantidad_restante']}")

        # Actualizar cantidad_restante
        self.db.ejecutar(
            "UPDATE lotes SET cantidad_restante = cantidad_restante - ? WHERE id = ?",
            (cantidad, lote_id)
        )

        # Si hay detalle_venta_id, registrar en detalle_lotes_ventas
        if detalle_venta_id:
            precio = precio_opcional if precio_opcional is not None else row['precio_unitario']
            print(f"DEBUG descontar_lote: registrando en detalle_lotes_ventas con precio={precio}")
            self.db.ejecutar("""
                INSERT INTO detalle_lotes_ventas (detalle_venta_id, lote_id, cantidad, precio_unitario)
                VALUES (?, ?, ?, ?)
            """, (detalle_venta_id, lote_id, cantidad, precio))

        return True


    def generar_siguiente_codigo_lote(self, producto_id):
        """Genera el siguiente código de lote para un producto específico (formato LOTE###)."""
        cursor = self.db.ejecutar("""
            SELECT codigo_lote FROM lotes 
            WHERE producto_id = ? AND codigo_lote LIKE 'LOTE%'
        """, (producto_id,))
        max_num = 0
        for row in cursor.fetchall():
            cod = row['codigo_lote']
            try:
                num = int(cod[4:])
                if num > max_num:
                    max_num = num
            except:
                continue
        next_num = max_num + 1
        return f"LOTE{next_num:03d}"


    def listar_por_producto(self, producto_id):
        """Retorna los lotes de un producto específico, con información de proveedor."""
        cursor = self.db.ejecutar("""
            SELECT 
                l.id,
                l.codigo_lote,
                l.fecha_ingreso,
                l.cantidad_restante,
                l.precio_unitario,
                prov.nombre as proveedor_nombre
            FROM lotes l
            LEFT JOIN proveedores prov ON l.proveedor_id = prov.id
            WHERE l.producto_id = ? AND l.cantidad_restante > 0
            ORDER BY l.fecha_ingreso
        """, (producto_id,))
        return [dict(row) for row in cursor.fetchall()]


    def cerrar(self):
        self.db.cerrar()