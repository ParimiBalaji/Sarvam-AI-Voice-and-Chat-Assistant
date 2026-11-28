
import os

from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from sarvamai import SarvamAI

from database import (
    init_db,
    create_conversation,
    add_message,
    get_conversations,
    get_conversation,
    rename_conversation,
    delete_conversation
)

load_dotenv()

app = Flask(__name__)

# Initialize SQLite database
init_db()

# Sarvam AI configuration
api_key = os.getenv("SARVAM_API_KEY")

if not api_key:
    raise RuntimeError("SARVAM_API_KEY is missing from .env")

client = SarvamAI(api_subscription_key=api_key)


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.route("/health")
def health():
    return jsonify({
        "status": "Voice Assistant backend running",
        "database": "connected"
    })


# --------------------------------------------------
# CONVERSATION HELPERS
# --------------------------------------------------

def get_or_create_conversation(conversation_id=None):

    if conversation_id:
        conversation = get_conversation(conversation_id)

        if conversation:
            return conversation_id

    return create_conversation()


def get_history_from_database(conversation_id):

    conversation = get_conversation(conversation_id)

    if not conversation:
        return []

    messages = conversation.get("messages", [])

    history = []

    for message in messages:
        role = message.get("role")
        content = message.get("content")

        if (
            role in ["user", "assistant"]
            and isinstance(content, str)
            and content.strip()
        ):
            history.append({
                "role": role,
                "content": content[:3000]
            })

    return history[-10:]


# --------------------------------------------------
# AI RESPONSE
# --------------------------------------------------

def generate_ai_response(user_text, history):

    messages = [
        {
            "role": "system",
            "content": (
                "You are a friendly Telugu-English bilingual "
                "voice and text assistant. Understand Telugu, "
                "English and code-mixed speech. Reply naturally "
                "in the language and style used by the user. "
                "Keep answers clear and conversational. "
                "Remember previous messages and understand "
                "follow-up questions using conversation context."
            )
        }
    ]

    messages.extend(history)

    messages.append({
        "role": "user",
        "content": user_text
    })

    response = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=messages,
        max_tokens=300
    )

    return response.choices[0].message.content.strip()


# --------------------------------------------------
# TEXT TO SPEECH
# --------------------------------------------------

def generate_speech(reply):

    has_telugu = any(
        "\u0C00" <= char <= "\u0C7F"
        for char in reply
    )

    language_code = "te-IN" if has_telugu else "en-IN"

    speech = client.text_to_speech.convert(
        text=reply[:2500],
        model="bulbul:v4-flash",
        speaker="shubh_enhi_ads",
        language_code=language_code
    )

    return speech.audios[0]


# --------------------------------------------------
# VOICE ASSISTANT API
# --------------------------------------------------

@app.route("/api/voice", methods=["POST"])
def voice_assistant():

    try:
        audio_file = request.files.get("audio")

        if not audio_file:
            return jsonify({
                "error": "No audio received"
            }), 400

        # Speech to Text
        transcription = client.speech_to_text.transcribe(
            file=(
                audio_file.filename or "recording.webm",
                audio_file.stream,
                audio_file.mimetype or "audio/webm"
            ),
            model="saaras:v4",
            mode="codemix"
        )

        user_text = transcription.transcript.strip()

        if not user_text:
            return jsonify({
                "error": "No speech detected"
            }), 400

        # Get or create conversation
        conversation_id = get_or_create_conversation(
            request.form.get("conversation_id")
        )

        # Load previous messages before saving current message
        history = get_history_from_database(conversation_id)

        # Save user message
        add_message(conversation_id, "user", user_text)

        # Generate AI response
        reply = generate_ai_response(user_text, history)

        # Save AI response
        add_message(conversation_id, "assistant", reply)

        # Generate speech
        audio_base64 = generate_speech(reply)

        return jsonify({
            "conversation_id": conversation_id,
            "transcript": user_text,
            "reply": reply,
            "audio": audio_base64
        })

    except Exception:
        app.logger.exception("Voice assistant request failed")

        return jsonify({
            "error": "Voice processing failed. Check the server terminal."
        }), 500


# --------------------------------------------------
# TEXT CHAT API
# --------------------------------------------------

@app.route("/api/chat", methods=["POST"])
def text_chat():

    try:
        user_text = request.form.get("message", "").strip()

        if not user_text:
            return jsonify({
                "error": "Please enter a message."
            }), 400

        # Get or create conversation
        conversation_id = get_or_create_conversation(
            request.form.get("conversation_id")
        )

        # Load previous messages
        history = get_history_from_database(conversation_id)

        # Save user message
        add_message(conversation_id, "user", user_text)

        # Generate AI response
        reply = generate_ai_response(user_text, history)

        # Save AI response
        add_message(conversation_id, "assistant", reply)

        return jsonify({
            "conversation_id": conversation_id,
            "transcript": user_text,
            "reply": reply
        })

    except Exception:
        app.logger.exception("Text chat request failed")

        return jsonify({
            "error": "Chat processing failed. Check the server terminal."
        }), 500


# --------------------------------------------------
# CREATE CONVERSATION
# --------------------------------------------------

@app.route("/api/conversations", methods=["POST"])
def new_conversation():

    try:
        conversation = create_conversation()

        return jsonify({
            "success": True,
            "conversation": conversation
        }), 201

    except Exception:
        app.logger.exception("Conversation creation failed")

        return jsonify({
            "error": "Could not create conversation."
        }), 500


# --------------------------------------------------
# LIST AND SEARCH CONVERSATIONS
# --------------------------------------------------

@app.route("/api/conversations", methods=["GET"])
def list_conversations():

    try:
        search_query = request.args.get("search", "").strip()

        conversations = get_conversations(search_query)

        return jsonify({
            "conversations": conversations
        })

    except Exception:
        app.logger.exception("Loading conversations failed")

        return jsonify({
            "error": "Could not load conversations."
        }), 500


# --------------------------------------------------
# LOAD ONE CONVERSATION
# --------------------------------------------------

@app.route("/api/conversations/<conversation_id>", methods=["GET"])
def load_conversation(conversation_id):

    try:
        conversation = get_conversation(conversation_id)

        if not conversation:
            return jsonify({
                "error": "Conversation not found."
            }), 404

        return jsonify({
            "conversation": conversation
        })

    except Exception:
        app.logger.exception("Conversation loading failed")

        return jsonify({
            "error": "Could not load conversation."
        }), 500


# --------------------------------------------------
# RENAME CONVERSATION
# --------------------------------------------------

@app.route("/api/conversations/<conversation_id>", methods=["PATCH"])
def update_conversation(conversation_id):

    try:
        data = request.get_json(silent=True) or {}

        new_title = data.get("title", "").strip()

        if not new_title:
            return jsonify({
                "error": "Please provide a conversation title."
            }), 400

        updated = rename_conversation(
            conversation_id,
            new_title
        )

        if not updated:
            return jsonify({
                "error": "Conversation not found or title is invalid."
            }), 404

        return jsonify({
            "success": True,
            "message": "Conversation renamed."
        })

    except Exception:
        app.logger.exception("Conversation rename failed")

        return jsonify({
            "error": "Could not rename conversation."
        }), 500


# --------------------------------------------------
# DELETE CONVERSATION
# --------------------------------------------------

@app.route("/api/conversations/<conversation_id>", methods=["DELETE"])
def remove_conversation(conversation_id):

    try:
        deleted = delete_conversation(conversation_id)

        if not deleted:
            return jsonify({
                "error": "Conversation not found."
            }), 404

        return jsonify({
            "success": True,
            "message": "Conversation deleted."
        })

    except Exception:
        app.logger.exception("Conversation deletion failed")

        return jsonify({
            "error": "Could not delete conversation."
        }), 500


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    app.run(
        host="0.0.0.0",
        port=port,
        debug=debug_mode
    )
