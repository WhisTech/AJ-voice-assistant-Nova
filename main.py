import sys
import time
import os
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.helpers import setup_logging, log, load_config, save_config
from voice.input import VoiceInput
from voice.output import voice
from brain.commands import CommandHandler

class Nova:
    def __init__(self):
        self.config = load_config()
        self.voice_input = None
        self.command_handler = CommandHandler(self.config, voice)
        self.is_awake = False
        self.is_running = False
        self.last_reminder_check = 0
        self.reminder_interval = 60
        self.conversation_history = []
        self.max_history = 10
        self.last_command = None
        self.context_data = {}
        self.barge_in_enabled = True
        self.currently_speaking = False
    
    def setup(self):
        print("\n" + "=" * 50)
        print("  NOVA - Voice Assistant v1.0")
        print("=" * 50)
        
        setup_logging()
        log("Nova starting...")
        
        import sounddevice as sd
        print("\nAvailable microphones:")
        devices = []
        for i, dev in enumerate(sd.query_devices()):
            if dev['max_input_channels'] > 0:
                print(f"  [{i}] {dev['name']}")
                devices.append(i)
        
        self._select_device(devices)
        
        success, msg = self._load_model()
        if not success:
            print(f"\nError: {msg}")
            log(msg, "error")
            return False
        
        print(f"\nModel loaded: {msg}")
        print(f"Using microphone: {self.config['mic_index']}")
        print(f"Silence timeout: {self.config.get('silence_timeout', 10)}s")
        print("-" * 50)
        
        return True
    
    def _select_device(self, devices):
        default = self.config.get('mic_index', 0)
        
        if not devices:
            print("ERROR: No microphone found!")
            sys.exit(1)
        
        if len(devices) == 1:
            self.config['mic_index'] = devices[0]
            return
        
        if default in devices:
            choice = default
            try:
                new_choice = input(f"\nSelect mic index [{choice}]: ").strip()
                if new_choice:
                    choice = int(new_choice)
                    if choice in devices:
                        self.config['mic_index'] = choice
                        save_config(self.config)
            except (ValueError, EOFError):
                pass
        else:
            while True:
                try:
                    choice = int(input("\nSelect mic index: "))
                    if choice in devices:
                        self.config['mic_index'] = choice
                        save_config(self.config)
                        break
                    print("Invalid! Choose from the list.")
                except (ValueError, EOFError):
                    break
    
    def _load_model(self):
        model_path = self.config.get('model_path', 'model')
        
        self.voice_input = VoiceInput(
            model_path=model_path,
            device_id=self.config['mic_index']
        )
        
        return self.voice_input.load_model()
    
    def _check_wake_word(self, text):
        wake_words = self.config.get('wake_words', ['nova', 'hey nova', 'hello nova'])
        text = text.lower().strip()
        
        for wake in wake_words:
            if wake in text:
                return True
        
        words = text.split()
        for wake_word in wake_words:
            wake_parts = wake_word.split()
            if all(part in words for part in wake_parts):
                return True
        
        return False
    
    def _process_context(self, text):
        text = text.strip()
        
        follow_up_patterns = {
            "reminder": ["at (.+)", "for (.+)", "set reminder to (.+)"],
            "search": ["for (.+)", "find (.+)"],
        }
        
        if self.last_command in follow_up_patterns:
            for pattern in follow_up_patterns[self.last_command]:
                import re
                match = re.search(pattern, text)
                if match:
                    self.context_data["extra"] = match.group(1)
                    break
        
        if self.last_command == "reminder" and "extra" in self.context_data:
            original_task = self.context_data.get("task", "")
            extra_info = self.context_data.get("extra", "")
            text = f"{original_task} at {extra_info}"
        
        return text
    
    def _update_context(self, text, result):
        self.conversation_history.append({
            "user": text,
            "nova": result.get("text", "") if result else "",
            "action": result.get("action", "") if result else ""
        })
        
        if len(self.conversation_history) > self.max_history:
            self.conversation_history.pop(0)
        
        if result and result.get("action") == "speak":
            if "remind" in text or "remember" in text:
                self.last_command = "reminder"
                import re
                match = re.search(r"(?:remind me to|remember to|set reminder)(.+)", text)
                if match:
                    self.context_data["task"] = match.group(1).strip()
            elif "search" in text or "find" in text:
                self.last_command = "search"
            else:
                self.last_command = None
                self.context_data = {}
    
    def _check_reminders(self):
        from brain.memory import get_reminders
        reminders = get_reminders()
        if reminders:
            for r in reminders[:1]:
                if self.voice_input:
                    self.voice_input.mute()
                voice.speak("Reminder: " + r['text'], interruptible=False)
                if self.voice_input:
                    self.voice_input.unmute()
                log(f"Reminder triggered: {r['text']}")
    
    def _handle_result(self, result):
        if not result:
            return
        
        action = result.get('action')
        text = result.get('text', '')
        system_action = result.get('system_action', '')
        
        if action == 'speak' and text:
            if result.get('type') != 'silent':
                self.currently_speaking = True
                voice.speak(text, interruptible=True)
                self.currently_speaking = False
            log(f"Response: {text}")
        
        elif action == 'exit':
            self.currently_speaking = True
            voice.speak(text, interruptible=False)
            self.currently_speaking = False
            self.is_running = False
        
        if system_action == 'shutdown':
            voice.speak_blocking("Goodbye!")
            os.system('shutdown /s /t 10')
            self.is_running = False
        
        elif system_action == 'restart':
            voice.speak_blocking("Goodbye!")
            os.system('shutdown /r /t 10')
            self.is_running = False
    
    def _interrupt_if_needed(self):
        if self.currently_speaking and self.barge_in_enabled:
            voice.stop()
            log("Barge-in: Interrupted Nova's speech")
            self.currently_speaking = False
            return True
        return False
    
    def run(self):
        if not self.setup():
            return
        
        voice.speak("Nova is online. Say my name to wake me up.")
        log("Nova is ready and listening")
        
        self.is_running = True
        last_speech_time = time.time()
        silence_timeout = self.config.get('silence_timeout', 10)
        
print(">>> ABOUT TO CALL start_stream()")
        self.voice_input.start_stream()
        print(">>> start_stream() RETURNED")
        print("\nListening... (Ctrl+C to stop)")
        print("Barge-in: ENABLED - interrupt me anytime!\n")
        
        while self.is_running:
                if not self.voice_input.is_listening:
                    print("[Error] Audio stream not running, attempting restart...")
                    try:
                        self.voice_input.stop_stream()
                    except:
                        pass
                    try:
                        self.voice_input.start_stream()
                    except Exception as e:
                        print(f"Failed to restart stream: {e}")
                        time.sleep(1)
                    continue
                
                audio_data = self.voice_input.get_audio_data(timeout=0.1)
                
                if audio_data is None and self.currently_speaking:
                    continue
                
                if audio_data is None:
                    if time.time() - self.last_reminder_check > self.reminder_interval:
                        self._check_reminders()
                        self.last_reminder_check = time.time()
                    
                    if time.time() - last_speech_time > silence_timeout:
                        if self.is_awake:
                            print("[Silence timeout - Going back to sleep]\n")
                            self.is_awake = False
                        print("Say 'Nova' to wake me..." + " " * 10, end='\r')
                        last_speech_time = time.time()
                    continue
                
                if self._interrupt_if_needed():
                    pass
                
                text = self.voice_input.recognize(audio_data)
                
                if text:
                    print(f"You: {text}")
                    log(f"Recognized: {text}")
                    last_speech_time = time.time()
                    
                    if not self.is_awake:
                        if self._check_wake_word(text):
                            self.is_awake = True
                            self.context_data = {}
                            self.last_command = None
                            voice.speak("Yes? How can I help?")
                            print("[Wake word detected - Awaiting command...]\n")
                        continue
                    
                    text = self._process_context(text)
                    
                    result = self.command_handler.process(text)
                    self._update_context(text, result)
                    self._handle_result(result)
                    
                    if result and result.get('type') == 'final':
                        break
                    
                    self.is_awake = False
                    print()
                    
                elif time.time() - last_speech_time > silence_timeout:
                    if self.is_awake:
                        print("[Silence timeout - Going back to sleep]\n")
                        self.is_awake = False
                    print("Say 'Nova' to wake me..." + " " * 10, end='\r')
                    last_speech_time = time.time()
        
        except KeyboardInterrupt:
            print("\n\nShutting down...")
            voice.stop()
            voice.speak_blocking("Goodbye!")
        except Exception as e:
            log(f"Error: {e}", "error")
            print(f"\nError: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()
    
    def cleanup(self):
        log("Nova shutting down")
        if self.voice_input:
            self.voice_input.stop_stream()
        print("\nGoodbye!")

def main():
    nova = Nova()
    nova.run()

if __name__ == "__main__":
    main()