"""
Control de volumen del sistema (ducking) usando pycaw.
Baja el volumen mientras Akira escucha, para mejorar la deteccion de voz
sobre musica/audio de fondo, y lo restaura despues.
"""

import os
from pycaw.pycaw import AudioUtilities


class VolumeDucker:
    """Baja y restaura el volumen del sistema (ducking) al escuchar"""

    def __init__(self, duck_level=0.2, exclude_own_process=True):
        """
        Args:
            duck_level (float): volumen (0.0 a 1.0) a usar mientras Akira escucha.
            exclude_own_process (bool): si True, baja el volumen POR APLICACION,
                                         dejando intacto el proceso de Python que
                                         corre Akira (para que su propia voz no
                                         se vea afectada). Si False, baja el
                                         volumen maestro del sistema (mas simple,
                                         pero afecta tambien a Akira).
        """
        self.duck_level = duck_level
        self.exclude_own_process = exclude_own_process
        self._own_pid = os.getpid()

        self._previous_master_volume = None
        self._master_volume_interface = self._get_master_volume_interface()

        self._previous_session_volumes = {}

    def _get_master_volume_interface(self):
        try:
            device = AudioUtilities.GetSpeakers()
            return device.EndpointVolume
        except Exception as e:
            print(f"Error al acceder al control de volumen: {e}")
            return None

    def duck(self):
        """Baja el volumen, excluyendo el proceso propio si esta configurado"""
        if self.exclude_own_process:
            self._duck_by_session()
        else:
            self._duck_master()

    def restore(self):
        """Restaura el volumen al nivel que tenia antes de duck()"""
        if self.exclude_own_process:
            self._restore_by_session()
        else:
            self._restore_master()

    # ---------- Modo: volumen maestro (afecta todo, incluida Akira) ----------

    def _duck_master(self):
        if self._master_volume_interface is None:
            return
        try:
            self._previous_master_volume = self._master_volume_interface.GetMasterVolumeLevelScalar()
            if self._previous_master_volume > self.duck_level:
                self._master_volume_interface.SetMasterVolumeLevelScalar(self.duck_level, None)
        except Exception as e:
            print(f"Error al bajar volumen maestro: {e}")

    def _restore_master(self):
        if self._master_volume_interface is None or self._previous_master_volume is None:
            return
        try:
            self._master_volume_interface.SetMasterVolumeLevelScalar(self._previous_master_volume, None)
        except Exception as e:
            print(f"Error al restaurar volumen maestro: {e}")
        finally:
            self._previous_master_volume = None

    # ---------- Modo: por aplicacion (excluye el proceso propio) ----------

    def _duck_by_session(self):
        try:
            sessions = AudioUtilities.GetAllSessions()
        except Exception as e:
            print(f"Error al listar sesiones de audio: {e}")
            return

        self._previous_session_volumes = {}

        for session in sessions:
            if session.Process is None:
                continue

            pid = session.Process.pid

            # No tocar el propio proceso de Akira, para que su voz no baje
            if pid == self._own_pid:
                continue

            try:
                volume_control = session.SimpleAudioVolume
                current = volume_control.GetMasterVolume()
                self._previous_session_volumes[pid] = current

                if current > self.duck_level:
                    volume_control.SetMasterVolume(self.duck_level, None)
            except Exception:
                # Algunas sesiones del sistema pueden no permitir esto, se ignoran
                continue

    def _restore_by_session(self):
        try:
            sessions = AudioUtilities.GetAllSessions()
        except Exception as e:
            print(f"Error al listar sesiones de audio: {e}")
            return

        for session in sessions:
            if session.Process is None:
                continue

            pid = session.Process.pid
            if pid not in self._previous_session_volumes:
                continue

            try:
                volume_control = session.SimpleAudioVolume
                volume_control.SetMasterVolume(self._previous_session_volumes[pid], None)
            except Exception:
                continue

        self._previous_session_volumes = {}