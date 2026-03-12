import whisper
import sounddevice as sd
from scipy.io.wavfile import write
import numpy as np

# Load Whisper model
model = whisper.load_model("base")

samplerate = 16000
duration = 5  # seconds

print("Speak now...")

# Record audio
audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16')
sd.wait()

# Save audio
write("audio.wav", samplerate, audio)

print("Processing...")

# Transcribe
result = model.transcribe("audio.wav")

print("You said:", result["text"])