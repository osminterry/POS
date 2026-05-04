# modules/clientes.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database

class Clientes:
    def __init__(self, db=None):
        if db is None:
            self.db = Database()
            self.db.conectar()
        else:
            self.db = db

    def listar_todos(self):
        cursor = self.db.ejecutar("""
            SELECT c.id, c.nombre, c.apellidos, c.telefono, c.email, c.puntos,
                   COUNT(v.id) as compras
            FROM clientes c
            LEFT JOIN ventas v ON c.id = v.cliente_id
            GROUP BY c.id
            ORDER BY c.nombre
        """)
        return cursor.fetchall()

    def buscar_por_id(self, cliente_id):
        cursor = self.db.ejecutar(
            "SELECT id, nombre, apellidos, telefono, email, direccion, puntos FROM clientes WHERE id = ?",
            (cliente_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def buscar_por_telefono(self, telefono):
        """Busca un cliente por número de teléfono"""
        cursor = self.db.ejecutar("""
            SELECT id, nombre, apellidos, telefono, puntos
            FROM clientes
            WHERE telefono = ?
        """, (telefono,))
        return cursor.fetchone()

    def buscar_por_nombre(self, texto):
        cursor = self.db.ejecutar("""
            SELECT c.id, c.nombre, c.apellidos, c.telefono, c.email, c.puntos,
                   COUNT(v.id) as compras
            FROM clientes c
            LEFT JOIN ventas v ON c.id = v.cliente_id
            WHERE c.nombre LIKE ? OR c.apellidos LIKE ?
            GROUP BY c.id
            ORDER BY c.nombre
        """, (f'%{texto}%', f'%{texto}%'))
        return cursor.fetchall()

    def crear_cliente(self, nombre, apellidos=None, telefono=None, email=None, direccion=None):
        """Registra un nuevo cliente"""
        try:
            cursor = self.db.ejecutar("""
                INSERT INTO clientes (nombre, apellidos, telefono, email, direccion, puntos)
                VALUES (?, ?, ?, ?, ?, 0)
                RETURNING id
            """, (nombre, apellidos, telefono, email, direccion))
            
            nuevo_id = cursor.fetchone()[0]
            self.db.commit()
            return nuevo_id
        except Exception as e:
            self.db.rollback()
            print(f"❌ Error creando cliente: {e}")
            raise

    def actualizar_cliente(self, cliente_id, nombre=None, apellidos=None, 
                          telefono=None, email=None, direccion=None):
        """Actualiza datos de un cliente existente"""
        # Primero obtener datos actuales
        cliente = self.buscar_por_id(cliente_id)
        if not cliente:
            return False

        # Usar valores actuales si no se proporcionan nuevos
        nuevo_nombre = nombre if nombre is not None else cliente['nombre']
        nuevo_apellidos = apellidos if apellidos is not None else cliente['apellidos']
        nuevo_telefono = telefono if telefono is not None else cliente['telefono']
        nuevo_email = email if email is not None else cliente['email']
        nueva_direccion = direccion if direccion is not None else cliente['direccion']

        self.db.ejecutar("""
            UPDATE clientes
            SET nombre = ?, apellidos = ?, telefono = ?, email = ?, direccion = ?
            WHERE id = ?
        """, (nuevo_nombre, nuevo_apellidos, nuevo_telefono, nuevo_email, nueva_direccion, cliente_id))
        self.db.commit()
        return True

    def agregar_puntos(self, cliente_id, puntos):
        """Agrega puntos a un cliente"""
        self.db.ejecutar("""
            UPDATE clientes
            SET puntos = puntos + ?
            WHERE id = ?
        """, (puntos, cliente_id))
        self.db.commit()
        return True

    def usar_puntos(self, cliente_id, puntos):
        """Usa puntos de un cliente (si tiene suficientes)"""
        cliente = self.buscar_por_id(cliente_id)
        if cliente and cliente['puntos'] >= puntos:
            self.db.ejecutar("""
                UPDATE clientes
                SET puntos = puntos - ?
                WHERE id = ?
            """, (puntos, cliente_id))
            self.db.commit()
            return True
        return False

    def historial_compras(self, cliente_id, limite=None):
        query = """
            SELECT v.id, v.fecha, v.total, mp.nombre as metodo_pago,
                   (SELECT COUNT(*) FROM detalle_ventas WHERE venta_id = v.id) as productos
            FROM ventas v
            LEFT JOIN metodos_pago mp ON v.metodo_pago_id = mp.id
            WHERE v.cliente_id = ?
            ORDER BY v.fecha DESC
        """
        if limite:
            query += " LIMIT ?"
            cursor = self.db.ejecutar(query, (cliente_id, limite))
        else:
            cursor = self.db.ejecutar(query, (cliente_id,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def cliente_destacado(self):
        """Retorna el cliente con más compras"""
        cursor = self.db.ejecutar("""
            SELECT c.id, c.nombre, c.apellidos, 
                   COUNT(v.id) as compras, 
                   SUM(v.total) as total_gastado
            FROM clientes c
            JOIN ventas v ON c.id = v.cliente_id
            GROUP BY c.id
            ORDER BY total_gastado DESC
            LIMIT 1
        """)
        resultado = cursor.fetchone()
        if resultado:
            return dict(resultado)  # Convertir a diccionario
        return None

    def top_clientes(self, limite=5):
        """Retorna los clientes con más compras"""
        cursor = self.db.ejecutar("""
            SELECT c.id, c.nombre, c.apellidos, 
                   COUNT(v.id) as compras, 
                   SUM(v.total) as total_gastado
            FROM clientes c
            JOIN ventas v ON c.id = v.cliente_id
            GROUP BY c.id
            ORDER BY total_gastado DESC
            LIMIT ?
        """, (limite,))
        return cursor.fetchall()

    def eliminar_cliente(self, cliente_id):
        """Elimina un cliente (si no tiene ventas asociadas)"""
        try:
            # Verificar si tiene ventas
            ventas = self.db.obtener_valor("SELECT COUNT(*) FROM ventas WHERE cliente_id = ?", (cliente_id,))
            if ventas > 0:
                print("❌ No se puede eliminar: el cliente tiene ventas asociadas")
                return False
            
            self.db.ejecutar("DELETE FROM clientes WHERE id = ?", (cliente_id,))
            self.db.commit()
            return True
        except Exception as e:
            print(f"❌ Error al eliminar: {e}")
            return False       
  

    def cerrar(self):
        """Cierra la conexión"""
        self.db.cerrar()


# =====================================================
# BLOQUE DE PRUEBA
# =====================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🧪 PRUEBA DEL MÓDULO DE CLIENTES")
    print("=" * 60)

    clientes = Clientes()

    # 1. Listar todos los clientes
    print("\n👥 TODOS LOS CLIENTES:")
    for c in clientes.listar_todos():
        print(f"   ID {c['id']}: {c['nombre']} {c['apellidos']} - {c['telefono']} ({c['puntos']} pts)")

    # 2. Buscar por ID
    print("\n🔍 BUSCAR CLIENTE ID 1:")
    c = clientes.buscar_por_id(1)
    if c:
        print(f"   {c['nombre']} {c['apellidos']} - {c['telefono']} - {c['puntos']} pts")

    # 3. Buscar por teléfono
    print("\n🔍 BUSCAR POR TELÉFONO 5552002:")
    c = clientes.buscar_por_telefono('5552002')
    if c:
        print(f"   {c['nombre']} {c['apellidos']} - {c['telefono']}")

    # 4. Buscar por nombre
    print("\n🔍 BUSCAR 'María':")
    for c in clientes.buscar_por_nombre('María'):
        print(f"   {c['nombre']} {c['apellidos']}")

    # 5. Historial de compras
    print("\n📋 HISTORIAL DE COMPRAS (Cliente ID 1):")
    compras = clientes.historial_compras(1)
    for v in compras:
        print(f"   Venta #{v['id']}: {v['fecha']} - ${v['total']} ({v['productos']} productos)")

    # 6. Top clientes
    print("\n🏆 TOP 3 CLIENTES:")
    for i, c in enumerate(clientes.top_clientes(3), 1):
        print(f"   {i}. {c['nombre']} {c['apellidos']}: ${c['total_gastado']} ({c['compras']} compras)")

    # 7. Agregar puntos (ejemplo)
    print("\n✨ AGREGAR PUNTOS (simulado):")
    # clientes.agregar_puntos(1, 50)
    print("   (comentado para no modificar datos)")

    clientes.cerrar()
    print("\n✅ Prueba completada")