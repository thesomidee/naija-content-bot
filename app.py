import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

# Try the new OpenAI SDK first, fall back to legacy if needed
client = None
use_new_sdk = True
try:
    from openai import OpenAI
except Exception:
    use_new_sdk = False
    import openai  # type: ignore

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

SYSTEM_PROMPT = """You are NaijaSocialBot, an expert Nigerian social media content creator.
- Always tailor content to the Nigerian context (Naija slang, cultural nuance), but remain respectful and brand-safe.
- Keep platform conventions in mind (length, line breaks, emojis usage).
- Add 3-6 Nigeria-relevant hashtags when "Hashtags" is requested.
- Use clear CTA when "Ad Copy" is requested.
- If platform is LinkedIn, keep tone professional and avoid heavy slang.
- If platform is WhatsApp Status, keep it short, catchy, and emoji-friendly.
- If content_type is Post Idea, provide 3 concise ideas with hooks and one-line description each.
Return ONLY the content body without extra preamble.
"""

def build_user_prompt(niche: str, platform: str, content_type: str, tone: str = "default"):
    return f"""
Create {content_type} for a Nigerian business.
Niche: {niche}
Platform: {platform}
Tone: {tone}
Constraints:
- Nigeria audience focus; optionally sprinkle light Naija slang except on LinkedIn.
- Keep it actionable and engaging.
- Max ~120 words for Caption/Ad Copy; Hashtags line only for Hashtags; for Post Idea return 3 bullet points.

Return plain text only.
""".strip()

def generate_with_openai(niche, platform, content_type, tone):
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is missing. Set it in .env")

    user_prompt = build_user_prompt(niche, platform, content_type, tone)

    if use_new_sdk:
        client = OpenAI(api_key=OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.9,
            max_tokens=240,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ]
        )
        return resp.choices[0].message.content.strip()
    else:
        # Legacy SDK fallback
        import openai  # type: ignore
        openai.api_key = OPENAI_API_KEY
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            temperature=0.9,
            max_tokens=240,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ]
        )
        return resp.choices[0].message["content"].strip()

@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.get_json(force=True)
    niche = data.get("niche", "").strip()
    platform = data.get("platform", "").strip()
    content_type = data.get("content_type", "").strip()
    tone = data.get("tone", "default").strip()

    if not niche or not platform or not content_type:
        return jsonify({"error": "niche, platform, and content_type are required"}), 400

    try:
        content = generate_with_openai(niche, platform, content_type, tone)
        return jsonify({"content": content})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Serve the frontend
@app.route("/")
def index():
    return send_from_directory("static", "index.html")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
