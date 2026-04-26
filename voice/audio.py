import numpy as np
import threading
import warnings
import time
warnings.filterwarnings('ignore')

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    import warnings
    warnings.warn("librosa not available")

FRAME_DURATION_MS = 10
SAMPLE_RATE = 16000
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000)

class VoiceDetector:
    def __init__(self, threshold=0.008, aggressiveness=3):
        self.threshold = threshold
        self.aggressiveness = aggressiveness
        self.energy_history = []
        self.history_size = 15
        self.speech_frames = 0
        self.silence_frames = 0
        self.min_speech_frames = 1
        self.min_silence_frames = 2
        self.is_speaking = False
    
    def detect(self, audio_bytes):
        if len(audio_bytes) < 256:
            return False
        
        audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        energy = np.sqrt(np.mean(audio ** 2))
        
        self.energy_history.append(energy)
        if len(self.energy_history) > self.history_size:
            self.energy_history.pop(0)
        
        avg_energy = np.mean(self.energy_history)
        dynamic_threshold = max(self.threshold, avg_energy * 0.25)
        
        is_speech = energy > dynamic_threshold
        
        if is_speech:
            self.silence_frames = 0
            self.speech_frames += 1
            if self.speech_frames >= self.min_speech_frames:
                self.is_speaking = True
        else:
            self.speech_frames = 0
            self.silence_frames += 1
            if self.silence_frames >= self.min_silence_frames:
                self.is_speaking = False
        
        return is_speech
    
    def detect_instant(self, audio_bytes):
        if len(audio_bytes) < 256:
            return False
        
        audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        energy = np.sqrt(np.mean(audio ** 2))
        
        return energy > self.threshold
    
    def get_energy(self, audio_bytes):
        audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        return np.sqrt(np.mean(audio ** 2))

class NoiseReducer:
    def __init__(self):
        self.noise_profile = None
        self.frame_count = 0
    
    def process(self, audio_bytes):
        if len(audio_bytes) < 512:
            return audio_bytes
        
        audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        
        try:
            fft = np.fft.rfft(audio)
            magnitude = np.abs(fft)
            phase = np.angle(fft)
            
            if self.noise_profile is None:
                self.noise_profile = magnitude.copy()
                self.frame_count = 1
            else:
                alpha = 0.95
                self.noise_profile = alpha * self.noise_profile + (1 - alpha) * magnitude
                self.frame_count += 1
            
            if self.frame_count < 10:
                return audio_bytes
            
            noise_floor = self.noise_profile[:len(magnitude)]
            factor = 0.4
            cleaned_mag = np.maximum(magnitude - noise_floor * factor, magnitude * 0.15)
            cleaned = cleaned_mag * np.exp(1j * phase)
            result = np.fft.irfft(cleaned, len(audio))
            
            return (result * 32767).astype(np.int16).tobytes()
        except:
            return audio_bytes

class AudioPipeline:
    def __init__(self):
        self.vad = VoiceDetector(threshold=0.006, aggressiveness=3)
        self.noise_reducer = NoiseReducer()
        self.mic_enabled = True
        self.muted = False
        self.processed_frames = 0
        self.skipped_frames = 0
    
    def process(self, audio_bytes):
        if not self.mic_enabled or self.muted:
            return audio_bytes
        
        is_speech = self.vad.detect(audio_bytes)
        
        if is_speech:
            self.processed_frames += 1
            cleaned = self.noise_reducer.process(audio_bytes)
            return cleaned
        else:
            self.skipped_frames += 1
        
        return None
    
    def detect_interrupt(self, audio_bytes):
        if not self.mic_enabled or self.muted:
            return False
        return self.vad.detect_instant(audio_bytes)
    
    def mute(self):
        self.muted = True
        self.mic_enabled = False
    
    def unmute(self):
        self.muted = False
        self.mic_enabled = True
    
    def enable(self):
        self.mic_enabled = True
    
    def disable(self):
        self.mic_enabled = False
    
    def get_energy(self, audio_bytes):
        return self.vad.get_energy(audio_bytes)
    
    def is_speech_active(self):
        return self.vad.is_speaking

pipeline = AudioPipeline()