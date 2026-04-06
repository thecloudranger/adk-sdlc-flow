"""
LLM backend factory — centralises the toggle between Gemini API and
Vertex AI (Hugging Face model hosted in me-central2 Dammam).

Toggle via: LLM_BACKEND=gemini (default) | LLM_BACKEND=vertex_hf

When LLM_BACKEND is unset or "gemini":
  - get_adk_model()  returns a plain model-name string (identical to before)
  - generate_text()  uses genai.Client + GOOGLE_API_KEY (identical to before)
  - litellm is never imported

When LLM_BACKEND=vertex_hf:
  - get_adk_model()  returns a LiteLlm(model="vertex_ai/endpoints/<id>") instance
  - generate_text()  uses litellm.completion() via Application Default Credentials
  - Requires: VERTEXAI_PROJECT, VERTEXAI_LOCATION, VERTEX_ENDPOINT_ID in .env
  - Auth:     gcloud auth application-default login (already done)
"""

import os
from dotenv import load_dotenv

load_dotenv()

LLM_BACKEND = os.getenv("LLM_BACKEND", "gemini").lower()


def get_adk_model():
    """
    Return the model parameter for ADK Agent(model=...).
    Gemini path: plain string — identical to os.getenv("MODEL_NAME", ...).
    Vertex path: LiteLlm instance pointing to the Vertex AI endpoint.
    """
    if LLM_BACKEND == "vertex_hf":
        from google.adk.models.lite_llm import LiteLlm
        endpoint_id = os.environ["VERTEX_ENDPOINT_ID"]
        project = os.environ["VERTEXAI_PROJECT"]
        location = os.environ["VERTEXAI_LOCATION"]
        # LiteLlm vertex_ai/ format; auth flows via Application Default Credentials
        model_string = f"vertex_ai/endpoints/{endpoint_id}"
        os.environ.setdefault("VERTEXAI_PROJECT", project)
        os.environ.setdefault("VERTEXAI_LOCATION", location)
        return LiteLlm(model=model_string)
    else:
        return os.getenv("MODEL_NAME", "gemini-2.0-flash-exp")


def generate_text(prompt: str) -> str:
    """
    Synchronous LLM call returning the response text as a plain string.
    Used by tool functions that call the model directly (not via ADK Agent).
    """
    if LLM_BACKEND == "vertex_hf":
        import litellm
        endpoint_id = os.environ["VERTEX_ENDPOINT_ID"]
        project = os.environ["VERTEXAI_PROJECT"]
        location = os.environ["VERTEXAI_LOCATION"]
        os.environ.setdefault("VERTEXAI_PROJECT", project)
        os.environ.setdefault("VERTEXAI_LOCATION", location)
        model_string = f"vertex_ai/endpoints/{endpoint_id}"
        response = litellm.completion(
            model=model_string,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content
    else:
        from google import genai
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        model = os.getenv("MODEL_NAME", "gemini-2.0-flash-exp")
        response = client.models.generate_content(model=model, contents=prompt)
        return response.text
