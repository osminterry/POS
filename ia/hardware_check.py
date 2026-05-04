# ia/hardware_check.py
import subprocess
from typing import Dict

def evaluar_capacidad_llm() -> Dict:
    """
    Detecta la capacidad del hardware para ejecutar LLM.
    Retorna un diccionario con:
      - cpu_suficiente: bool
      - ram_suficiente: bool
      - recomendacion: 'todos_los_modos' | 'llm_lento_permitido' | 'instantaneo_forzado'
      - motivo: str
      - especificacion: str (descripción del hardware)
    """
    resultado = {
        "cpu_suficiente": False,
        "ram_suficiente": False,
        "recomendacion": "instantaneo_forzado",
        "motivo": "",
        "especificacion": "desconocido"
    }
    
    try:
        # Obtener información de la CPU (nombre y número de núcleos)
        cpu_name = subprocess.check_output(
            ["powershell", "-Command", "(Get-WmiObject Win32_Processor).Name"],
            text=True
        ).strip()
        
        cores_str = subprocess.check_output(
            ["powershell", "-Command", "(Get-WmiObject Win32_Processor).NumberOfCores"],
            text=True
        ).strip()
        cores = int(cores_str) if cores_str.isdigit() else 0
        
        # Obtener RAM total en GB
        ram_str = subprocess.check_output(
            ["powershell", "-Command", 
             "[math]::Round((Get-WmiObject Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)"],
            text=True
        ).strip()
        # Reemplazar coma por punto si es necesario (formato decimal)
        ram_str = ram_str.replace(',', '.')
        # Convertir a float, manejar errores
        try:
            ram_gb = float(ram_str)
        except ValueError:
            ram_gb = 0.0
        
        resultado["especificacion"] = f"{cpu_name}, {cores} núcleos, {ram_gb}GB RAM"
        
        # Evaluar CPU (consideramos suficiente si tiene al menos 4 núcleos y no es Celeron)
        if cores >= 4 and "celeron" not in cpu_name.lower():
            resultado["cpu_suficiente"] = True
        else:
            resultado["motivo"] += f"CPU limitada ({cpu_name}, {cores} núcleos). " # type: ignore
        
        # Evaluar RAM
        if ram_gb >= 16:
            resultado["ram_suficiente"] = True
            resultado["motivo"] += "RAM suficiente. " # type: ignore
        elif ram_gb >= 8:
            resultado["ram_suficiente"] = True
            resultado["motivo"] += "RAM justa (8GB). " # type: ignore
        else:
            resultado["motivo"] += f"RAM insuficiente ({ram_gb}GB). " # type: ignore
        
        # Decisión final
        if resultado["cpu_suficiente"] and resultado["ram_suficiente"]:
            resultado["recomendacion"] = "todos_los_modos"
        elif resultado["ram_suficiente"]:
            resultado["recomendacion"] = "llm_lento_permitido"
        else:
            resultado["recomendacion"] = "instantaneo_forzado"
        
    except Exception as e:
        resultado["motivo"] = f"Error detectando hardware: {e}"
    
    return resultado