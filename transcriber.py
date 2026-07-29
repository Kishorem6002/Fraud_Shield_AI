from faster_whisper import WhisperModel
import os

print("=" * 60)
print("Loading Whisper Model...")
print("=" * 60)

model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

print("✅ Model Loaded Successfully!\n")

audio_file = "audio.mp3"

if not os.path.exists(audio_file):
    print(f"❌ File '{audio_file}' not found.")
    exit()

print("🎤 Transcribing audio...\n")

segments, info = model.transcribe(
    audio_file,
    beam_size=5
)

transcript = ""

for segment in segments:
    transcript += segment.text + " "

print("=" * 60)
print(f"Detected Language : {info.language}")
print(f"Confidence        : {info.language_probability:.2f}")
print("=" * 60)

print("\n📝 Transcript:\n")
print(transcript)