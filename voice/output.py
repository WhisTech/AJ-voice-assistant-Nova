import pyttsx3
import threading
import time

class VoiceOutput:
    def __init__(self, rate=160):
        self.engine = None
        self.rate = rate
        self.speak_thread = None
        self.is_speaking = False
        self.should_stop = False
        self.female_voice = None
        self._lock = threading.Lock()
        self._init_engine()
    
    def _init_engine(self):
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', self.rate)
            
            try:
                voices = self.engine.getProperty('voices')
                for v in voices:
                    name = v.name.lower()
                    if 'zira' in name or 'hazel' in name:
                        self.female_voice = v.id
                        self.engine.setProperty('voice', v.id)
                        print(f"Voice: {v.name}")
                        break
                else:
                    if voices:
                        self.female_voice = voices[0].id
                        self.engine.setProperty('voice', voices[0].id)
            except:
                pass
        except Exception as e:
            print(f"TTS init error: {e}")
            self.engine = None
    
    def speak(self, text, interruptible=True):
        if not text:
            return
        
        print(f"Nova: {text}")
        
        self.should_stop = True
        if self.speak_thread and self.speak_thread.is_alive():
            try:
                self.engine.stop()
            except:
                pass
        
        time.sleep(0.02)
        self.should_stop = False
        
        def _speak():
            with self._lock:
                if self.is_speaking:
                    return
                self.is_speaking = True
            
            try:
                engine = pyttsx3.init()
                engine.setProperty('rate', self.rate)
                if self.female_voice:
                    engine.setProperty('voice', self.female_voice)
                
                engine.say(text)
                
                if interruptible:
                    start_time = time.time()
                    while not self.should_stop and time.time() - start_time < 5:
                        time.sleep(0.01)
                    
                    if not self.should_stop:
                        engine.runAndWait()
                else:
                    engine.runAndWait()
                
            except Exception as e:
                if not self.should_stop:
                    print(f"TTS error: {e}")
            finally:
                self.is_speaking = False
        
        self.speak_thread = threading.Thread(target=_speak, daemon=True)
        self.speak_thread.start()
    
    def speak_blocking(self, text):
        if not text:
            return
        
        print(f"Nova: {text}")
        
        if not self.engine:
            return
        
        self.should_stop = True
        if self.speak_thread and self.speak_thread.is_alive():
            try:
                self.engine.stop()
            except:
                pass
            self.speak_thread.join(timeout=0.1)
        
        self.should_stop = False
        self.is_speaking = True
        
        try:
            self.engine.stop()
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"TTS error: {e}")
        finally:
            self.is_speaking = False
    
    def stop(self):
        self.should_stop = True
        self.is_speaking = False
        if self.engine:
            try:
                self.engine.stop()
            except:
                pass
    
    def is_currently_speaking(self):
        return self.is_speaking

voice = VoiceOutput()