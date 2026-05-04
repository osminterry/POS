from sentence_transformers import SentenceTransformer
import os

# Ruta donde quieres guardar el modelo
ruta = r'D:\TRABAJO\POS\instalador\ollama\models\all-MiniLM-L6-v2'

os.makedirs(ruta, exist_ok=True)

print("Descargando modelo...")
model = SentenceTransformer('all-MiniLM-L6-v2')
model.save(ruta)
print(f"Modelo guardado en {ruta}")