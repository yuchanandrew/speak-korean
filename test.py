import whisper
import pyaudio
import wave
import requests

# # Settings
# FORMAT = pyaudio.paInt16
# CHANNELS = 1
# RATE = 44100
# CHUNK = 1024
# RECORD_SECONDS = 5
# OUTPUT_FILE = "output.wav"

# audio = pyaudio.PyAudio()

# # Open stream
# stream = audio.open(
#     format=FORMAT,
#     channels=CHANNELS,
#     rate=RATE,
#     input=True,
#     frames_per_buffer=CHUNK
# )

# print("Recording...")

# frames = []

# # Record
# for _ in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
#     data = stream.read(CHUNK)
#     frames.append(data)

# print("Done recording.")

# # Stop
# stream.stop_stream()
# stream.close()
# audio.terminate()

# # Save file
# with wave.open(OUTPUT_FILE, 'wb') as wf:
#     wf.setnchannels(CHANNELS)
#     wf.setsampwidth(audio.get_sample_size(FORMAT))
#     wf.setframerate(RATE)
#     wf.writeframes(b''.join(frames))

# model = whisper.load_model("large")
# result = model.transcribe("output.wav")

# print(result["text"])

def ask_ollama(prompt, model='llama3.1'):
    url = "http://localhost:11434/api/generate"

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }

    response = requests.post(url, json=payload)

    return response

prompt = """
    You are tasked to respond in Korean.\
    
    RULES:\
    1. Response: You will respond to the user's query in Korean.\
    2. Request Proficiency: You will assess user's proficiency based on grammatical and diction choice.\
    3. For request proficiency, return one of the values of CEFR: A1 | A2 | B1 | B2 | C1 | C2.\
    
    FORMAT:
    {{
        "response": "...",
        "request_proficiency": "..."
    }}
"""

# my_query = result["text"]
my_query = "안녕하세요 저는 노유찬입니다"

print("Processing through ollama...")

prompt += my_query

model_result = ask_ollama(prompt, model="deepseek-v3.1:671b-cloud")
data = model_result.json()

print(f"Model response: {data['response']}")
print(f"Model's assessment: {data['request_proficiency']}")
# print(f"Model's json: {model_result}")