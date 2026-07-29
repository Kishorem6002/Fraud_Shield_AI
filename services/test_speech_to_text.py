from services.speech_to_text_service import SpeechToTextService


def main():

    audio_path = input("Enter audio file path: ").strip()

    stt = SpeechToTextService()

    transcript = stt.transcribe(audio_path)

    print("\n" + "=" * 60)
    print("TRANSCRIPT")
    print("=" * 60)
    print(transcript)
    print("=" * 60)


if __name__ == "__main__":
    main()