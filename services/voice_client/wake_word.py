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

    def remove_wake_word(self, text):
        text_lower = text.lower()
        for wake_word in self.wake_words:
            if wake_word in text_lower:
                text = text.replace(wake_word, "")
                text = text.replace(wake_word.title(), "")
                text = text.replace(wake_word.upper(), "")
        return text.strip()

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
