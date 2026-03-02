import sys
import math

class _VolumeStrategy:
    def get_volume(self) -> float:
        raise NotImplementedError
    
    def set_volume(self, level: float) -> None:
        raise NotImplementedError
    
class _WindowsStrategy(_VolumeStrategy):
    def __init__(self):
        from pycaw.pycaw import AudioUtilities

        device = AudioUtilities.GetSpeakers()
        # Versões novas do pycaw expõem EndpointVolume diretamente no AudioDevice
        # Não precisa mais de .Activate() + .QueryInterface()
        self._volume = device.EndpointVolume
        
    def get_volume(self) -> float:
        return self._volume.GetMasterVolumeLevelScalar()
    
    def set_volume(self, level: float) -> float:
        level = max(0.0, min(1.0, level))
        self._volume.SetMasterVolumeLevelScalar(level, None)
        
class _MacOSStrategy(_VolumeStrategy):
    def get_volume(self):
        import subprocess
        result = subprocess.run(
            ["osascript", "-e", "output volume of (get volume settings)"],
            capture_output=True, text=True, check=True
        )
        return int(result.stdout.strip() / 100.0)
        
    def set_volume(self, level: float) -> None:
        import subprocess
        level_int = int(max(0.0, min(1.0, level)) * 100)
        subprocess.run(
            ["osascript", "-e", f"set volume output volume {level_int}"],
            check=True
        )

class _LinuxStrategy(_VolumeStrategy):
    def __init__(self):
        import pulsectl
        self._pulse = pulsectl.Puls("touchless-midia")
    
    def _get_sink(self):
        import pulsectl
        sinks = self._pulse.sink_list()
        if not sinks:
            raise RuntimeError("Nenhum sink PulseAudio encontrado.")
        return sinks[0]
    
    def get_volume(self) -> float:
        sink = self._get_sink()
        return min(sink.volume.value_flat, 1.0)
    
    def set_volume(self, level: float) -> None:
        import pulsectl
        level = max(0.0, min(1.0, level))
        sink = self._get_sink()
        self._pulse.volume_set_all_chans(sink, level)

class VolumeController:
    _NEUTRAL = 0.10
    _SPEED = 0.01
    
    def __init__(self):
        self._strategy = self._detect_strategy()
        self._current_volume = self._strategy.get_volume()
        
    @staticmethod
    def _detect_strategy() -> _VolumeStrategy:
        if sys.platform == "win32":
            return _WindowsStrategy()
        elif sys.platform == "darwin":
            return _MacOSStrategy()
        else:
            return _LinuxStrategy()
    
    def adjust_from_pinch(self, pinch_value: float) -> float:
        delta = (pinch_value - self._NEUTRAL) * self._SPEED * 10
        self._current_volume = max(0.0, min(1.0, self._current_volume + delta))
        self._strategy.set_volume(self._current_volume)
        return self._current_volume
    
    def get_volume(self) -> float:
        return self._current_volume