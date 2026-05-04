import sqlite3

print("=" * 50)
print("🔍 PROBANDO CONEXIÓN A BASE DE DATOS")
print("=" * 50)

# 1. Conectar a la base de datos
try:
    conn = sqlite3.connect(r'D:\TRABAJO\POS\pos.db')
    print("✅ Conexión establecida correctamente")
except Exception as e:
    print(f"❌ Error de conexión: {e}")
    exit()

# 2. Verificar que podemos leer datos
cursor = conn.execute("SELECT COUNT(*) FROM productos")
total_productos = cursor.fetchone()[0]
print(f"✅ Productos en base de datos: {total_productos}")

cursor = conn.execute("SELECT COUNT(*) FROM ventas")
total_ventas = cursor.fetchone()[0]
print(f"✅ Ventas registradas: {total_ventas}")

cursor = conn.execute("SELECT COUNT(*) FROM clientes")
total_clientes = cursor.fetchone()[0]
print(f"✅ Clientes registrados: {total_clientes}")

# 3. Probar una consulta más compleja
print("\n📊 Top 3 productos más vendidos:")
cursor = conn.execute("""
    SELECT p.nombre, SUM(dv.cantidad) as vendidos
    FROM detalle_ventas dv
    JOIN productos p ON dv.producto_id = p.id
    GROUP BY p.nombre
    ORDER BY vendidos DESC
    LIMIT 3
""")

for nombre, vendidos in cursor:
    print(f"   • {nombre}: {vendidos} unidades")

# 4. Cerrar conexión
conn.close()
print("\n✅ Conexión cerrada correctamente")