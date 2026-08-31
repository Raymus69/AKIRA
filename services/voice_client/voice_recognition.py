"""
Modulo de reconocimiento de voz usando Vosk
"""

import json
import sounddevice as sd
from vosk import Model, KaldiRecognizer


class VoiceRecognizer:
    """Maneja el reconocimiento de voz en tiempo real"""

    def __init__(
        self,
        model_path="models/vosk-model-small-es-0.42",
        sample_rate=16000,
        block_size=16000,
        channels=1,
    ):
        print("Cargando modelo de voz Vosk...")
        self.model = Model(model_path)
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.channels = channels
        self.recognizer = KaldiRecognizer(self.model, self.sample_rate)
        print("Vosk cargado")

        self.audio_queue = None
        self.is_listening = True
        self.on_activity = None
        self.wake_words = []
        self.is_awake_check = None

    def set_queue(self, queue):
        self.audio_queue = queue

    def set_activity_callback(self, callback):
        """
        Registra una funcion que se llama cada vez que se detecta voz,
        incluso transcripcion PARCIAL (antes de que termine la frase).
        """
        self.on_activity = callback

    def set_wake_words(self, wake_words, is_awake_check):
        """
        Configura las palabras de activacion y una funcion que indica si
        el asistente ya esta despierto. Esto permite CORTAR la
        transcripcion de Vosk en cuanto aparece la wake word en el
        PARCIAL, en vez de esperar a que Vosk considere terminada la
        frase (lo cual puede no pasar nunca si el audio de fondo es
        continuo, como un video o TV sin pausas claras de silencio).
        """
        self.wake_words = [w.lower() for w in wake_words]
        self.is_awake_check = is_awake_check

    def pause_listening(self):
        self.is_listening = False

    def resume_listening(self):
        self.is_listening = True
        self.recognizer.Reset()

    def audio_callback(self, indata, frames, time_info, status):
        if not self.is_listening:
            return

        if status:
            print(f"Aviso de audio: {status}")

        data = bytes(indata)

        if self.on_activity:
            self.on_activity()

        if self.recognizer.AcceptWaveform(data):
            result = json.loads(self.recognizer.Result())
            texto = result.get("text", "").strip()

            if texto and self.audio_queue:
                self.audio_queue.put(texto)
        else:
            partial = json.loads(self.recognizer.PartialResult())
            texto_parcial = partial.get("partial", "")
            if texto_parcial:
                print(f"\rEscuchando: {texto_parcial}                    ", end="")

                # Si está dormida y la wake word aparece en el parcial,
                # cortamos la transcripción AQUÍ MISMO -- así no dependemos
                # de que Vosk considere terminada la frase (lo cual puede
                # no pasar nunca con audio de fondo continuo, como TV/video
                # sin pausas claras). Solo hacemos Reset(), rápido y sin
                # bloqueos; el resto de la lógica (hablar, bajar volumen)
                # sigue pasando en el hilo principal como siempre, no aquí.
                if (
                    self.is_awake_check is not None
                    and not self.is_awake_check()
                    and self.wake_words
                ):
                    texto_lower = texto_parcial.lower()
                    if any(w in texto_lower for w in self.wake_words):
                        if self.audio_queue:
                            self.audio_queue.put(texto_parcial)
                        self.recognizer.Reset()

    def start_stream(self):
        return sd.RawInputStream(
            samplerate=self.sample_rate,
            blocksize=self.block_size,
            dtype='int16',
            channels=self.channels,
            callback=self.audio_callback
        )