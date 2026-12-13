
import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

API_KEY = os.environ.get
MODEL = "gemini-3.8-flash"

@app.route("/")
def home():
    return "SUPER ZEKA SUNUCUSU CALISIYOR"

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

@app.route("/chat", methods=["POST"])
def chat():
    if not API_KEY:
        return jsonify({"error": "Gemini API anahtarı sunucuya eklenmemiş."}), 500

    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    history = data.get("history", [])

    if not message:
        return jsonify({"error": "Mesaj boş olamaz."}), 400

    contents = []

    for item in history[-20:]:
        role = item.get("role")
        parts = item.get("parts", [])

        if role not in ("user", "model"):
            continue

        text = " ".join(
            str(part.get("text", "")) for part in parts
            if isinstance(part, dict)
        ).strip()

        if text:
            contents.append({
                "role": role,
                "parts": [{"text": text}]
            })

    contents.append({
        "role": "user",
        "parts": [{"text": message}]
    })

    payload = {
        "system_instruction": {
            "parts": [{
                "text": (
                    "Sen Süper Zeka adlı Türkçe konuşan yardımcı yapay zekâsın. "
                    "Soruları doğrudan cevapla. Kullanıcıdan gereksiz yere "
                    "sınıf, ders veya konu bilgisi isteme. Eksik bilgi gerçekten "
                    "gerekiyorsa tek bir kısa soru sor. Açık, doğal ve anlaşılır "
                    "yaz. Gereksiz noktalama işaretleri kullanma."
                )
            }]
        },
        "contents": contents
    }

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + MODEL + ":generateContent"
    )

    try:
        result = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": API_KEY
            },
            json=payload,
            timeout=90
        )

        result_data = result.json()

        if result.status_code != 200:
            error = result_data.get("error", {}).get("message", "Gemini API hatası")
            return jsonify({"error": error}), 502

        answer = result_data["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify({"answer": answer})

    except requests.exceptions.Timeout:
        return jsonify({"error": "Yanıt süresi doldu. Tekrar dene."}), 504

    except Exception as e:
        return jsonify({"error": "Sunucu hatası: " + str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
