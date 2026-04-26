import sounddevice as sd
import queue
import json
from vosk import Model, KaldiRecognizer
import os
import numpy as np
import threading

FRAME_DURATION_MS = 10
SAMPLE_RATE = 16000
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000)

try:
    import librosa
    HAS_LIBrosa = True
except:
    HAS_LIBrosa = False

class VoiceInput:
    def __init__(self, model_path, device_id=0, samplerate=16000):
        self.model_path = model_path
        self.device_id = device_id
        self.samplerate = samplerate
        self.device_actual_sr = 44100
        self.model = None
        self.recognizer = None
        self.q = queue.Queue()
        self.is_listening = False
        self.audio_pipeline = None
        self.mic_enabled = True
        self.last_speech_time = 0
        self.speech_buffer = []
        self.buffer_lock = threading.Lock()
        self._init_pipeline()
    
    def _init_pipeline(self):
        try:
            from voice.audio import AudioPipeline, pipeline as audio_pipeline
            self.audio_pipeline = audio_pipeline
        except Exception as e:
            print(f"Pipeline init failed: {e}")
            self.audio_pipeline = None
    
    def load_model(self):
        if not os.path.exists(self.model_path):
            return False, f"Model not found at {self.model_path}"
        
        try:
            self.model = Model(self.model_path)
            self.recognizer = KaldiRecognizer(self.model, self.samplerate)
            return True, "Model loaded successfully"
        except Exception as e:
            return False, f"Model load error: {e}"
    
    def _callback(self, indata, frames, time_info, status):
        if status:
            print(f"[Audio] Status: {status}")
        
        audio_bytes = bytes(indata)
        print(f"[Callback] Got {len(audio_bytes)} bytes, frames={frames}")
        
        if self.device_actual_sr != 16000 and HAS_LIBrosa:
            audio = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            try:
                audio = librosa.resample(audio, orig_sr=self.device_actual_sr, target_sr=16000)
                audio_bytes = (audio * 32767).astype(np.int16).tobytes()
            except:
                pass
        
        self.q.put(audio_bytes)
    
    def _silence_since_last(self):
        if self.audio_pipeline and self.audio_pipeline.is_speech_active():
            return False
        return True
    
    def get_audio_data(self, timeout=0.1):
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_audio_chunk(self):
        try:
            return self.q.get(timeout=0.05)
        except queue.Empty:
            return None
    
    def recognize(self, audio_data):
        if not self.recognizer or audio_data is None:
            return None
        
        if self.recognizer.AcceptWaveform(audio_data):
            result = json.loads(self.recognizer.Result())
            return result.get("text", "").strip()
        return None
    
    def recognize_streaming(self, audio_chunk):
        if not self.recognizer or audio_chunk is None:
            return None
        
        if self.recognizer.AcceptWaveform(audio_chunk):
            result = json.loads(self.recognizer.Result())
            return result.get("text", "").strip()
        return None
    
    def get_partial_result(self):
        if not self.recognizer:
            return ""
        partial = self.recognizer.PartialResult()
        return json.loads(partial).get("partial", "").strip()
    
    def start_stream(self, blocksize=None):
        print("[VoiceInput] start_stream() CALLED")
        device_info = sd.query_devices(self.device_id)
        self.device_actual_sr = int(device_info.get('default_samplerate', 16000))
        
        if blocksize is None:
            blocksize = int(self.device_actual_sr * FRAME_DURATION_MS / 1000)
        
        print(f"[VoiceInput] Starting stream: device={self.device_id}, sr={self.device_actual_sr}, blocksize={blocksize}")
        
        self.stream = sd.RawInputStream(
            samplerate=self.device_actual_sr,
            blocksize=blocksize,
            dtype='int16',
            channels=1,
            device=self.device_id,
            callback=self._callback
        )
        print("[VoiceInput] About to call stream.start()...")
        self.stream.start()
        self.is_listening = True
        print(f"[VoiceInput] Streaming started at {self.device_actual_sr}Hz")
    
    def stop_stream(self):
        if hasattr(self, 'stream') and self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except:
                pass
            self.is_listening = False
    
    def mute(self):
        self.mic_enabled = False
        if self.audio_pipeline:
            self.audio_pipeline.mute()
    
    def unmute(self):
        self.mic_enabled = True
        if self.audio_pipeline:
            self.audio_pipeline.unmute()
    
    def get_devices(self):
        devices = []
        for i, dev in enumerate(sd.query_devices()):
            if dev['max_input_channels'] > 0:
                devices.append(i)
        return devices
    
    def get_device_info(self):
        info = []
        for i, dev in enumerate(sd.query_devices()):
            if dev['max_input_channels'] > 0:
                info.append({'index': i, 'name': dev['name']})
        return info
    
    def get_stats(self):
        if self.audio_pipeline:
            return {
                "processed": self.audio_pipeline.processed_frames,
                "skipped": self.audio_pipeline.skipped_frames
            }
        return {}