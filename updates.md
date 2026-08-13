# Updates / Capabilities

Category	                Commands	                    Status

Voice Input	VOSK     offline STT	                        ✅ Working
Voice Output         pyttsx3 (Zira - female)	            ✅ Working
Wake Word	         nova, hey nova, hello nova	            ✅ Working
Time/Date   	     what time is it, what's the date	    ✅ Working
Websites	         open youtube, open google	            ✅ Working
Search               google search [query]	                ✅ Working
Apps	             open notepad/calculator/chrome  	    ✅ Working
Memory	             my name is X, what is my name	        ✅ Working
Reminders            remind me to X in N hours	            ✅ Working
System Info          system info / my pc specs	            ✅ Working
Volume               volume up / volume down	            ✅ Working
PC Control           shutdown computer / restart computer	✅ Working
Identity	         who are you	                        ✅ Working
Exit	             exit/stop/quit/shutdown	            ✅ Working

## Fixes

- main.py: repaired broken `run()` indentation and restored the missing `try` block
  (the app previously crashed with IndentationError at startup)
- main.py: wake word now matches on word boundaries
  (no longer triggers on words like "innovation" or "renovation")
- voice/input.py: removed per-frame debug prints that flooded the console