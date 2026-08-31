"""
Módulo de detección de palabra de activación (Wake Word)
"""


class WakeWordDetector:
    """Detecta palabras de activación y desactivación"""

    def __init__(self, wake_words=None, sleep_words=None):
        self.wake_words = wake_words or [
            "akira",
            "akira.",
            "oye akira",
            "hola akira",
            "hey akira",
            "aquira",
            "aqui era",
            "kira",
            "aquí era"
        ]

        self.sleep_words = sleep_words or [
            "akira descansa",
            "descansa",
            "duerme",
            "suspender",
            "modo suspensión"
        ]

        self.is_awake = False
        self.wake_sound_played = False

    def check_wake_word(self, text):
        text_lower = text.lower().strip()
        for wake_word in self.wake_words:
            if wake_word in text_lower:
                return True
        return False

    def check_sleep_word(self, text):
        text_lower = text.lower().strip()
        for sleep_word in self.sleep_words:
            if sleep_word in text_lower:
                return True
        return False

    def _find_wake_word_position(self, text_lower):
        """
        Encuentra la posición (índice) donde termina la wake word más
        tardía encontrada en el texto. Si hay varias wake words o la
        palabra aparece varias veces, usamos la ÚLTIMA aparición --
        así, en una frase larga con ruido, nos quedamos con lo que
        viene después de la mención más reciente de 'akira'.
        """
        best_end_position = -1

        for wake_word in self.wake_words:
            start = text_lower.rfind(wake_word)
            if start != -1:
                end = start + len(wake_word)
                if end > best_end_position:
                    best_end_position = end

        return best_end_position

    def remove_wake_word(self, text):
        """
        Extrae SOLO el texto que viene DESPUÉS de la wake word.
        Todo lo que aparece ANTES de "akira" se descarta por completo,
        ya que probablemente sea ruido de fondo, TV, o conversación
        ajena que no iba dirigida al asistente.

        Ejemplo:
          "años hace quince akira enciende las luces"
          -> se descarta "años hace quince", se conserva "enciende las luces"
        """
        text_lower = text.lower()
        end_position = self._find_wake_word_position(text_lower)

        if end_position == -1:
            # No debería pasar si check_wake_word ya confirmó que existe,
            # pero por seguridad devolvemos el texto completo sin tocar
            return text.strip()

        # Nos quedamos solo con lo que viene DESPUÉS de la wake word
        remainder = text[end_position:].strip()
        return remainder

    def wake_up(self):
        self.is_awake = True
        self.wake_sound_played = False

    def sleep(self):
        self.is_awake = False
        self.wake_sound_played = False

    def get_state(self):
        return "despierto" if self.is_awake else "dormido"

    def add_wake_word(self, word):
        if word.lower() not in self.wake_words:
            self.wake_words.append(word.lower())

    def add_sleep_word(self, word):
        if word.lower() not in self.sleep_words:
            self.sleep_words.append(word.lower())