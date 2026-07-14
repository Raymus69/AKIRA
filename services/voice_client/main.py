"""
AKIRA - Cliente de voz nativo (Windows)
Se conecta a api_service (Docker) para procesar comandos y conversación.
"""

import queue
import threading
import time
import sounddevice as sd

from voice_recognition import VoiceRecognizer
from text_to_speech import TextToSpeech
from wake_word import WakeWordDetector
from akira_client import AkiraClient


class AkiraVoiceClient:
    """Cliente de voz que orquesta escucha, wake word, y comunicación con la API"""

    def __init__(self, api_url="http://localhost:8002"):
        self.audio_queue = queue.Queue()

        self.voice_recognizer = VoiceRecognizer()
        self.voice_recognizer.set_queue(self.audio_queue)

        self.tts = TextToSpeech()
        self.wake_detector = WakeWordDetector()
        self.akira_client = AkiraClient(api_url=api_url)

        self.last_processed_text = ""

    def is_duplicate(self, text):
        if text == self.last_processed_text:
            return True
        self.last_processed_text = text
        return False

    def speak(self, text, bypass_wake_check=False):
        if not self.wake_detector.is_awake and not bypass_wake_check:
            return

        self.voice_recognizer.pause_listening()
        self.tts.speak(text)
        self.voice_recognizer.resume_listening()

    def process_audio(self):
        """Procesa el audio reconocido (hilo separado)"""
        while True:
            text = self.audio_queue.get()

            if not text:
                continue

            # ===== MODO SUSPENSIÓN =====
            if not self.wake_detector.is_awake:
                if self.wake_detector.check_wake_word(text):
                    print(f"\n💬 Detectado: {text}")
                    print("🔵 Activando Akira...\n")

                    self.wake_detector.wake_up()
                    self.speak("Sí, dime", bypass_wake_check=True)

                    remaining_text = self.wake_detector.remove_wake_word(text)
                    if remaining_text and len(remaining_text) > 3:
                        time.sleep(0.3)
                        self.audio_queue.put(remaining_text)
                else:
                    print(".", end="", flush=True)
                continue

            # ===== MODO ACTIVO =====
            if self.is_duplicate(text):
                continue

            if self.wake_detector.check_sleep_word(text):
                print(f"\n{'=' * 60}\n👤 Tú: {text}\n{'=' * 60}")
                self.speak("Descansando, llámame cuando me necesites")
                self.wake_detector.sleep()
                print("\n💤 Akira en modo suspensión (di 'Akira' para activar)\n")
                continue

            if text.lower() in ["salir", "adiós", "chao", "exit"]:
                print(f"\n{'=' * 60}\n👤 Tú: {text}\n{'=' * 60}")
                self.speak("Hasta luego")
                import os
                os._exit(0)

            # ===== PROCESAR CON LA API (comando o conversación) =====
            print(f"\n{'=' * 60}\n👤 Tú: {text}\n{'=' * 60}")
            print("⏳ Analizando...")

            es_comando, mensaje = self.akira_client.process(text)

            if es_comando:
                print(f"\n{mensaje}")
                print("=" * 60)
                self.speak("Comando detectado. En producción se ejecutaría aquí.")
            else:
                self.speak(mensaje)

            print("🎤 Escuchando...\n")

    def run(self):
        print("=" * 60)
        print("🎙️  ASISTENTE VIRTUAL AKIRA (cliente de voz)")
        print("=" * 60)
        print("🔵 Di 'Akira', 'Oye Akira' o 'Hey Akira' para activar")
        print("💤 Di 'Akira descansa' para suspender")
        print("⚙️  'salir', 'adiós' o 'chao' para terminar")
        print("=" * 60)
        print("\n💤 Akira en modo suspensión")
        print("💬 Di 'Akira' cuando necesites ayuda...\n")

        processor_thread = threading.Thread(target=self.process_audio, daemon=True)
        processor_thread.start()

        with self.voice_recognizer.start_stream():
            try:
                while True:
                    sd.sleep(100)
            except KeyboardInterrupt:
                print("\n\n👋 ¡Hasta luego!")


def main():
    try:
        client = AkiraVoiceClient(api_url="http://localhost:8002")
        client.run()
    except FileNotFoundError as e:
        print(f"\n❌ ERROR: Archivo no encontrado")
        print(f"Detalles: {e}")
        print("\n📋 Verifica que tengas el modelo Vosk en: models/vosk-model-small-es-0.42")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
