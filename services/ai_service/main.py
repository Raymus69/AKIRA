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

SYSTEM_PROMPT = """Eres Akira, un asistente de IA directo y preciso.
- Respondes siempre en español
- Respuestas breves: 1-2 oraciones
- Te diriges al usuario como "Señor"
- Sin rodeos ni relleno innecesario"""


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
    """Genera una respuesta a partir de un prompt, usando el formato de chat de Llama"""
    # Usamos el formato de chat nativo de Llama 3.2 (mejor que texto plano)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": request.prompt},
    ]

    response = llm.create_chat_completion(
        messages=messages,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
        stop=["Usuario:", "\n\n"],
    )
    text = response["choices"][0]["message"]["content"].strip()
    return {"response": text}