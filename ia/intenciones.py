# ia/intenciones.py
import re
import unicodedata
from typing import Dict, Optional, Any
from datetime import datetime, timedelta


# ============================================================================
# Normalización de texto
# ============================================================================

def normalizar_texto(s: str) -> str:
    """Elimina acentos, puntuación y normaliza espacios."""
    s = s.lower().strip()
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r'[^\w\s]', '', s)          # quita puntuación
    s = re.sub(r'\s+', ' ', s).strip()
    return s

# ============================================================================
# Extracción de entidades temporales
# ============================================================================

def extraer_temporal(texto: str) -> Dict[str, Any]:
    """Detecta referencias temporales: hoy, ayer, últimos N días."""
    hoy = datetime.now().date()
    texto_norm = normalizar_texto(texto)
    if re.search(r'\bhoy\b', texto_norm):
        return {'tipo': 'hoy', 'desde': hoy, 'hasta': hoy, 'dias': 1}
    if re.search(r'\bayer\b', texto_norm):
        ayer = hoy - timedelta(days=1)
        return {'tipo': 'ayer', 'desde': ayer, 'hasta': ayer, 'dias': 1}
    m = re.search(r'ultim[oa]s?\s+(\d+)\s+d[ií]as?', texto_norm)
    if m:
        n = int(m.group(1))
        return {'tipo': f'ultimos_{n}_dias', 'desde': hoy - timedelta(days=n), 'hasta': hoy, 'dias': n}
    # Por defecto: últimos 30 días
    return {'tipo': 'ultimos_30_dias', 'desde': hoy - timedelta(days=30), 'hasta': hoy, 'dias': 30}

# ============================================================================
# Intenciones SQL (respuesta rápida)
# ============================================================================

INTENCIONES_SQL = {
    "consultar_ventas_dia": {
        "regex": r"(?:ventas?|vendimos|recaudacion).{0,5}(?:hoy|dia|día|ayer|ultimos?\s+\d+\s+d[ií]as?)",
        "peso": 3,
        "requiere_llm": False,
        "sql_func": "ventas_dia"
    },
    "consultar_ultimas_ventas": {
        "regex": r"(?:ultimas?|ultimos?)\s+(?:ventas?|movimientos?)|cual\s+(?:fue|es)\s+(?:la|el)\s+(?:ultima|ultimo)",
        "peso": 3,
        "requiere_llm": False,
        "sql_func": "ultimas_ventas"
    },
    "consultar_producto_mas_vendido": {
        "regex": r"(?:producto\s+mas\s+vendido|top\s+ventas|que\s+se\s+vende\s+mas)",
        "peso": 3,
        "requiere_llm": False,
        "sql_func": "producto_mas_vendido"
    },
    "consultar_clientes_frecuentes": {
        "regex": r"(?:clientes?\s+(?:frecuentes|mejores|top)|quien\s+compra\s+mas)",
        "peso": 3,
        "requiere_llm": False,
        "sql_func": "clientes_frecuentes"
    },
    "consultar_stock_bajo": {
        "regex": r"(?:stock\s+bajo|por\s+agotarse|inventario\s+bajo|falta\s+stock)",
        "peso": 3,
        "requiere_llm": False,
        "sql_func": "stock_bajo"
    },
    "listar_productos": {
        "regex": r"(?:que\s+(?:tienes|vendes|hay)|catalogo|productos|disponibles|que\s+productos\s+tienes)",
        "peso": 2,
        "requiere_llm": False,
        "sql_func": None
    },
    "consultar_precio": {
        "regex": r"(?:cuanto\s+(?:cuesta|vale)|precio|a\s+(?:como|cuanto)|que\s+precio\s+tiene|dime\s+el\s+precio)",
        "peso": 2,
        "requiere_llm": False,
        "sql_func": None
    },
    "saludo": {
        "regex": r"(?:hola|buenas|hey|saludos)",
        "peso": 1,
        "requiere_llm": False,
        "sql_func": None
    },
    "despedida": {
        "regex": r"(?:gracias|adios|chao|hasta\s+(?:luego|pronto))",
        "peso": 1,
        "requiere_llm": False,
        "sql_func": None
    },
    "categoria": {
        "regex": r"\b(?:bebidas|l[áa]cteos|panader[íi]a|granos|limpieza)\b",
        "peso": 2,
        "requiere_llm": False,
        "sql_func": None
    }
}

# ============================================================================
# Intenciones que requieren LLM (solo para modos no instantáneos)
# ============================================================================

INTENCIONES_LLM = {
    "recomendacion": {
        "regex": r"(?:recomienda|sugiere|mejor|ayuda|consejo|que\s+debo\s+hacer)",
        "peso": 2,
        "requiere_llm": True
    },
    "pregunta_general": {
        "regex": r".{5,}",          # cualquier frase de 5+ caracteres que no matchó SQL
        "peso": 0.5,
        "requiere_llm": True
    }
}

# ============================================================================
# Caché de expresiones regulares
# ============================================================================

_REGEX_CACHE: Dict[str, Optional[re.Pattern]] = {}

def _compilar_regex():
    for diccionario in (INTENCIONES_SQL, INTENCIONES_LLM):
        for nombre, config in diccionario.items():
            try:
                patron = config['regex']
                if isinstance(patron, str):
                    _REGEX_CACHE[nombre] = re.compile(patron, re.IGNORECASE)
                else:
                    _REGEX_CACHE[nombre] = None
            except re.error as e:
                print(f"Error compilando regex para {nombre}: {e}")
                _REGEX_CACHE[nombre] = None

_compilar_regex()

# ============================================================================
# Función de detección (recibe modo)
# ============================================================================

def detectar_intencion(pregunta: str, modo: str = "instantaneo") -> Dict[str, Any]:
    """
    Detecta la intención de la pregunta, según el modo.
    En modo instantáneo solo se consideran intenciones SQL.
    Retorna un diccionario con claves: intencion, confianza, requiere_llm, es_sql, sql_func, categoria_mencionada.
    """
    texto = normalizar_texto(pregunta)
    puntuaciones = {}

    # Seleccionar candidatas según modo
    if modo == "instantaneo":
        candidatas = INTENCIONES_SQL
    else:
        candidatas = {**INTENCIONES_SQL, **INTENCIONES_LLM}

    # Scoring
    for nombre, config in candidatas.items():
        score = 0.0
        peso = float(config.get('peso', 1)) # type: ignore
        patron = _REGEX_CACHE.get(nombre)
        if patron and patron.search(texto):
            score += peso * 2.5
        if score > 0:
            puntuaciones[nombre] = score

    # Si no hay match
    if not puntuaciones:
        if modo == "instantaneo":
            return {
                "intencion": "desconocida",
                "confianza": 0.0,
                "requiere_llm": False,
                "es_sql": False,
                "sql_func": None,
                "categoria_mencionada": None
            }
        else:
            return {
                "intencion": "pregunta_general",
                "confianza": 0.3,
                "requiere_llm": True,
                "es_sql": False,
                "sql_func": None,
                "categoria_mencionada": None
            }

    # Seleccionar la mejor
    mejor = max(puntuaciones.items(), key=lambda x: x[1])
    intencion_nombre = mejor[0]
    confianza = min(mejor[1] / 5.0, 1.0)

    # Obtener configuración
    config_int = candidatas[intencion_nombre]
    # Detectar categoría mencionada (solo para listar_productos, consultar_precio, categoria)
    categoria = None
    if intencion_nombre in ("categoria", "listar_productos", "consultar_precio"):
        for cat in ["bebidas", "lacteos", "panaderia", "granos", "limpieza"]:
            if cat in texto:
                categoria = cat
                break

    return {
        "intencion": intencion_nombre,
        "confianza": confianza,
        "requiere_llm": config_int.get("requiere_llm", False),
        "es_sql": intencion_nombre in INTENCIONES_SQL,
        "sql_func": INTENCIONES_SQL.get(intencion_nombre, {}).get("sql_func"),
        "categoria_mencionada": categoria
    }