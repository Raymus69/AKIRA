"""
Servicio de API - AKIRA
Recibe mensajes del usuario, clasifica intención con spaCy,
y si es conversación, delega al servicio de IA (ai_service).
"""

from fastapi import FastAPI
from pydantic import BaseModel
import httpx
import os

from modules.intent_recognition import IntentRecognizer

app = FastAPI(title="AKIRA - Servicio de API")

# URL del servicio de IA - en Docker Compose usaremos el nombre del servicio,
# no localhost, ya que cada contenedor tiene su propia red interna
AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8001")

MODEL_PATH = os.getenv("SPACY_MODEL_PATH", "/app/models/spacy_akira_ner")
# MODEL_PATH = os.getenv("SPACY_MODEL_PATH", "/app/models/spacy_akira_ner")

intent_recognizer = IntentRecognizer(model_path=MODEL_PATH)


class MessageRequest(BaseModel):
    text: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "spacy_disponible": intent_recognizer.disponible,
    }


@app.post("/process")
async def process_message(request: MessageRequest):
    """
    Punto de entrada principal: recibe texto del usuario,
    decide si es comando o conversación, y responde acorde.
    """
    # PASO 1: intentar clasificar con spaCy (rápido)
    if intent_recognizer.disponible:
        intent_data = intent_recognizer.recognize(request.text)

        if intent_data:
            # Es un comando detectado
            command_output = intent_recognizer.format_command_output(intent_data)
            return {
                "tipo": "comando",
                "intent": intent_data["intent"],
                "confidence": intent_data["confidence"],
                "entities": intent_data["entities"],
                "mensaje": command_output,
            }

    # PASO 2: es conversación -> delegar al servicio de IA
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{AI_SERVICE_URL}/generate",
                json={"prompt": request.text},
            )
            response.raise_for_status()
            ai_response = response.json()["response"]
        except httpx.HTTPError as e:
            return {
                "tipo": "error",
                "mensaje": f"No se pudo contactar al servicio de IA: {str(e)}",
            }

    return {
        "tipo": "conversacion",
        "mensaje": ai_response,
    }
