"""
Servicio de IA - AKIRA
Versión mínima de prueba: carga el modelo y expone un endpoint simple.
"""

from fastapi import FastAPI
from pydantic import BaseModel
from llama_cpp import Llama
import os

app = FastAPI(title="AKIRA - Servicio de IA")

MODEL_PATH = os.getenv("MODEL_PATH", "/app/models/Llama-3.2-1B-Instruct-Q4_K_M.gguf")

# Cargamos el modelo UNA sola vez al iniciar el contenedor
print(f"🔄 Cargando modelo desde: {MODEL_PATH}")
llm = Llama(
    model_path=MODEL_PATH,
    n_ctx=768,
    n_threads=4,       # ajustaremos según núcleos reales más adelante
    n_gpu_layers=0,
    verbose=False,
    n_batch=256,
)
print("✅ Modelo cargado correctamente")


class PromptRequest(BaseModel):
    prompt: str
    max_tokens: int = 80
    temperature: float = 0.5


@app.get("/health")
def health():
    """Endpoint simple para confirmar que el servicio está vivo"""
    return {"status": "ok", "model_loaded": True}


@app.post("/generate")
def generate(request: PromptRequest):
    """Genera una respuesta a partir de un prompt"""
    response = llm(
        request.prompt,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
        stop=["Usuario:", "\n\n"],
        echo=False,
    )
    text = response["choices"][0]["text"].strip()
    return {"response": text}
