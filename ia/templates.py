# ia/templates.py
import random
import re
from typing import List, Dict, Optional

# Variaciones pre-cargadas para mejor rendimiento
_SALUDOS = [
    "¡Hola! 👋 Bienvenido a MiPOS. ¿Qué andas buscando hoy?",
    "¡Buenas! ¿En qué puedo ayudarte? 😊",
    "¡Hola! ¿Qué necesitas hoy? Tenemos buenos precios.",
    "¡Saludos! ¿Buscas algo en especial?",
]

_DESPEDIDAS = [
    "¡Gracias por visitarnos! Vuelve cuando quieras. 🙌",
    "¡Que tengas buen día! Cualquier cosa, aquí estoy.",
    "¡Hasta luego! Siempre a la orden.",
    "Gracias a ti. ¡Vuelve pronto! 👋",
]

_NO_ENTENDIDO = [
    "Perdona, no entendí bien. ¿Puedes repetir?",
    "¿Puedes ser más específico? 😅",
    "No estoy seguro de lo que necesitas. ¿Buscas algún producto en especial?",
    "Disculpa, no comprendí. ¿Puedes preguntar de otra forma?",
]


def template_saludo() -> str:
    """Saludos variados para no ser repetitivo"""
    return random.choice(_SALUDOS)


def template_despedida() -> str:
    """Despedidas variadas"""
    return random.choice(_DESPEDIDAS)

def template_cliente(cliente: Dict) -> str:
    nombre = f"{cliente['nombre']} {cliente['apellidos'] or ''}".strip()
    puntos = cliente.get('puntos', 0)
    # Si tenemos total comprado, podemos añadirlo
    return f"{nombre} tiene {puntos} puntos. ¿Quieres ver su historial de compras?"

def template_no_entendido() -> str:
    """Respuesta genérica para cuando no se entiende la pregunta"""
    return random.choice(_NO_ENTENDIDO)


def template_productos(productos, total):
    """Muestra productos de forma natural según la cantidad"""
    if total == 0:
        return "Ahora mismo no tenemos productos en stock. Vuelve en un rato, ¿sí?"
    
    # Generar lista de productos
    items = [f"{p['nombre']} a ${p['precio_venta']}" for p in productos[:2]]
    
    # Verificar urgencia por stock bajo
    for p in productos[:2]:
        if p['stock'] < 3:
            return f"⚡ Ojo, {p['nombre']} a ${p['precio_venta']} solo quedan {p['stock']} unidades. ¿Te interesa?"
    
    return f"Mira, esto es lo que tenemos: {', '.join(items)}. ¿Te interesa alguno?"


def template_precio(productos: List[Dict], pregunta: str) -> str:
    """
    Busca producto mencionado con matching inteligente de palabras.
    """
    if not productos:
        return "Lo siento, no encontré ese producto. ¿Puedes ser más específico?"
    
    # Tokenizar pregunta (palabras de 3+ caracteres)
    pregunta_tokens = set(re.findall(r'\b\w{3,}\b', pregunta.lower()))
    
    mejor_match = None
    mejor_score = 0
    
    for p in productos:
        nombre_tokens = set(re.findall(r'\b\w{3,}\b', p['nombre'].lower()))
        
        # Calcular coincidencias
        coincidencias = pregunta_tokens & nombre_tokens
        score = len(coincidencias)
        
        # Bonus por coincidencia exacta de palabra completa
        for token in coincidencias:
            if token in p['nombre'].lower().split():
                score += 2
        
        if score > mejor_score:
            mejor_score = score
            mejor_match = p
    
    # Threshold: necesita al menos 1 coincidencia real
    if mejor_match and mejor_score >= 1:
        p = mejor_match
        stock_msg = f" (quedan {p['stock']})" if p['stock'] < 5 else ""
        return f"{p['nombre']} cuesta ${p['precio_venta']}{stock_msg}. ¿Cuántas unidades querés?"
    
    # Fallback: mostrar opciones
    items = [f"{p['nombre']} (${p['precio_venta']})" for p in productos[:4]]
    return f"No estoy seguro cuál dices. Tengo: {', '.join(items)}. ¿Cuál te interesa?"


def template_categoria(productos: List[Dict], categoria: str) -> str:
    """Muestra productos de una categoría específica"""
    if not productos:
        return f"Lo siento, en {categoria} no tengo nada en este momento. ¿Quieres ver otra categoría?"
    
    # Detectar urgencia
    for p in productos[:2]:
        if p.get('stock', 10) < 3:
            return f"⚡ En {categoria}, {p['nombre']} a ${p['precio_venta']} solo quedan {p['stock']}. ¿Te interesa?"
    
    items = [f"{p['nombre']} a ${p['precio_venta']}" for p in productos[:5]]
    
    if len(productos) > 5:
        return f"En {categoria} tengo {len(productos)} productos. Por ejemplo: {', '.join(items[:3])} y más. ¿Cuál te gusta?"
    else:
        return f"En {categoria} tengo: {', '.join(items)}. ¿Cuántos te pongo?"


def template_recomendacion(productos: List[Dict], historial: Optional[List] = None) -> str:
    """
    Recomienda el mejor producto basado en stock, precio óptimo y evita repetir.
    """
    if not productos:
        return "Hoy no tengo productos para recomendar. ¿Quieres preguntar por algo específico?"
    
    if historial is None:
        historial = []
    
    # Scoring: stock alto + precio cercano a 150 = mejor
    productos_scored = []
    for p in productos:
        score = 0
        # Stock (máx 20 puntos)
        score += min(p['stock'], 20)
        
        # Precio: 150 es el "punto dulce" (ni muy barato ni muy caro)
        score -= abs(p['precio_venta'] - 150) / 10
        
        # Penalizar si ya apareció en historial reciente
        if p['nombre'] in historial[-3:]:
            score -= 30
        
        productos_scored.append((score, p))
    
    # Ordenar por score (mayor primero)
    productos_scored.sort(reverse=True, key=lambda x: x[0])
    mejor = productos_scored[0][1]
    score_mejor = productos_scored[0][0]
    
    # Si todos tienen score negativo, mostrar el menos malo
    if score_mejor < -10:
        return "Hoy no tengo una recomendación clara. ¿Qué tipo de producto buscas?"
    
    # Generar mensaje según características
    stock = mejor['stock']
    precio = mejor['precio_venta']
    
    if stock < 3:
        return f"🔥 Mira, {mejor['nombre']} a ${precio} se está acabando (quedan {stock}). ¿Te guardo uno?"
    elif precio < 100:
        return f"Te recomiendo {mejor['nombre']} a solo ${precio}. ¡Es súper económico! ¿Te interesa?"
    elif precio > 300:
        return f"Si buscas calidad, {mejor['nombre']} a ${precio} es excelente. ¿Te lo guardo?"
    else:
        return f"Lo que más se lleva hoy es {mejor['nombre']} a ${precio}. ¿Qué te parece?"
    
def template_confirmacion(total_inventario: int, productos_vistos: int, categoria_activa: Optional[str]) -> str:
    """
    Responde cuando el usuario pregunta si esos son todos los productos.
    
    Args:
        total_inventario: total real de productos en stock
        productos_vistos: cuántos productos distintos ha visto el usuario en esta sesión
        categoria_activa: categoría que estaba viendo (si aplica)
    """
    if productos_vistos == 0:
        return "¿Qué productos viste? Dime qué categoría te interesa y te muestro todo lo que tenemos."
    
    if productos_vistos >= total_inventario:
        return f"Sí, esos son todos. Tenemos {total_inventario} productos en total. ¿Te interesa alguno en particular?"
    
    restantes = total_inventario - productos_vistos
    
    if categoria_activa and categoria_activa != "otros":
        return f"En {categoria_activa} vimos algunos, pero hay {restantes} productos más en otras categorías. ¿Te muestro bebidas, lácteos o panadería?"
    
    return f"No, tenemos {restantes} productos más. ¿Buscas algo específico? Puedo mostrarte bebidas, lácteos, panadería..."

