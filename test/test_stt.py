from module.ai.stt.openai_whisper import WhisperBase

test_audio_path = "/home/nguyenhuynh/Documents/english-ai/ai/test.wav"



whisper = WhisperBase()
text = whisper.get_text_from_audio(
    None, saved_file_path=test_audio_path
)

print(text)