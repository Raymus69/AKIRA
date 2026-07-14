"""
Sistema de reconocimiento de intenciones con SpaCy
Clasifica comandos y extrae entidades automáticamente
"""

import spacy
from typing import Dict, Optional
import re


class IntentRecognizer:
    """Reconocedor de intenciones ultra rápido con SpaCy + NER"""

    def __init__(self, model_path="models/spacy_akira_ner"):
        """
        Inicializa el reconocedor

        Args:
            model_path: Ruta al modelo entrenado de SpaCy
        """
        self.disponible = False
        self.nlp = None

        try:
            print("🔄 Cargando modelo de clasificación SpaCy...")
            self.nlp = spacy.load(model_path)
            print("✅ Clasificador de comandos cargado")
            self.disponible = True
        except Exception as e:
            print(f"⚠️ SpaCy no disponible: {e}")
            print("   Se usará solo el modelo conversacional")

        # Umbral de confianza
        self.confidence_threshold = 0.9

    def recognize(self, text: str) -> Optional[Dict]:
        """
        Reconoce intent + extrae entidades

        Returns:
            {
                "intent": "remind",
                "confidence": 0.95,
                "entities": {
                    "tarea": "lavar la ropa",
                    "dia": "mañana"
                }
            }
            o None si no reconoce o es conversación
        """
        if not self.disponible:
            return None

        # Clasificar con SpaCy
        doc = self.nlp(text)

        # Obtener intent con mayor score
        pred_intent = max(doc.cats, key=doc.cats.get)
        confidence = doc.cats[pred_intent]

        # Verificar confianza
        if confidence < self.confidence_threshold:
            return None

        # Si es conversación, retornar None (usar IA grande)
        if pred_intent == "smalltalk":
            return None

        # Extraer entidades del NER
        entities = {}
        for ent in doc.ents:
            entity_key = self._map_entity_label(ent.label_)
            entities[entity_key] = ent.text

        # Post-procesar entidades
        entities = self._post_process_entities(entities)

        return {
            "intent": pred_intent,
            "confidence": confidence,
            "entities": entities
        }

    def _map_entity_label(self, label: str) -> str:
        """Mapea labels de SpaCy a nombres amigables"""
        mapping = {
            "TASK": "tarea",
            "DIA": "dia",
            "HORA": "hora",
            "DURATION": "tiempo",
            "GENERO": "genero",
            "ARTISTA": "artista",
            "APP": "nombre",
            "QUERY": "busca",
        }
        return mapping.get(label, label.lower())

    def _post_process_entities(self, entities: Dict) -> Dict:
        """Limpia y normaliza entidades"""

        # Normalizar horas
        if "hora" in entities:
            entities["hora"] = self._normalize_hora(entities["hora"])

        # Normalizar días
        if "dia" in entities:
            dia = entities["dia"].lower()
            normalizaciones = {
                "miercoles": "miércoles",
                "sabado": "sábado",
                "manana": "mañana"
            }
            entities["dia"] = normalizaciones.get(dia, dia)

        # Limpiar queries de búsqueda
        if "busca" in entities:
            query = entities["busca"]
            query = query.replace("qué es", "").replace("que es", "").strip()
            entities["busca"] = query

        return entities

    def _normalize_hora(self, hora_text: str) -> str:
        """Normaliza formato de hora"""
        hora_text = hora_text.lower()

        match = re.search(r'(\d{1,2})(?::(\d{2}))?', hora_text)
        if not match:
            return hora_text

        hora = match.group(1)
        minutos = match.group(2) or "00"

        # Determinar AM/PM
        if any(word in hora_text for word in ["mañana", "am"]):
            return f"{hora}:{minutos}am"
        elif any(word in hora_text for word in ["tarde", "pm"]):
            return f"{hora}:{minutos}pm"
        elif "noche" in hora_text:
            return f"{hora}:{minutos}pm"
        else:
            return f"{hora}:{minutos}"

    def format_command_output(self, intent_data: Dict) -> str:
        """
        Formatea la salida del comando para mostrar

        Args:
            intent_data: Datos del intent reconocido

        Returns:
            str: Mensaje formateado para mostrar
        """
        intent = intent_data["intent"]
        confidence = intent_data["confidence"]
        entities = intent_data["entities"]

        # Mapeo de intents a nombres en español
        intent_names = {
            "turn_on_light": "Encender luz",
            "turn_off_light": "Apagar luz",
            "play_music": "Reproducir música",
            "pause_music": "Pausar música",
            "next_song": "Siguiente canción",
            "previous_song": "Canción anterior",
            "open_youtube": "Abrir YouTube",
            "open_app": "Abrir aplicación",
            "volume_up": "Subir volumen",
            "volume_down": "Bajar volumen",
            "mute": "Silenciar",
            "web_search": "Búsqueda web",
            "ask_time": "Consultar tiempo",
            "remind": "Recordatorio",
        }

        intent_name = intent_names.get(intent, intent)

        # Construir mensaje
        output = f"🎯 COMANDO DETECTADO: {intent_name}\n"
        output += f"📊 Confianza: {confidence:.1%}\n"

        if entities:
            output += f"📋 Parámetros:\n"
            for key, value in entities.items():
                output += f"   • {key}: {value}\n"

        return output

