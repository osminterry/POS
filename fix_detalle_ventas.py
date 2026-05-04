import sqlite3

def main():
    conn = sqlite3.connect('pos.db')
    conn.execute("PRAGMA foreign_keys = OFF")
    cursor = conn.cursor()
    
    # Verificar si la tabla detalle_ventas existe
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='detalle_ventas'")
    if not cursor.fetchone():
        print("La tabla detalle_ventas no existe.")
        return
    
    # Renombrar la tabla actual
    print("Renombrando detalle_ventas a detalle_ventas_old...")
    cursor.execute("ALTER TABLE detalle_ventas RENAME TO detalle_ventas_old")
    
    # Crear nueva tabla con la clave foránea correcta
    print("Creando nueva tabla detalle_ventas...")
    cursor.execute("""
        CREATE TABLE detalle_ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,
            metodo_costeo_usado TEXT CHECK(metodo_costeo_usado IN ('PROMEDIO', 'FIFO', 'LIFO')),
            FOREIGN KEY (venta_id) REFERENCES ventas(id) ON DELETE CASCADE,
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        )
    """)
    
    # Copiar datos
    print("Copiando datos desde detalle_ventas_old...")
    cursor.execute("""
        INSERT INTO detalle_ventas (id, venta_id, producto_id, cantidad, precio_unitario, subtotal, metodo_costeo_usado)
        SELECT id, venta_id, producto_id, cantidad, precio_unitario, subtotal, metodo_costeo_usado
        FROM detalle_ventas_old
    """)
    
    # Eliminar tabla antigua
    print("Eliminando detalle_ventas_old...")
    cursor.execute("DROP TABLE detalle_ventas_old")
    
    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.close()
    print("✅ Migración completada correctamente.")

if __name__ == "__main__":
    main()