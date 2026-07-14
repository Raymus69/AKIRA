"""
Módulo de síntesis de voz usando pyttsx3
"""

import pyttsx3
import time


class TextToSpeech:
    """Maneja la conversión de texto a voz"""

    def __init__(self, rate=190, volume=1.0, silence_after=0.1):
        print("✅ Motor de voz: Se inicializará cuando sea necesario")
        self.rate = rate
        self.volume = volume
        self.silence_after = silence_after

    def speak(self, text):
        print(f"\n🤖 Asistente: {text}\n")

        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', self.rate)
            engine.setProperty('volume', self.volume)

            voices = engine.getProperty('voices')
            if len(voices) > 0:
                spanish_voice = voices[0].id
                for v in voices:
                    if "spanish" in v.name.lower() or "es" in v.name.lower():
                        spanish_voice = v.id
                        break
                engine.setProperty('voice', spanish_voice)

            engine.say(text)
            engine.runAndWait()
            del engine

            time.sleep(self.silence_after)

        except Exception as e:
            print(f"⚠️ Error en síntesis de voz: {e}")

    def set_rate(self, rate):
        self.rate = rate

    def set_volume(self, volume):
        self.volume = volume
