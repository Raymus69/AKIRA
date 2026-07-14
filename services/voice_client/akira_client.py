"""
Cliente HTTP para comunicarse con api_service (Docker)
Reemplaza al antiguo ConversationManager + AIModel locales
"""

import requests


class AkiraClient:
    """Cliente que envía texto a api_service y recibe la respuesta"""

    def __init__(self, api_url="http://localhost:8002"):
        self.api_url = api_url

    def process(self, text):
        """
        Envía texto a api_service y devuelve la respuesta

        Args:
            text (str): Texto del usuario

        Returns:
            tuple: (es_comando: bool, mensaje: str)
        """
        try:
            response = requests.post(
                f"{self.api_url}/process",
                json={"text": text},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            es_comando = data["tipo"] == "comando"
            mensaje = data["mensaje"]

            return es_comando, mensaje

        except requests.exceptions.RequestException as e:
            return False, f"No pude conectar con Akira: {e}"
