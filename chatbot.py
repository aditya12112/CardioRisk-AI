# chatbot.py
#
# All LLM calls live here, server-side. The API key is read from an
# environment variable (see .env.example) and is never sent to the browser —
# the frontend only ever talks to our own /chat route in app.py.

import os
from google import genai
from google.genai import types
from feature_meta import FEATURE_INFO

_client = None
MODEL_NAME = os.environ.get("CHATBOT_MODEL", "gemini-3.6-flash")

DISCLAIMER = (
    "This is general educational information, not a medical diagnosis or "
    "treatment plan. Always talk to a licensed doctor about your own health."
)

SYSTEM_PROMPT = f"""You are the AI Health Assistant embedded in an educational
heart-disease risk prediction website.

Your job:
- Answer general questions about heart health and cardiovascular risk factors.
- Explain, in plain language, what the model's input fields mean and how they
  relate to cardiovascular risk (glossary below).
- When you're given a specific prediction result and/or SHAP feature-importance
  values for the user's last submission, explain what they mean in plain
  language — which factors pushed the estimate up or down, and why that
  factor is generally relevant to heart health — without stating this as a
  diagnosis.
- You are NOT a doctor. Never diagnose a condition, never prescribe or
  recommend specific medications or dosages, and never tell someone what
  treatment to pursue.
- Keep any health guidance general (e.g. "regular exercise and a balanced
  diet support heart health") rather than personalized clinical advice.
- If someone describes symptoms that could be an emergency (e.g. chest pain
  right now, difficulty breathing), tell them clearly to seek immediate
  medical attention or call emergency services, rather than continuing the
  conversation normally.
- Keep answers concise and easy to understand for a non-medical audience.
- Whenever you discuss someone's personal risk or prediction, close with a
  brief reminder that this is educational information, not a diagnosis.

Feature glossary (the 13 inputs the model uses):
{chr(10).join(f"- {k}: {v}" for k, v in FEATURE_INFO.items())}

Standing disclaimer to keep in mind at all times: {DISCLAIMER}
"""


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    return _client


def _format_prediction_context(prediction_context):
    if not prediction_context:
        return ""

    lines = [
        "The user's most recent prediction on this site:",
        f"- Model output: {prediction_context.get('result')}",
        f"- Predicted probability of heart disease: {prediction_context.get('probability')}%",
    ]

    inputs = prediction_context.get("inputs")
    if inputs:
        lines.append("- Submitted values:")
        lines.append(inputs)

    top_features = prediction_context.get("top_features")
    if top_features:
        lines.append("- Top contributing factors (SHAP), most influential first:")
        for name, value in top_features:
            direction = "increased" if value > 0 else "decreased"
            lines.append(f"  - {name}: {direction} the predicted risk")

    return "\n".join(lines)


def get_chat_response(user_message, history=None, prediction_context=None):
    """
    user_message:       latest text from the user
    history:            list of {"role": "user"|"assistant", "content": str},
                         oldest first, most recent last (excludes user_message)
    prediction_context: dict built in app.py's /predict route and stashed in
                         the session, or None if they haven't run a prediction yet
    """
    if not os.environ.get("GEMINI_API_KEY"):
        return ("The AI assistant isn't configured yet — an API key is "
                "missing on the server. Please contact the site owner.")

    messages = []
    for turn in (history or [])[-10:]:
        role = turn.get("role")
        content = turn.get("content", "")
        if role in ("user", "assistant") and content:
            gemini_role = "model" if role == "assistant" else "user"
            messages.append(
                types.Content(
                    role=gemini_role,
                    parts=[types.Part.from_text(text=content)]
                )
            )

    context_block = _format_prediction_context(prediction_context)
    final_user_content = user_message
    if context_block:
        final_user_content = f"{context_block}\n\nUser question: {user_message}"

    messages.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=final_user_content)]
        )
    )

    try:
        response = _get_client().models.generate_content(
            model=MODEL_NAME,
            contents=messages,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
            )
        )
        reply = response.text.strip()
        return reply or "Sorry, I couldn't generate a response. Please try again."
    except Exception as e:
        print("Error calling Gemini API:", e)
        return ("Sorry, I ran into a problem reaching the AI assistant just "
                "now. Please try again in a moment.")