# ia/chatbot_integrado.py
"""
Módulo principal del chatbot integrado.
Contiene toda la lógica de procesamiento, detección de intenciones,
extracción de entidades y respuestas rápidas para el modo Instantáneo.
"""

import sys
import os
import time
import traceback
import re
from typing import Optional, List, Dict
from datetime import datetime, timedelta

# Añadir la raíz del proyecto al path ANTES de importar módulos propios
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.conexion import Database
from ia.intenciones import detectar_intencion, extraer_temporal
from ia.llm_manager import LLMManager, LLMConfig
from ia.consultas_sql import ConsultasSQL
from ia.tipos import RespuestaChatbot, FuenteRespuesta
from ia.templates import (
    template_saludo, template_despedida, template_productos,
    template_categoria
)


class ChatbotIntegrado:
    """
    Clase principal del chatbot. Integra detección de intenciones,
    respuestas rápidas (SQL/plantillas) y gestión de modos.
    """

    def __init__(self):
        self.db = Database()

        # Evaluar hardware (detecta si el equipo puede usar LLM)
        from ia.hardware_check import evaluar_capacidad_llm
        self.capacidad = evaluar_capacidad_llm()
        self._aplicar_limites_hardware()

        self.llm = LLMManager(LLMConfig(
            timeout_segundos=8,
            max_tokens=60,
            temperatura=0.4,
            modelo="tinyllama"
        ))
        self.modo_actual = "instantaneo"
        self.historial: List[Dict] = []
        self.ollama_iniciado = False

        # Umbrales de confianza
        self.CONFIANZA_MINIMA_SQL = 0.4
        self.CONFIANZA_MINIMA_LLM = 0.6

        # Caché para productos (opcional)
        self.cache_resultados = {}
        self.cache_timestamps = {}
        self.cache_duracion = 300

        # Caché para nombres de productos y clientes (fuzzy matching)
        self._cache_nombres_productos: Dict[str, str] = {}   # {normalizado: original}
        self._ultima_actualizacion_nombres = 0.0
        self._cache_nombres_clientes: List[str] = []         # lista de nombres normalizados
        self._ultima_actualizacion_clientes = 0.0

        # Inicializar servidor solo si es necesario (lo hará el primer uso)
        self.proceso = None
        self.ollama_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ollama', 'ollama.exe')
        self.base_url = "http://localhost:11434"

    # =========================================================================
    # Métodos de compatibilidad con la UI
    # =========================================================================
    def iniciar_servidor(self, max_intentos=10, modo=None):
        # pylint: disable=unused-argument
        """Método de compatibilidad con la UI. Indica que el servidor está disponible."""
        return True

    def preguntar(self, pregunta: str, guardar_historial: bool = True, modo: Optional[str] = None) -> str:
        """Método de compatibilidad con la UI. Devuelve el texto de respuesta."""
        resp = self.procesar(pregunta, modo, guardar_historial)
        return resp.texto

    def limpiar_cache(self):
        """Limpia la caché de productos y nombres cuando cambian los datos."""
        self.cache_resultados.clear()
        self.cache_timestamps.clear()
        self._cache_nombres_productos = {}
        self._cache_nombres_clientes = []
        print("🧹 Caché del chatbot limpiado")

    # =========================================================================
    # Configuración según hardware
    # =========================================================================
    def _aplicar_limites_hardware(self):
        """Configura el comportamiento según la capacidad del hardware."""
        recomendacion = self.capacidad["recomendacion"]
        self.permitir_llm = recomendacion != "instantaneo_forzado"

        if recomendacion == "instantaneo_forzado":
            self.modo_actual = "instantaneo"
            self.timeout_llm = 0
            print(f"⚠️ Hardware detectado: {self.capacidad['especificacion']}")
            print("⚠️ Modo Conversacional deshabilitado por rendimiento insuficiente")
        elif recomendacion == "llm_lento_permitido":
            self.modo_actual = "instantaneo"
            self.timeout_llm = 45
            print(f"ℹ️ Hardware detectado: {self.capacidad['especificacion']}")
            print("ℹ️ Modo Conversacional disponible pero lento (20-30s por respuesta)")
        else:  # todos_los_modos
            self.modo_actual = "balanceado"
            self.timeout_llm = 10
            print(f"✅ Hardware óptimo: {self.capacidad['especificacion']}")

    # =========================================================================
    # Punto de entrada principal
    # =========================================================================
    def procesar(self, pregunta: str, modo: Optional[str] = None, guardar_historial: bool = True) -> RespuestaChatbot:
        """
        Punto de entrada único. Retorna un objeto RespuestaChatbot con metadatos.
        """
        inicio = time.time()
        modo = modo or self.modo_actual

        # Mapear 'automatico' a 'instantaneo' (por defecto rápido)
        if modo == "automatico":
            modo = "instantaneo"

        # Si el hardware no soporta LLM, forzar modo instantáneo
        if not self.permitir_llm and modo in ("balanceado", "conversacional"):
            modo = "instantaneo"

        try:
            deteccion = detectar_intencion(pregunta, modo)

            if modo == "instantaneo":
                return self._ruta_instantanea(pregunta, deteccion, inicio, guardar_historial)
            elif modo == "balanceado":
                return self._ruta_balanceada(pregunta, deteccion, inicio, guardar_historial)
            else:  # conversacional
                return self._ruta_conversacional(pregunta, deteccion, inicio, guardar_historial)

        except Exception as e:
            traceback.print_exc()
            return RespuestaChatbot(
                texto="Lo siento, tuve un problema interno. ¿Puedes repetir la pregunta?",
                intencion="error",
                confianza=0.0,
                fuente=FuenteRespuesta.FALLBACK,
                tiempo_ms=int((time.time() - inicio) * 1000),
                error=str(e)
            )

    # =========================================================================
    # Rutas de procesamiento según modo
    # =========================================================================
    def _ruta_instantanea(self, pregunta: str, deteccion: Dict, inicio: float, guardar: bool) -> RespuestaChatbot:
        print("DEBUG deteccion:", deteccion)

        # 1. Intenciones SQL con función (consultas a BD)
        if deteccion["es_sql"] and deteccion.get("sql_func") is not None and deteccion["confianza"] >= self.CONFIANZA_MINIMA_SQL:
            texto = self._ejecutar_sql(deteccion["intencion"], deteccion.get("sql_func"))
            if guardar:
                self._guardar_historial(pregunta, texto, int((time.time() - inicio) * 1000))
            return RespuestaChatbot(
                texto=texto,
                intencion=deteccion["intencion"],
                confianza=deteccion["confianza"],
                fuente=FuenteRespuesta.SQL,
                tiempo_ms=int((time.time() - inicio) * 1000)
            )

        # 2. Saludo / despedida (antes que las intenciones SQL sin función)
        if deteccion["intencion"] in ("saludo", "despedida"):
            if deteccion["intencion"] == "saludo":
                texto = template_saludo()
            else:
                texto = template_despedida()
            if guardar:
                self._guardar_historial(pregunta, texto, int((time.time() - inicio) * 1000))
            return RespuestaChatbot(
                texto=texto,
                intencion=deteccion["intencion"],
                confianza=1.0,
                fuente=FuenteRespuesta.TEMPLATE,
                tiempo_ms=int((time.time() - inicio) * 1000)
            )

        # 3. Intenciones SQL sin función (listar productos, precio, categoría)
        if deteccion["es_sql"] and deteccion.get("sql_func") is None and deteccion["confianza"] >= self.CONFIANZA_MINIMA_SQL:
            db_hilo = Database()
            db_hilo.conectar()
            try:
                categoria = deteccion.get("categoria_mencionada")
                texto = self._responder_productos(pregunta, deteccion["intencion"], categoria, db_hilo)
                if guardar:
                    self._guardar_historial(pregunta, texto, int((time.time() - inicio) * 1000))
                return RespuestaChatbot(
                    texto=texto,
                    intencion=deteccion["intencion"],
                    confianza=deteccion["confianza"],
                    fuente=FuenteRespuesta.TEMPLATE,
                    tiempo_ms=int((time.time() - inicio) * 1000)
                )
            finally:
                db_hilo.cerrar()

        # 4. Caso desconocido: intentar extraer entidades (fecha, producto, cliente, etc.)
        if deteccion["intencion"] == "desconocida":
            db_hilo = Database()
            db_hilo.conectar()
            try:
                respuesta = self._procesar_pregunta_desconocida(pregunta, db_hilo)
                if respuesta:
                    if guardar:
                        self._guardar_historial(pregunta, respuesta, int((time.time() - inicio) * 1000))
                    return RespuestaChatbot(
                        texto=respuesta,
                        intencion="procesado_desconocida",
                        confianza=0.6,
                        fuente=FuenteRespuesta.TEMPLATE,
                        tiempo_ms=int((time.time() - inicio) * 1000)
                    )
            finally:
                db_hilo.cerrar()

        # 5. Si nada funcionó, mensaje de ayuda
        texto = "En modo Instantáneo solo consulto datos de negocio. Puedes preguntar por: ventas de hoy, producto más vendido, stock bajo, o últimas ventas. Si quieres respuestas más abiertas, cambia al modo Conversacional."
        if guardar:
            self._guardar_historial(pregunta, texto, int((time.time() - inicio) * 1000))
        return RespuestaChatbot(
            texto=texto,
            intencion="no_soportado",
            confianza=0.0,
            fuente=FuenteRespuesta.FALLBACK,
            tiempo_ms=int((time.time() - inicio) * 1000)
        )

    def _ruta_balanceada(self, pregunta: str, deteccion: Dict, inicio: float, guardar: bool) -> RespuestaChatbot:
        """Modo Balanceado: prioriza SQL, si es creativo intenta LLM con fallback."""
        if deteccion["es_sql"]:
            return self._ruta_instantanea(pregunta, deteccion, inicio, guardar)

        if deteccion["requiere_llm"]:
            prompt = self._construir_prompt_simple(pregunta)
            respuesta_llm = self.llm.generar(prompt)
            if respuesta_llm:
                if guardar:
                    self._guardar_historial(pregunta, respuesta_llm, int((time.time() - inicio) * 1000))
                return RespuestaChatbot(
                    texto=respuesta_llm,
                    intencion=deteccion["intencion"],
                    confianza=deteccion["confianza"],
                    fuente=FuenteRespuesta.LLM_GENERADO,
                    tiempo_ms=int((time.time() - inicio) * 1000)
                )
            else:
                texto = self._ejecutar_sql("consultar_producto_mas_vendido", "producto_mas_vendido")
                texto = f"No puedo generar una recomendación ahora. {texto}"
                if guardar:
                    self._guardar_historial(pregunta, texto, int((time.time() - inicio) * 1000))
                return RespuestaChatbot(
                    texto=texto,
                    intencion=deteccion["intencion"],
                    confianza=0.5,
                    fuente=FuenteRespuesta.FALLBACK,
                    tiempo_ms=int((time.time() - inicio) * 1000)
                )

        return self._ruta_instantanea(pregunta, deteccion, inicio, guardar)

    def _ruta_conversacional(self, pregunta: str, deteccion: Dict, inicio: float, guardar: bool) -> RespuestaChatbot:
        """Modo Conversacional: usa LLM para creatividad, con fallback a SQL si falla."""
        if deteccion["es_sql"]:
            return self._ruta_instantanea(pregunta, deteccion, inicio, guardar)

        prompt = self._construir_prompt_conversacional(pregunta, self.historial)
        respuesta_llm = self.llm.generar(prompt)
        if respuesta_llm:
            if guardar:
                self._guardar_historial(pregunta, respuesta_llm, int((time.time() - inicio) * 1000))
            self._actualizar_historial(pregunta, respuesta_llm)
            return RespuestaChatbot(
                texto=respuesta_llm,
                intencion=deteccion["intencion"],
                confianza=deteccion["confianza"],
                fuente=FuenteRespuesta.LLM_GENERADO,
                tiempo_ms=int((time.time() - inicio) * 1000)
            )
        else:
            texto = self._ejecutar_sql("consultar_ventas_dia", "ventas_dia")
            texto = f"Estoy teniendo problemas para pensar la respuesta. Mientras tanto, {texto}"
            if guardar:
                self._guardar_historial(pregunta, texto, int((time.time() - inicio) * 1000))
            return RespuestaChatbot(
                texto=texto,
                intencion="fallback",
                confianza=0.0,
                fuente=FuenteRespuesta.FALLBACK,
                tiempo_ms=int((time.time() - inicio) * 1000)
            )

    # =========================================================================
    # Ejecución de consultas SQL (desde el modelo)
    # =========================================================================
    def _ejecutar_sql(self, intencion: str, sql_func: Optional[str]) -> str:
        """Ejecuta la consulta SQL correspondiente y devuelve un string formateado."""
        consultas = ConsultasSQL()
        try:
            if intencion == "consultar_ventas_dia" or sql_func == "ventas_dia":
                total = consultas.ventas_dia()
                if total == 0:
                    return "Hoy no se ha registrado ninguna venta aún."
                return f"Las ventas de hoy suman ${total:,.2f}."

            elif intencion == "consultar_ultimas_ventas" or sql_func == "ultimas_ventas":
                ventas = consultas.ultimas_ventas(5)
                if not ventas:
                    return "No hay ventas registradas aún."
                lineas = [f"• Venta #{v['id']} - {v['fecha'][:10]} - ${v['total']:.2f} - {v['cliente']}" for v in ventas]
                return "Últimas ventas:\n" + "\n".join(lineas)

            elif intencion == "consultar_producto_mas_vendido" or sql_func == "producto_mas_vendido":
                prod = consultas.producto_mas_vendido()
                if not prod:
                    return "No hay datos suficientes de ventas."
                return f"El producto más vendido en el último mes es {prod['nombre']} con {prod['unidades']} unidades vendidas."

            elif intencion == "consultar_clientes_frecuentes" or sql_func == "clientes_frecuentes":
                clientes = consultas.clientes_frecuentes(5)
                if not clientes:
                    return "No hay datos suficientes de clientes frecuentes."
                lineas = [f"• {c['nombre']} {c['apellidos'] or ''} - {c['compras']} compras (${c['total_gastado']:.2f})" for c in clientes]
                return "Clientes más frecuentes:\n" + "\n".join(lineas)

            elif intencion == "consultar_stock_bajo" or sql_func == "stock_bajo":
                productos = consultas.stock_bajo()
                if not productos:
                    return "No hay productos con stock bajo."
                lineas = [f"• {p['nombre']}: {p['stock']} unidades (mínimo {p['stock_minimo']})" for p in productos]
                return "⚠️ Productos con stock bajo:\n" + "\n".join(lineas)

            else:
                return "Consulta reconocida pero no implementada aún."

        except Exception as e:
            print(f"Error ejecutando SQL: {e}")
            return "Error al consultar datos."
        finally:
            consultas.cerrar()

    # =========================================================================
    # Métodos para productos (cache, fuzzy matching)
    # =========================================================================
    def _cargar_nombres_productos(self, db_hilo: Database) -> Dict[str, str]:
        """Carga y normaliza los nombres de productos activos. Retorna dict {normalizado: original}."""
        ahora = time.time()
        if not self._cache_nombres_productos or (ahora - self._ultima_actualizacion_nombres > 300):
            cursor = db_hilo.ejecutar("SELECT nombre FROM productos WHERE activo = 1")
            nombres_raw = [row['nombre'] for row in cursor.fetchall()]

            def normalizar(s):
                s = s.lower().strip()
                s = self._normalizar_texto(s)  # usar método auxiliar
                return s

            self._cache_nombres_productos = {normalizar(n): n for n in nombres_raw}
            self._ultima_actualizacion_nombres = ahora
        return self._cache_nombres_productos

    def _extraer_producto_fuzzy(self, pregunta: str, db_hilo: Database, max_opciones=3) -> List[str]:
        """Devuelve lista de nombres de productos originales ordenados por similitud."""
        from difflib import get_close_matches

        def normalizar(s):
            return self._normalizar_texto(s)

        pregunta_norm = normalizar(pregunta)
        nombre_dict = self._cargar_nombres_productos(db_hilo)
        nombres_norm = list(nombre_dict.keys())

        # 1. Buscar por frases completas
        tokens = pregunta_norm.split()
        candidatos = []
        for n in range(1, min(4, len(tokens) + 1)):
            candidatos.append(' '.join(tokens[-n:]))
        candidatos.append(pregunta_norm)

        mejores = []
        for cand in candidatos:
            matches = get_close_matches(cand, nombres_norm, n=max_opciones, cutoff=0.6)
            mejores.extend(matches)

        # 2. Si no, buscar por palabras individuales
        if not mejores:
            for palabra in tokens:
                if len(palabra) < 3:
                    continue
                for nombre_norm in nombres_norm:
                    if palabra in nombre_norm:
                        mejores.append(nombre_norm)
            mejores = list(dict.fromkeys(mejores))

        # 3. Reducir cutoff si aún no hay
        if not mejores:
            for cand in candidatos:
                matches = get_close_matches(cand, nombres_norm, n=max_opciones, cutoff=0.4)
                mejores.extend(matches)

        # Convertir a originales y eliminar duplicados manteniendo orden
        originales = []
        visto = set()
        for m in mejores:
            orig = nombre_dict.get(m)
            if orig and orig not in visto:
                visto.add(orig)
                originales.append(orig)
        return originales[:max_opciones]

    # =========================================================================
    # Métodos para clientes
    # =========================================================================
    def _cargar_nombres_clientes(self, db_hilo: Database) -> List[str]:
        ahora = time.time()
        if not self._cache_nombres_clientes or (ahora - self._ultima_actualizacion_clientes > 300):
            cursor = db_hilo.ejecutar("SELECT nombre, apellidos FROM clientes")
            nombres_raw = [f"{row['nombre']} {row['apellidos'] or ''}".strip() for row in cursor.fetchall()]

            def normalizar(s):
                return self._normalizar_texto(s)

            self._cache_nombres_clientes = [normalizar(n) for n in nombres_raw]
            self._ultima_actualizacion_clientes = ahora
        return self._cache_nombres_clientes

    def _extraer_cliente_fuzzy(self, pregunta: str, db_hilo: Database) -> Optional[str]:
        from difflib import get_close_matches

        def normalizar(s):
            return self._normalizar_texto(s)

        pregunta_norm = normalizar(pregunta)
        nombres = self._cargar_nombres_clientes(db_hilo)

        tokens = pregunta_norm.split()
        candidatos = []
        for n in range(1, min(4, len(tokens) + 1)):
            candidatos.append(' '.join(tokens[-n:]))
        candidatos.append(pregunta_norm)

        mejores = []
        for cand in candidatos:
            matches = get_close_matches(cand, nombres, n=1, cutoff=0.6)
            mejores.extend(matches)

        if not mejores:
            for palabra in tokens:
                if len(palabra) < 3:
                    continue
                for nombre in nombres:
                    if palabra in nombre:
                        mejores.append(nombre)
            mejores = list(dict.fromkeys(mejores))

        return mejores[0] if mejores else None

    # =========================================================================
    # Métodos auxiliares
    # =========================================================================
    def _normalizar_texto(self, s: str) -> str:
        """Elimina acentos, puntuación y normaliza espacios."""
        import unicodedata
        s = s.lower().strip()
        s = unicodedata.normalize('NFKD', s)
        s = ''.join(ch for ch in s if not unicodedata.combining(ch))
        s = ''.join(ch for ch in s if ch.isalnum() or ch.isspace())
        return s

    def _formatear_stock_msg(self, stock: int) -> str:
        """Devuelve mensaje de stock amigable."""
        return "⚠️ Stock bajo" if stock < 5 else f"{stock} disponibles"

    def _extraer_fecha(self, pregunta: str) -> Optional[str]:
        """Devuelve 'hoy', 'ayer', o 'ultimos_N_dias' si se detecta."""
        temp = extraer_temporal(pregunta)
        if temp['tipo'] in ('hoy', 'ayer'):
            return temp['tipo']
        if temp['tipo'].startswith('ultimos_'):
            return temp['tipo']
        return None

    def _consultar_ventas_dia_conexion(self, db_hilo: Database, fecha: str) -> float:
        """Consulta ventas de una fecha usando una conexión ya abierta."""
        cursor = db_hilo.ejecutar("SELECT COALESCE(SUM(total), 0) as total FROM ventas WHERE date(fecha) = ?", (fecha,))
        row = cursor.fetchone()
        return row['total'] if row else 0

    # =========================================================================
    # Procesamiento de preguntas desconocidas (extracción de entidades)
    # =========================================================================
    def _procesar_pregunta_desconocida(self, pregunta: str, db_hilo: Database) -> Optional[str]:
        """Intenta extraer entidades y responder con plantillas SQL, reutilizando la conexión."""
        texto = pregunta.lower()

        # 0. Listado de productos (palabras clave)
        if any(k in texto for k in ["listado", "mostrar productos", "ver todos", "qué productos tienes", "qué tienes"]):
            productos, total, _ = self._obtener_productos_con_cache_inteligente(db_hilo, limite_muestra=10)
            return self._formatear_lista_productos(productos, total)

        # 1. Fecha
        fecha_info = self._extraer_fecha(pregunta)
        if fecha_info:
            if fecha_info == 'hoy':
                total = self._consultar_ventas_dia_conexion(db_hilo, datetime.now().strftime('%Y-%m-%d'))
                if total == 0:
                    return "Hoy no se ha registrado ninguna venta aún."
                return f"Las ventas de hoy suman ${total:,.2f}."
            elif fecha_info == 'ayer':
                ayer = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                total = self._consultar_ventas_dia_conexion(db_hilo, ayer)
                if total == 0:
                    return "Ayer no se registró ninguna venta."
                return f"Las ventas de ayer sumaron ${total:,.2f}."
            # Se pueden añadir más casos: "últimos N días"

        # 2. Consultas específicas (producto más caro/barato, sin stock, etc.)
        if "producto más caro" in texto or "más caro" in texto:
            return self._consultar_producto_mas_caro(db_hilo)
        if "producto más barato" in texto or "más barato" in texto:
            return self._consultar_producto_mas_barato(db_hilo)
        if "productos sin stock" in texto or "productos agotados" in texto:
            return self._consultar_productos_sin_stock(db_hilo)
        if "cuántas unidades quedan" in texto or "stock de" in texto or "qué stock tiene" in texto:
            return self._consultar_stock_producto(pregunta, db_hilo)

        # 3. Consultas con cliente: "cuánto compró Juan este mes", "clientes nuevos"
        if any(k in texto for k in ["cuánto compró", "cuánto gastó", "ventas de"]):
            res = self._consultar_ventas_cliente(pregunta, db_hilo)
            if res:
                return res
        if "clientes nuevos" in texto or "clientes registrados" in texto:
            return self._consultar_clientes_nuevos(pregunta, db_hilo)

        # 4. Productos sin ventas recientes
        if "productos no se han vendido" in texto or "productos sin ventas" in texto:
            return self._consultar_productos_sin_ventas(pregunta, db_hilo)

        # 5. Producto (fuzzy matching) y cliente (fallback)
        nombres_productos = self._extraer_producto_fuzzy(pregunta, db_hilo, max_opciones=3)
        if nombres_productos:
            # Consultar los productos
            placeholders = ",".join("?" for _ in nombres_productos)
            cursor = db_hilo.ejecutar(f"""
                SELECT nombre, precio_venta, stock
                FROM productos
                WHERE activo = 1 AND nombre IN ({placeholders})
            """, nombres_productos)
            productos = [dict(row) for row in cursor.fetchall()]
            if len(productos) == 1:
                p = productos[0]
                return f"{p['nombre']} cuesta ${p['precio_venta']:.2f} ({self._formatear_stock_msg(p['stock'])})."
            elif len(productos) > 1:
                opciones = ", ".join([f"{p['nombre']} (${p['precio_venta']:.2f})" for p in productos])
                return f"Encontré varias opciones: {opciones}. ¿Cuál prefieres?"
            else:
                return f"No encontré un producto que se parezca a '{nombres_productos[0]}'."

        # 6. Cliente
        nombre_cliente = self._extraer_cliente_fuzzy(pregunta, db_hilo)
        if nombre_cliente:
            patron = '%' + nombre_cliente + '%'
            cursor = db_hilo.ejecutar("""
                SELECT nombre, apellidos, puntos
                FROM clientes
                WHERE (nombre || ' ' || apellidos) LIKE ? OR nombre LIKE ? OR apellidos LIKE ?
                LIMIT 1
            """, (patron, patron, patron))
            cliente = cursor.fetchone()
            if cliente:
                nombre = f"{cliente['nombre']} {cliente['apellidos'] or ''}".strip()
                puntos = cliente['puntos']
                return f"{nombre} tiene {puntos} puntos. ¿Quieres ver su historial de compras?"
            else:
                return f"No encontré un cliente con nombre similar a '{nombre_cliente}'."

        return None

    # =========================================================================
    # Métodos para responder preguntas de productos (listar, precio, categoría)
    # =========================================================================
    def _responder_productos(self, pregunta: str, intencion: str, categoria: Optional[str], db_hilo: Database) -> str:
        """Procesa preguntas sobre productos (listar, precio, categoría) usando plantillas mejoradas."""
        inicio = time.time()

        # 1. Consulta de precio con fuzzy matching múltiple y consulta única
        if intencion == "consultar_precio":
            coincidencias = self._extraer_producto_fuzzy(pregunta, db_hilo, max_opciones=3)
            if coincidencias:
                placeholders = ",".join("?" for _ in coincidencias)
                cursor = db_hilo.ejecutar(f"""
                    SELECT nombre, precio_venta, stock
                    FROM productos
                    WHERE activo = 1 AND nombre IN ({placeholders})
                """, coincidencias)
                productos = [dict(row) for row in cursor.fetchall()]

                if len(productos) == 1:
                    p = productos[0]
                    return f"{p['nombre']} cuesta ${p['precio_venta']:.2f} ({self._formatear_stock_msg(p['stock'])})."
                elif len(productos) > 1:
                    opciones = ", ".join([f"{p['nombre']} (${p['precio_venta']:.2f})" for p in productos])
                    return f"Encontré varias opciones: {opciones}. ¿Cuál prefieres?"
                else:
                    return "No encontré productos que coincidan con tu búsqueda."

            return "No entendí qué producto buscas. Ejemplo: 'precio del ron' o 'cuánto cuesta la cerveza'."

        # 2. Listado general o por categoría
        productos, total, _ = self._obtener_productos_con_cache_inteligente(
            db_hilo, categoria=categoria, limite_muestra=10
        )

        if total == 0:
            return "No hay productos disponibles en este momento."

        # Si hay muchos, agrupar por categoría
        if total > 10:
            return self._formatear_lista_productos(productos, total)

        # Caso normal: usar plantilla
        duracion = int((time.time() - inicio) * 1000)
        print(f"⏱️ Tiempo respuesta productos: {duracion} ms")
        if intencion == "listar_productos":
            return template_productos(productos, total)
        elif intencion == "categoria" and categoria:
            return template_categoria(productos, categoria)
        else:
            return template_productos(productos, total)

    def _formatear_lista_productos(self, productos: List[Dict], total: int) -> str:
        # pylint: disable=unused-argument
        """Formatea una lista de productos agrupada por categoría (para listados grandes)."""
        categorias: Dict[str, List[Dict]] = {}
        for p in productos:
            cat = p['categoria'] or "Otros"
            categorias.setdefault(cat, []).append(p)

        respuesta = "📋 Productos disponibles:\n"
        for cat, lista in categorias.items():
            respuesta += f"\n{cat.upper()}:\n"
            for p in lista[:5]:
                respuesta += f"• {p['nombre']} - ${p['precio_venta']:.2f} ({self._formatear_stock_msg(p['stock'])})\n"
            if len(lista) > 5:
                respuesta += f"... y {len(lista)-5} más en {cat}\n"
        return respuesta

    # =========================================================================
    # Métodos de caché para productos
    # =========================================================================
    def _obtener_productos_con_cache_inteligente(self, db_hilo: Database, categoria: Optional[str] = None, limite_muestra: int = 4):
        """Obtiene productos con caché específico por categoría y límite."""
        ahora = time.time()
        clave = f"cat_{categoria}_lim_{limite_muestra}" if categoria else f"consulta_general_lim_{limite_muestra}"
        if clave in self.cache_resultados:
            timestamp = self.cache_timestamps.get(clave, 0)
            if (ahora - timestamp) < self.cache_duracion:
                print(f"⚡ Usando caché para: {clave}")
                productos = self.cache_resultados[clave]
                total = len(productos)
                return productos, total, None
        print(f"🔄 Consultando productos a BD para: {clave}")
        productos, total, _ = self._obtener_productos_eficiente(db_hilo, categoria, limite_muestra)
        self.cache_resultados[clave] = productos
        self.cache_timestamps[clave] = ahora
        return productos, total, None

    def _obtener_productos_eficiente(self, db_hilo: Database, categoria: Optional[str] = None, limite_muestra: int = 6):
        """Obtiene productos de forma eficiente según el contexto."""
        try:
            if categoria:
                cursor = db_hilo.ejecutar("""
                    SELECT nombre, precio_venta, stock, categoria
                    FROM productos
                    WHERE categoria = ? AND stock > 0 AND activo = 1
                    ORDER BY stock DESC
                """, (categoria,))
                productos = cursor.fetchall()
                total = len(productos)
                return productos, total, categoria
            else:
                cursor = db_hilo.ejecutar("SELECT COUNT(*) as n FROM productos WHERE stock > 0 AND activo = 1")
                total = cursor.fetchone()['n']
                if total <= 10:
                    cursor = db_hilo.ejecutar("""
                        SELECT nombre, precio_venta, stock, categoria
                        FROM productos
                        WHERE stock > 0 AND activo = 1
                        ORDER BY categoria, nombre
                    """)
                else:
                    cursor = db_hilo.ejecutar("""
                        SELECT nombre, precio_venta, stock, categoria
                        FROM productos
                        WHERE stock > 0 AND activo = 1
                        ORDER BY stock DESC
                        LIMIT ?
                    """, (limite_muestra,))
                productos = cursor.fetchall()
                return productos, total, None
        except Exception as e:
            print(f"Error obteniendo productos: {e}")
            return [], 0, None

    # =========================================================================
    # Consultas específicas (producto más caro/barato, etc.)
    # =========================================================================
    def _consultar_producto_mas_caro(self, db_hilo: Database) -> Optional[str]:
        cursor = db_hilo.ejecutar("""
            SELECT nombre, precio_venta
            FROM productos
            WHERE activo = 1
            ORDER BY precio_venta DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        if not row:
            return "No hay productos activos."
        return f"El producto más caro es {row['nombre']} con precio ${row['precio_venta']:.2f}."

    def _consultar_producto_mas_barato(self, db_hilo: Database) -> Optional[str]:
        cursor = db_hilo.ejecutar("""
            SELECT nombre, precio_venta
            FROM productos
            WHERE activo = 1 AND precio_venta > 0
            ORDER BY precio_venta ASC
            LIMIT 1
        """)
        row = cursor.fetchone()
        if not row:
            return "No hay productos activos."
        return f"El producto más barato es {row['nombre']} con precio ${row['precio_venta']:.2f}."

    def _consultar_productos_sin_stock(self, db_hilo: Database) -> Optional[str]:
        cursor = db_hilo.ejecutar("""
            SELECT nombre
            FROM productos
            WHERE stock = 0 AND activo = 1
            ORDER BY nombre
            LIMIT 10
        """)
        productos = [dict(row) for row in cursor.fetchall()]
        if not productos:
            return "No hay productos agotados."
        lineas = [f"• {p['nombre']}" for p in productos]
        return "Productos sin stock:\n" + "\n".join(lineas)

    def _consultar_stock_producto(self, pregunta: str, db_hilo: Database) -> Optional[str]:
        nombres = self._extraer_producto_fuzzy(pregunta, db_hilo, max_opciones=1)
        if not nombres:
            return None
        nombre_producto = nombres[0]  # tomar el primer elemento
        patron = '%' + nombre_producto + '%'
        cursor = db_hilo.ejecutar("""
            SELECT nombre, stock
            FROM productos
            WHERE nombre LIKE ? AND activo = 1
            LIMIT 1
        """, (patron,))
        row = cursor.fetchone()
        if not row:
            return f"No encontré el producto '{nombre_producto}'."
        stock = row['stock']
        if stock == 0:
            return f"{row['nombre']} está agotado."
        elif stock < 5:
            return f"{row['nombre']} tiene solo {stock} unidades restantes."
        else:
            return f"{row['nombre']} tiene {stock} unidades disponibles."

    def _consultar_ventas_cliente(self, pregunta: str, db_hilo: Database) -> Optional[str]:
        nombre_cliente = self._extraer_cliente_fuzzy(pregunta, db_hilo)
        if not nombre_cliente:
            return None
        patron = '%' + nombre_cliente + '%'
        cursor = db_hilo.ejecutar("""
            SELECT id, nombre, apellidos
            FROM clientes
            WHERE (nombre || ' ' || apellidos) LIKE ? OR nombre LIKE ? OR apellidos LIKE ?
            LIMIT 1
        """, (patron, patron, patron))
        cliente = cursor.fetchone()
        if not cliente:
            return f"No encontré un cliente llamado '{nombre_cliente}'."
        # Fecha: por defecto este mes
        hoy = datetime.now()
        inicio_mes = datetime(hoy.year, hoy.month, 1).strftime('%Y-%m-%d')
        fin_mes = hoy.strftime('%Y-%m-%d')
        cursor = db_hilo.ejecutar("""
            SELECT COALESCE(SUM(total), 0) as total
            FROM ventas
            WHERE cliente_id = ? AND date(fecha) BETWEEN ? AND ?
        """, (cliente['id'], inicio_mes, fin_mes))
        row = cursor.fetchone()
        total = row['total'] if row else 0
        nombre = f"{cliente['nombre']} {cliente['apellidos'] or ''}".strip()
        return f"{nombre} ha gastado ${total:,.2f} en lo que va del mes."

    def _consultar_clientes_nuevos(self, pregunta: str, db_hilo: Database) -> Optional[str]:
        # Extraer período: por defecto este mes
        hoy = datetime.now()
        inicio = datetime(hoy.year, hoy.month, 1).strftime('%Y-%m-%d')
        fin = hoy.strftime('%Y-%m-%d')
        # Si la pregunta contiene "últimos X días", usar eso
        m = re.search(r'ultim[oa]s?\s+(\d+)\s+d[ií]as?', pregunta.lower())
        if m:
            dias = int(m.group(1))
            inicio = (datetime.now() - timedelta(days=dias)).strftime('%Y-%m-%d')
        cursor = db_hilo.ejecutar("""
            SELECT nombre, apellidos, telefono, fecha_registro
            FROM clientes
            WHERE date(fecha_registro) BETWEEN ? AND ?
            ORDER BY fecha_registro DESC
            LIMIT 10
        """, (inicio, fin))
        clientes = [dict(row) for row in cursor.fetchall()]
        if not clientes:
            return "No hay clientes nuevos en el período indicado."
        lineas = []
        for c in clientes:
            nombre = f"{c['nombre']} {c['apellidos'] or ''}".strip()
            fecha = c['fecha_registro'][:10]
            lineas.append(f"• {nombre} - {c['telefono'] or 'sin teléfono'} ({fecha})")
        return "Clientes nuevos:\n" + "\n".join(lineas)

    def _consultar_productos_sin_ventas(self, pregunta: str, db_hilo: Database) -> Optional[str]:
        # Extraer número de días (por defecto 30)
        dias = 30
        m = re.search(r'ultim[oa]s?\s+(\d+)\s+d[ií]as?', pregunta.lower())
        if m:
            dias = int(m.group(1))
        fecha_limite = (datetime.now() - timedelta(days=dias)).strftime('%Y-%m-%d')
        cursor = db_hilo.ejecutar("""
            SELECT p.nombre, p.precio_venta, p.stock
            FROM productos p
            WHERE p.activo = 1 AND NOT EXISTS (
                SELECT 1 FROM detalle_ventas dv
                JOIN ventas v ON dv.venta_id = v.id
                WHERE dv.producto_id = p.id AND date(v.fecha) >= ?
            )
            ORDER BY p.nombre
            LIMIT 10
        """, (fecha_limite,))
        productos = [dict(row) for row in cursor.fetchall()]
        if not productos:
            return f"Todos los productos han tenido ventas en los últimos {dias} días."
        lineas = [f"• {p['nombre']} (${p['precio_venta']:.2f})" for p in productos]
        return f"Productos sin ventas en los últimos {dias} días:\n" + "\n".join(lineas)

    # =========================================================================
    # Construcción de prompts para LLM (modos balanceado/conversacional)
    # =========================================================================
    def _construir_prompt_simple(self, pregunta: str) -> str:
        return f"""Eres un vendedor breve. Responde en máximo 20 palabras.
Pregunta: {pregunta}
Respuesta:"""

    def _construir_prompt_conversacional(self, pregunta: str, historial: List[Dict]) -> str:
        contexto = ""
        if historial:
            ultimo = historial[-1]
            contexto = f"Contexto: El usuario preguntó anteriormente sobre {ultimo.get('intencion', 'algo')}. "
        return f"""{contexto}Eres Carlos, vendedor amable de una tienda en Cuba.
Responde de forma natural y breve (máximo 30 palabras).
Pregunta: {pregunta}
Respuesta:"""

    # =========================================================================
    # Historial y guardado en BD
    # =========================================================================
    def _actualizar_historial(self, pregunta: str, respuesta: str):
        self.historial.append({
            "timestamp": datetime.now(),
            "pregunta": pregunta,
            "respuesta": respuesta
        })
        if len(self.historial) > 5:
            self.historial.pop(0)

    def _guardar_historial(self, pregunta: str, respuesta: str, tiempo_ms: int):
        try:
            db = Database()
            db.conectar()
            db.ejecutar("""
                INSERT INTO historial_ia
                (tipo, pregunta, respuesta, modelo_usado, tiempo_respuesta_ms)
                VALUES (?, ?, ?, ?, ?)
            """, ('consulta_cliente', pregunta, respuesta, 'tinyllama', tiempo_ms))
            db.commit()
            db.cerrar()
        except Exception as e:
            print(f"⚠️ No se pudo guardar historial: {e}")

    # =========================================================================
    # Cambio de modo
    # =========================================================================
    def cambiar_modo(self, nuevo_modo: str):
        if not self.permitir_llm and nuevo_modo in ["conversacional", "balanceado"]:
            return (f"❌ Este equipo ({self.capacidad['especificacion']}) no soporta "
                    f"el modo {nuevo_modo}.\n"
                    f"Motivo: {self.capacidad['motivo']}\n"
                    f"Usa el modo Instantáneo para consultas rápidas de ventas y stock.")
        self.modo_actual = nuevo_modo
        print(f"✅ Modo cambiado a {nuevo_modo}")
        return f"✅ Modo cambiado a {nuevo_modo}"

    def detener(self):
        if hasattr(self, 'proceso') and self.proceso:
            self.proceso.terminate()
            print("🛑 Servidor Ollama detenido")