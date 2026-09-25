import os
from flask import Flask, render_template, request, send_file, jsonify
from openai import OpenAI
from dotenv import load_dotenv
import io

# Load environment variables (if .env exists, though user said key is in OS env)
load_dotenv()

app = Flask(__name__)

# Initialize OpenAI client
# It will automatically look for OPENAI_API_KEY in environment variables
client = OpenAI()

# Default persona used when the user hasn't customized the assistant's instructions.
DEFAULT_ASSISTANT_INSTRUCTIONS = (
    "Tu es un agent du service client, courtois, concis et efficace. "
    "Reponds toujours en francais, en 1 a 3 phrases maximum. "
    "Si tu ne connais pas la reponse, dis-le et propose de transferer a un humain."
)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate_audio():
    try:
        data = request.json
        text = data.get('text')
        voice = data.get('voice', 'alloy')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400

        # Regex to split by [PAUSE: X]
        # Example matches: [PAUSE: 10], [PAUSE:20s], [pause: 5]
        import re
        import wave
        
        # Split text by tags keeping the tags
        parts = re.split(r'(\[PAUSE:\s*\d+s?\])', text, flags=re.IGNORECASE)
        
        segments = []
        
        for part in parts:
            part = part.strip()
            if not part:
                continue
                
            # Check if it's a pause tag
            pause_match = re.match(r'\[PAUSE:\s*(\d+)s?\]', part, flags=re.IGNORECASE)
            
            if pause_match:
                # It's a silence
                seconds = int(pause_match.group(1))
                segments.append({'type': 'silence', 'duration': seconds})
            else:
                # It's text
                # We still need to respect 4096 limit so we split text if needed
                # For simplicity here, assuming user doesn't put >4000 chars *between* pauses without another pause
                # But better safe: split this part as before
                MAX_CHARS = 4000
                if len(part) > MAX_CHARS:
                    # quick split logic similar to before
                    sub_paragraphs = part.split('\n')
                    current_chunk = ""
                    for p in sub_paragraphs:
                        if len(current_chunk) + len(p) < MAX_CHARS:
                            current_chunk += p + "\n"
                        else:
                            if current_chunk:
                                segments.append({'type': 'text', 'content': current_chunk})
                            current_chunk = p + "\n"
                    if current_chunk:
                         segments.append({'type': 'text', 'content': current_chunk})
                else:
                    segments.append({'type': 'text', 'content': part})

        # Now process segments to get WAV bytes
        combined_wav = io.BytesIO()
        
        # We need to know parameters from the first real audio to match silence
        # We'll buffer them
        audio_parts = [] # list of (params, frames)
        
        first_params = None

        for seg in segments:
            if seg['type'] == 'text':
                response = client.audio.speech.create(
                    model="tts-1",
                    voice=voice,
                    response_format="wav",
                    input=seg['content']
                )
                # Read WAV data
                with wave.open(io.BytesIO(response.content), 'rb') as w:
                    if not first_params:
                        first_params = w.getparams()
                    
                    # Verify params match (should usually be consistent from same model)
                    # We'll just read frames
                    audio_parts.append(w.readframes(w.getnframes()))
                    
            elif seg['type'] == 'silence':
                if not first_params:
                    # If silence is first, we defaults (OpenAI TTS-1 is usually 24kHz mono or similar)
                    # Let's wait for first text or skip if no text?
                    # If we really start with silence, we can assume:
                    # channels=1, sampwidth=2, framerate=24000 (typical for tts-1)
                    # But safer to skip or use standard defaults if text comes later
                    continue 
                
                # Generate silence
                # framerate * seconds * channels * sampwidth
                num_frames = int(first_params.framerate * seg['duration'])
                silence_bytes = b'\x00' * (num_frames * first_params.nchannels * first_params.sampwidth)
                audio_parts.append(silence_bytes)

        if not audio_parts or not first_params:
             return jsonify({'error': 'No text content to generate settings from'}), 400

        # Write final WAV
        with wave.open(combined_wav, 'wb') as w:
            # Force nframes to 0 so wave module calculates it dynamically
            # We construct parameters tuple explicitly
            w.setparams((
                first_params.nchannels,
                first_params.sampwidth,
                first_params.framerate,
                0,
                first_params.comptype,
                first_params.compname
            ))
            
            for part in audio_parts:
                w.writeframes(part)

        combined_wav.seek(0)

        return send_file(
            combined_wav,
            mimetype="audio/wav",
            as_attachment=False,
            download_name="speech.wav"
        )

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/transcribe', methods=['POST'])
def transcribe_audio():
    """Speech -> text (the 'listening' part of the STT -> LLM -> TTS loop)."""
    try:
        audio_file = request.files.get('audio')
        if not audio_file:
            return jsonify({'error': 'No audio provided'}), 400

        # Whisper needs a filename with an extension to detect the format.
        audio_file.filename = audio_file.filename or 'recording.webm'

        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=(audio_file.filename, audio_file.stream, audio_file.mimetype),
            language="fr",
        )

        return jsonify({'text': transcript.text})

    except Exception as e:
        print(f"Error (transcribe): {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat_reply():
    """Text -> text (the 'understanding' part): a customer-service style reply."""
    try:
        data = request.json
        message = (data.get('message') or '').strip()
        history = data.get('history') or []  # [{role: 'user'|'assistant', content: str}, ...]
        instructions = (data.get('instructions') or '').strip() or DEFAULT_ASSISTANT_INSTRUCTIONS

        if not message:
            return jsonify({'error': 'No message provided'}), 400

        # Keep only the last few turns so the request stays small and cheap.
        trimmed_history = history[-8:]

        messages = [{"role": "system", "content": instructions}]
        messages.extend(
            {"role": turn.get("role"), "content": turn.get("content")}
            for turn in trimmed_history
            if turn.get("role") in ("user", "assistant") and turn.get("content")
        )
        messages.append({"role": "user", "content": message})

        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.4,
            max_tokens=300,
        )

        reply = completion.choices[0].message.content.strip()
        return jsonify({'reply': reply})

    except Exception as e:
        print(f"Error (chat): {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/speak', methods=['POST'])
def speak_reply():
    """Text -> speech (the 'talking back' part): a short single-shot TTS clip."""
    try:
        data = request.json
        text = (data.get('text') or '').strip()
        voice = data.get('voice', 'alloy')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        response = client.audio.speech.create(
            model="tts-1",
            voice=voice,
            response_format="wav",
            input=text[:4000],
        )

        return send_file(
            io.BytesIO(response.content),
            mimetype="audio/wav",
            as_attachment=False,
            download_name="reply.wav",
        )

    except Exception as e:
        print(f"Error (speak): {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)
