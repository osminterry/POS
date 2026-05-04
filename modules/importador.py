# modules/importador.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database
import openpyxl

def generar_plantilla_productos(ruta):
    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Productos"
        headers = ['codigo_barras', 'nombre', 'descripcion', 'categoria', 'precio_compra', 'precio_venta', 'stock_minimo']
        ws.append(headers)
        wb.save(ruta)
        return True
    except Exception as e:
        print(f"Error generando plantilla: {e}")
        return False

def generar_plantilla_clientes(ruta):
    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Clientes"
        headers = ['nombre', 'apellidos', 'telefono', 'email', 'direccion', 'puntos']
        ws.append(headers)
        wb.save(ruta)
        return True
    except Exception as e:
        print(f"Error generando plantilla: {e}")
        return False

def importar_productos(ruta_archivo):
    db = Database()
    db.conectar()
    wb = openpyxl.load_workbook(ruta_archivo)
    hoja = wb.active
    encabezados = [celda.value for celda in hoja[1]]
    columnas_esperadas = ['codigo_barras', 'nombre', 'descripcion', 'categoria', 'precio_compra', 'precio_venta', 'stock_minimo']
    indices = {col: i for i, col in enumerate(encabezados) if col in columnas_esperadas}
    if not all(col in indices for col in columnas_esperadas):
        faltan = [col for col in columnas_esperadas if col not in indices]
        db.cerrar()
        return f"Error: faltan columnas: {', '.join(faltan)}"

    insertados = 0
    errores = 0
    for fila in hoja.iter_rows(min_row=2, values_only=True):
        try:
            datos = {col: fila[indices[col]] for col in columnas_esperadas}
            if not datos['nombre']:
                errores += 1
                continue
            cursor = db.ejecutar("SELECT id FROM productos WHERE codigo_barras = ?", (datos['codigo_barras'],))
            if cursor.fetchone():
                continue
            db.ejecutar("""
                INSERT INTO productos (codigo_barras, nombre, descripcion, categoria,
                                       precio_compra, precio_venta, stock_minimo, activo)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (datos['codigo_barras'], datos['nombre'], datos['descripcion'], datos['categoria'],
                  datos['precio_compra'], datos['precio_venta'], datos['stock_minimo']))
            insertados += 1
        except Exception as e:
            errores += 1
            print(f"Error en fila {fila}: {e}")
    db.commit()
    db.cerrar()
    return f"Productos importados: {insertados} (errores: {errores})"

def importar_clientes(ruta_archivo):
    db = Database()
    db.conectar()
    wb = openpyxl.load_workbook(ruta_archivo)
    hoja = wb.active
    encabezados = [celda.value for celda in hoja[1]]
    columnas_esperadas = ['nombre', 'apellidos', 'telefono', 'email', 'direccion', 'puntos']
    indices = {col: i for i, col in enumerate(encabezados) if col in columnas_esperadas}
    if not all(col in indices for col in columnas_esperadas[:2]):
        faltan = [col for col in columnas_esperadas if col not in indices]
        db.cerrar()
        return f"Error: faltan columnas: {', '.join(faltan)}"
    insertados = 0
    errores = 0
    for fila in hoja.iter_rows(min_row=2, values_only=True):
        try:
            nombre = fila[indices['nombre']]
            if not nombre:
                errores += 1
                continue
            apellidos = fila[indices['apellidos']] if 'apellidos' in indices else None
            telefono = fila[indices['telefono']] if 'telefono' in indices else None
            email = fila[indices['email']] if 'email' in indices else None
            direccion = fila[indices['direccion']] if 'direccion' in indices else None
            puntos = fila[indices['puntos']] if 'puntos' in indices else 0
            db.ejecutar("""
                INSERT INTO clientes (nombre, apellidos, telefono, email, direccion, puntos)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (nombre, apellidos, telefono, email, direccion, puntos))
            insertados += 1
        except Exception as e:
            errores += 1
            print(f"Error en fila {fila}: {e}")
    db.commit()
    db.cerrar()
    return f"Clientes importados: {insertados} (errores: {errores})"