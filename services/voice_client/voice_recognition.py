"""
Módulo de reconocimiento de voz usando Vosk
"""

import json
import sounddevice as sd
from vosk import Model, KaldiRecognizer


class VoiceRecognizer:
    """Maneja el reconocimiento de voz en tiempo real"""

    def __init__(self, model_path="models/vosk-model-small-es-0.42", sample_rate=16000, block_size=8000, channels=1):
        print("🔄 Cargando modelo de voz Vosk...")
        self.model = Model(model_path)
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.channels = channels
        self.recognizer = KaldiRecognizer(self.model, self.sample_rate)
        print("✅ Vosk cargado")

        self.audio_queue = None
        self.is_listening = True

    def set_queue(self, queue):
        self.audio_queue = queue

    def pause_listening(self):
        self.is_listening = False

    def resume_listening(self):
        self.is_listening = True
        self.recognizer.Reset()

    def audio_callback(self, indata, frames, time_info, status):
        if not self.is_listening:
            return

        if status:
            print(f"⚠️ {status}")

        data = bytes(indata)

        if self.recognizer.AcceptWaveform(data):
            result = json.loads(self.recognizer.Result())
            texto = result.get("text", "").strip()

            if texto and self.audio_queue:
                self.audio_queue.put(texto)
        else:
            partial = json.loads(self.recognizer.PartialResult())
            texto_parcial = partial.get("partial", "")
            if texto_parcial:
                print(f"\r💬 Escuchando: {texto_parcial}                    ", end="", flush=True)

    def start_stream(self):
        return sd.RawInputStream(
            samplerate=self.sample_rate,
            blocksize=self.block_size,
            dtype='int16',
            channels=self.channels,
            callback=self.audio_callback
        )
