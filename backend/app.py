from flask import Flask, request, jsonify
from flask_cors import CORS
import whisper
import os
import tempfile
import logging

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load Whisper model once when server starts
# fp16=False ensures CPU compatibility without fp16 support
try:
    model = whisper.load_model("base", device="cpu")
    logger.info("Whisper model loaded successfully on CPU")
except Exception as e:
    logger.error(f"Failed to load Whisper model: {e}")
    model = None

@app.route("/speech", methods=["POST"])
def speech():
    # Validate model is loaded
    if model is None:
        return jsonify({"error": "Whisper model not available"}), 500

    # Check if audio file is present
    if "audio" not in request.files:
        return jsonify({"error": "No audio file received"}), 400

    audio = request.files["audio"]

    # Validate filename
    if audio.filename == "":
        return jsonify({"error": "Empty filename provided"}), 400

    # Get file extension from uploaded filename
    file_ext = os.path.splitext(audio.filename)[1] or ".webm"

    # Create temporary file with proper extension
    temp_file = None
    try:
        # Use temporary directory for audio file
        with tempfile.NamedTemporaryFile(suffix=file_ext, delete=False) as tmp:
            temp_file = tmp.name
            audio.save(temp_file)

        logger.info(f"Audio file saved: {temp_file}")

        # Validate file was actually written
        if os.path.getsize(temp_file) == 0:
            return jsonify({"error": "Uploaded file is empty"}), 400

        # Run Whisper speech recognition with CPU optimization
        result = model.transcribe(
            temp_file,
            fp16=False,  # Disable fp16 for CPU compatibility
            language="en"  # Optional: specify language for better accuracy
        )

        text = result.get("text", "").strip()

        if not text:
            return jsonify({"error": "No speech detected in audio"}), 400

        logger.info(f"Transcription successful: {text[:100]}...")

        return jsonify({"text": text}), 200

    except Exception as e:
        logger.error(f"Transcription error: {str(e)}")
        return jsonify({"error": f"Transcription failed: {str(e)}"}), 500

    finally:
        # Clean up temporary file
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
                logger.info(f"Temporary file cleaned: {temp_file}")
            except Exception as e:
                logger.warning(f"Failed to delete temp file: {e}")

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok", "model_loaded": model is not None}), 200

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000, threaded=True)