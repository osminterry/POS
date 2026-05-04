# ia/recomendaciones.py
import sys
import os
import numpy as np
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database
from sentence_transformers import SentenceTransformer

class Recomendaciones:
    def __init__(self, db=None):
        """Inicializa el módulo de recomendaciones"""
        if db is None:
            self.db = Database()
            self.db.conectar()
            # Cargar extensión vectorial
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            ruta_vec = os.path.join(base_dir, 'extensiones', 'vec0.dll')
            if os.path.exists(ruta_vec):
                self.db.cargar_extension(ruta_vec)
        else:
            self.db = db
        
        # Cargar modelo de embeddings
        self.modelo = self._cargar_modelo_embeddings()
    
    def _cargar_modelo_embeddings(self):
        """Busca y carga el modelo all-MiniLM-L6-v2 desde múltiples ubicaciones"""
        
        # Posibles rutas donde puede estar el modelo
        posibles_rutas = [
            # Ruta del instalador
            r'D:\TRABAJO\POS\instalador\ollama\models\all-MiniLM-L6-v2',
            # Ruta relativa al proyecto
            os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instalador', 'ollama', 'models', 'all-MiniLM-L6-v2'),
        ]
        
        for ruta in posibles_rutas:
            if os.path.exists(ruta):
                try:
                    print(f"📁 Cargando modelo desde: {ruta}")
                    modelo = SentenceTransformer(ruta)
                    print("✅ Modelo de embeddings cargado correctamente")
                    return modelo
                except Exception as e:
                    print(f"⚠️ Error cargando desde {ruta}: {e}")
        
        print("❌ No se encontró el modelo de embeddings en ninguna ubicación")
        return None

    # =====================================================
    # GENERACIÓN DE EMBEDDINGS
    # =====================================================

    def generar_embedding_producto(self, producto_id):
        """Genera un embedding para un producto usando el modelo local"""
        if not self.modelo:
            print("⚠️ Modelo de embeddings no disponible")
            return None
        
        producto = self.db.obtener_una_fila("""
            SELECT nombre, descripcion, categoria FROM productos WHERE id = ?
        """, (producto_id,))
        
        if not producto:
            return None
        
        # Crear texto representativo del producto
        texto = f"{producto['nombre']} {producto['descripcion'] or ''} {producto['categoria'] or ''}"
        
        # Generar embedding real con el modelo
        embedding = self.modelo.encode(texto)
        
        return embedding

    def _texto_a_embedding_simple(self, texto):
        """
        Versión MUY simplificada de embedding para pruebas
        En producción usarías sentence-transformers all-MiniLM-L6-v2
        """
        # Normalizar texto
        texto = texto.lower()
        # Crear un vector basado en palabras (simplificado)
        palabras = set(texto.split())
        vector = [len(palabras) * 0.1] * 384  # Vector de 384 dimensiones
        return np.array(vector, dtype=np.float32)

    def actualizar_embedding_producto(self, producto_id):
        """Actualiza el embedding de un producto en la BD"""
        embedding = self.generar_embedding_producto(producto_id)
        if embedding is not None:
            # Guardar en tabla productos
            self.db.ejecutar("""
                UPDATE productos SET embedding = ? WHERE id = ?
            """, (embedding.tobytes(), producto_id))
            
            # Guardar en tabla virtual para búsqueda
            self.db.ejecutar("""
                INSERT OR REPLACE INTO vec_productos(rowid, embedding)
                VALUES (?, ?)
            """, (producto_id, embedding.tobytes()))
            
            self.db.commit()
            return True
        return False

    def actualizar_todos_embeddings(self):
        """Actualiza embeddings de todos los productos"""
        productos = self.db.obtener_todas_filas("SELECT id FROM productos")
        for p in productos:
            self.actualizar_embedding_producto(p['id'])
        print(f"✅ Embeddings actualizados para {len(productos)} productos")

    # =====================================================
    # RECOMENDACIONES DE PRODUCTOS
    # =====================================================

    def productos_similares(self, producto_id, limite=5):
        """
        Encuentra productos similares usando búsqueda vectorial
        """
        # Obtener embedding del producto actual
        producto = self.db.obtener_una_fila("""
            SELECT nombre, embedding FROM productos WHERE id = ?
        """, (producto_id,))
        
        if not producto or not producto['embedding']:
            return []
        
        # Buscar productos similares usando vec0
        similares = self.db.obtener_todas_filas("""
            SELECT 
                p.id, p.nombre, p.precio_venta,
                vec_distance_cosine(v.embedding, ?) as similitud
            FROM vec_productos v
            JOIN productos p ON p.id = v.rowid
            WHERE p.id != ?
            ORDER BY similitud ASC
            LIMIT ?
        """, (producto['embedding'], producto_id, limite))
        
        return similares

    def recomendar_para_cliente(self, cliente_id, limite=5):
        """
        Recomienda productos basados en compras anteriores del cliente
        """
        # Obtener productos que ha comprado el cliente
        productos_cliente = self.db.obtener_todas_filas("""
            SELECT DISTINCT dv.producto_id
            FROM ventas v
            JOIN detalle_ventas dv ON v.id = dv.venta_id
            WHERE v.cliente_id = ?
        """, (cliente_id,))
        
        if not productos_cliente:
            return []
        
        # Obtener productos similares a los que ya compró
        ids = [p['producto_id'] for p in productos_cliente]
        placeholders = ','.join(['?'] * len(ids))
        
        recomendaciones = self.db.obtener_todas_filas(f"""
            SELECT 
                p.id, p.nombre, p.precio_venta,
                COUNT(*) as frecuencia
            FROM productos p
            WHERE p.id NOT IN ({placeholders})
            GROUP BY p.id
            ORDER BY frecuencia DESC
            LIMIT ?
        """, ids + [limite])
        
        return recomendaciones

    def productos_vistos_juntos(self, producto_id, limite=5):
        """
        "Clientes que compraron esto también compraron..."
        Basado en historial de ventas
        """
        productos_juntos = self.db.obtener_todas_filas("""
            SELECT 
                p2.id, p2.nombre, p2.precio_venta,
                COUNT(*) as veces_juntos
            FROM detalle_ventas dv1
            JOIN detalle_ventas dv2 ON dv1.venta_id = dv2.venta_id
            JOIN productos p2 ON dv2.producto_id = p2.id
            WHERE dv1.producto_id = ?
                AND dv2.producto_id != ?
            GROUP BY p2.id, p2.nombre, p2.precio_venta
            ORDER BY veces_juntos DESC
            LIMIT ?
        """, (producto_id, producto_id, limite))
        
        return productos_juntos

    # =====================================================
    # RECOMENDACIONES POR TEXTO
    # =====================================================

    def buscar_por_descripcion(self, texto_busqueda, limite=10):
        """
        Busca productos por descripción usando embeddings
        NOTA: Requiere sentence-transformers para funcionar correctamente
        """
        # Versión simplificada: búsqueda por palabra clave
        productos = self.db.obtener_todas_filas("""
            SELECT id, nombre, precio_venta, descripcion
            FROM productos
            WHERE nombre LIKE ? OR descripcion LIKE ?
            LIMIT ?
        """, (f'%{texto_busqueda}%', f'%{texto_busqueda}%', limite))
        
        return productos

    # =====================================================
    # UTILIDADES
    # =====================================================

    def verificar_tablas_vectoriales(self):
        """Verifica que las tablas virtuales existen"""
        vec_productos = self.db.tabla_existe('vec_productos')
        vec_clientes = self.db.tabla_existe('vec_clientes')
        
        if vec_productos and vec_clientes:
            print("✅ Tablas virtuales disponibles")
            return True
        else:
            print("❌ Tablas virtuales no encontradas")
            return False

    def cerrar(self):
        """Cierra la conexión"""
        self.db.cerrar()


# =====================================================
# BLOQUE DE PRUEBA
# =====================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🤖 PRUEBA DEL MÓDULO DE RECOMENDACIONES")
    print("=" * 60)

    rec = Recomendaciones()

    # 1. Verificar tablas virtuales
    print("\n🔍 Verificando tablas virtuales...")
    rec.verificar_tablas_vectoriales()

    # 2. Actualizar embeddings (simulado - comentado)
    print("\n🔄 Actualizar embeddings (simulado):")
    # rec.actualizar_todos_embeddings()
    print("   (comentado - requiere sentence-transformers)")

    # 3. Productos similares a Ron 3 años (ID 1)
    print("\n🍹 PRODUCTOS SIMILARES A RON 3 AÑOS:")
    similares = rec.productos_similares(1, 5)
    if similares:
        for i, p in enumerate(similares, 1):
            print(f"   {i}. {p['nombre']} - ${p['precio_venta']} (sim: {p['similitud']:.3f})")
    else:
        print("   No hay suficientes datos o embeddings")

    # 4. Productos vistos juntos con Ron 3 años
    print("\n🛒 PRODUCTOS VISTOS JUNTOS CON RON 3 AÑOS:")
    juntos = rec.productos_vistos_juntos(1, 5)
    if juntos:
        for i, p in enumerate(juntos, 1):
            print(f"   {i}. {p['nombre']} - ${p['precio_venta']} ({p['veces_juntos']} veces)")
    else:
        print("   No hay datos suficientes")

    # 5. Recomendaciones para cliente ID 1
    print("\n👤 RECOMENDACIONES PARA CLIENTE 1:")
    recom = rec.recomendar_para_cliente(1, 5)
    if recom:
        for i, p in enumerate(recom, 1):
            print(f"   {i}. {p['nombre']} - ${p['precio_venta']}")
    else:
        print("   No hay datos suficientes")

    # 6. Búsqueda por descripción
    print("\n🔎 BÚSQUEDA 'ron':")
    busqueda = rec.buscar_por_descripcion('ron', 5)
    for i, p in enumerate(busqueda, 1):
        print(f"   {i}. {p['nombre']} - ${p['precio_venta']}")

    # 7. Probar generación de embedding REAL (movido ANTES de cerrar)
    print("\n🧪 PROBANDO EMBEDDING REAL:")
    embedding = rec.generar_embedding_producto(1)
    if embedding is not None:
        print(f"   ✅ Embedding generado: {len(embedding)} dimensiones")
        print(f"   Primeros 5 valores: {embedding[:5]}")
    else:
        print("   ⚠️ No se pudo generar el embedding")

    # Cerrar conexión al final
    rec.cerrar()
    print("\n✅ Prueba completada")
