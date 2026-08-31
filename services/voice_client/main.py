"""
AKIRA - Cliente de voz nativo (Windows)
Se conecta a api_service (Docker) para procesar comandos y conversación.

Procesa las peticiones al modelo de IA en un hilo aparte, para que la
escucha (Vosk) nunca se bloquee mientras el modelo está "pensando" una
respuesta. Así no se pierden frases dichas durante ese tiempo de espera.
"""

import queue
import threading
import time
import sounddevice as sd

from voice_recognition import VoiceRecognizer
from text_to_speech import TextToSpeech
from wake_word import WakeWordDetector
from akira_client import AkiraClient
from volume_ducker import VolumeDucker


class AkiraVoiceClient:
    """Cliente de voz que orquesta escucha, wake word, y comunicación con la API"""

    INACTIVITY_TIMEOUT = 15.0

    def __init__(self, api_url="http://localhost:8002"):
        self.audio_queue = queue.Queue()

        self.voice_recognizer = VoiceRecognizer()
        self.voice_recognizer.set_queue(self.audio_queue)

        self.tts = TextToSpeech()
        self.wake_detector = WakeWordDetector()
        self.akira_client = AkiraClient(api_url=api_url)
        self.volume_ducker = VolumeDucker(duck_level=0.2)

        self.last_processed_text = ""

        self._sleep_timer = None
        self._timer_lock = threading.Lock()

        # Bandera + lock para saber si hay una petición al modelo en curso.
        # Mientras es True, seguimos escuchando y encolando texto nuevo,
        # pero NO disparamos una segunda petición en paralelo.
        self._is_processing = False
        self._processing_lock = threading.Lock()

        self.voice_recognizer.set_activity_callback(self._on_voice_activity)

        # Permite que el reconocedor corte la transcripción en cuanto
        # aparece "akira" en el parcial, mientras está dormida -- así no
        # depende de esperar un resultado final que puede no llegar nunca
        # con audio de fondo continuo (TV, video sin pausas).
        self.voice_recognizer.set_wake_words(
            self.wake_detector.wake_words,
            lambda: self.wake_detector.is_awake,
        )

    def _on_voice_activity(self):
        if self.wake_detector.is_awake:
            self._start_sleep_timer()

    def _drain_audio_queue(self):
        """
        Vacía completamente la cola de audio pendiente, descartando
        cualquier texto que se haya acumulado ANTES de este momento
        (ruido de fondo, TV, video, lo que sea que se transcribió
        mientras Akira estaba dormida). Se usa justo al despertar, para
        que la conversación empiece limpia, sin arrastrar nada de antes.
        """
        discarded = []
        while not self.audio_queue.empty():
            try:
                discarded.append(self.audio_queue.get_nowait())
            except queue.Empty:
                break
        if discarded:
            print(f"🧹 Descartado audio previo a la activación: {discarded}")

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

    # ---------- Manejo del timer de inactividad ----------

    def _cancel_sleep_timer(self):
        with self._timer_lock:
            if self._sleep_timer is not None:
                self._sleep_timer.cancel()
                self._sleep_timer = None

    def _start_sleep_timer(self):
        self._cancel_sleep_timer()
        with self._timer_lock:
            self._sleep_timer = threading.Timer(
                self.INACTIVITY_TIMEOUT, self._sleep_by_inactivity
            )
            self._sleep_timer.daemon = True
            self._sleep_timer.start()

    def _sleep_by_inactivity(self):
        if not self.wake_detector.is_awake:
            return
        print("\n💤 Sin actividad por un rato. Akira vuelve a modo suspensión.\n")
        self.wake_detector.sleep()
        self.volume_ducker.restore()
        self._drain_audio_queue()

    def _sleep_now_after_command(self):
        self._cancel_sleep_timer()
        self.wake_detector.sleep()
        self.volume_ducker.restore()
        self._drain_audio_queue()
        print("\n💤 Comando procesado. Akira vuelve a modo suspensión.\n")

    # ---------- Procesamiento en hilo aparte ----------

    def _is_busy_processing(self):
        with self._processing_lock:
            return self._is_processing

    def _set_processing(self, value):
        with self._processing_lock:
            self._is_processing = value

    def _process_in_background(self, text):
        """
        Corre en su propio hilo: llama a la API (puede tardar segundos)
        sin bloquear el hilo principal de escucha/cola.
        """
        self._set_processing(True)
        try:
            print(f"\n{'=' * 60}\n👤 Tú: {text}\n{'=' * 60}")
            print("⏳ Analizando...")

            es_comando, mensaje = self.akira_client.process(text)

            if es_comando:
                print(f"\n{mensaje}")
                print("=" * 60)
                self.speak("Comando detectado. En producción se ejecutaría aquí.")
                self._sleep_now_after_command()
            else:
                self.speak(mensaje)
                self._start_sleep_timer()
                print("🎤 Escuchando...\n")
        finally:
            self._set_processing(False)

    # ---------- Loop principal ----------

    def process_audio(self):
        """Procesa el audio reconocido (hilo separado). Nunca se bloquea
        esperando al modelo de IA -- eso corre en su propio hilo aparte."""
        while True:
            text = self.audio_queue.get()

            if not text:
                continue

            # ===== MODO SUSPENSIÓN =====
            if not self.wake_detector.is_awake:
                if self.wake_detector.check_wake_word(text):
                    print(f"\n💬 'Akira' detectada. Activando...")

                    # Descartamos cualquier cosa acumulada en la cola ANTES
                    # de este instante (ruido, TV, video de fondo transcrito
                    # mientras estaba dormida).
                    self._drain_audio_queue()

                    # También descartamos lo que venía pegado a "akira" en
                    # la misma frase -- siempre pedimos el comando limpio
                    # después, para mantener el comportamiento simple y
                    # predecible en todos los casos.
                    self.wake_detector.wake_up()
                    self.volume_ducker.duck()
                    self.speak("Sí, dime", bypass_wake_check=True)
                    self._start_sleep_timer()
                    print("🔵 Akira activada, esperando tu comando...\n")
                else:
                    print(".", end="", flush=True)
                continue

            # ===== MODO ACTIVO =====
            if self.is_duplicate(text):
                continue

            if self.wake_detector.check_sleep_word(text):
                self._cancel_sleep_timer()
                print(f"\n{'=' * 60}\n👤 Tú: {text}\n{'=' * 60}")
                self.speak("Descansando, llámame cuando me necesites")
                self.wake_detector.sleep()
                self.volume_ducker.restore()
                self._drain_audio_queue()
                print("\n💤 Akira en modo suspensión (di 'Akira' para activar)\n")
                continue

            if text.lower() in ["salir", "adiós", "chao", "exit"]:
                print(f"\n{'=' * 60}\n👤 Tú: {text}\n{'=' * 60}")
                self.speak("Hasta luego")
                import os
                os._exit(0)

            # Si ya hay una petición en curso, esta frase se re-encola
            # para procesarse después, en vez de perderse o pisarse con
            # la que ya está en camino.
            if self._is_busy_processing():
                print(f"\n⏸️  Akira sigue pensando la respuesta anterior. "
                      f"Guardo esto para después: '{text}'")
                time.sleep(0.5)
                self.audio_queue.put(text)
                continue

            self._cancel_sleep_timer()

            # Disparamos el procesamiento en un hilo aparte: la escucha
            # sigue viva y la cola se sigue llenando mientras se espera
            # la respuesta del modelo.
            threading.Thread(
                target=self._process_in_background,
                args=(text,),
                daemon=True,
            ).start()

    def run(self):
        print("=" * 60)
        print("🎙️  ASISTENTE VIRTUAL AKIRA (cliente de voz)")
        print("=" * 60)
        print("🔵 Di 'Akira', 'Oye Akira' o 'Hey Akira' para activar")
        print("💤 Di 'Akira descansa' para suspender manualmente")
        print(f"⏱️  Se suspende sola tras {self.INACTIVITY_TIMEOUT:.0f}s sin actividad (en conversación)")
        print("⚡ Los comandos vuelven a suspensión de inmediato tras ejecutarse")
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
                self._cancel_sleep_timer()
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