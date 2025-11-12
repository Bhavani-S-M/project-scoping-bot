# backend/app/utils/ai_clients.py
import logging
from functools import lru_cache
from typing import Optional
from openai import AzureOpenAI
import google.generativeai as genai
from app.config import config
from dotenv import load_dotenv
load_dotenv()
import os
logger = logging.getLogger(__name__)

USE_GEMINI = os.getenv("USE_GEMINI", "true").lower() == "true"
print("🚀 USE_GEMINI =", USE_GEMINI)
# def get_gemini_model():
#     """Initialize Gemini model"""
#     if not USE_GEMINI:
#         return None, None
#     try:
#         api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
#         if not api_key:
#             logger.warning("No Gemini API key found.")
#             return None, None
#         genai.configure(api_key=api_key)
#         model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
#         model = genai.GenerativeModel(model_name)
#         logger.info(f"✅ Gemini model initialized: {model_name}")
#         return model, model_name
#     except Exception as e:
#         logger.warning(f"Gemini init failed: {e}")
#         return None, None


def get_azure_openai_client():
    """Initialize Azure OpenAI client"""
    try:
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        key = os.getenv("AZURE_OPENAI_KEY")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
        api_version = os.getenv("AZURE_OPENAI_VERSION", "2024-02-15-preview")

        if not all([endpoint, key, deployment]):
            logger.error("Azure OpenAI configuration missing or incomplete.")
            return None, None

        client = AzureOpenAI(
            api_key=key,
            azure_endpoint=endpoint,
            api_version=api_version,
        )
        logger.info(f"✅ Azure OpenAI initialized (deployment={deployment})")
        return client, deployment
    except Exception as e:
        logger.error(f"Azure OpenAI init failed: {e}")
        return None, None


def generate_llm_response(prompt: str, temperature: float = 0.7):
    """Generate text using Gemini or Azure OpenAI depending on availability"""
    # Try Gemini first
    if USE_GEMINI:
        try:
            model, _ = get_azure_openai_client()
            if model:
                response = model.generate_content(prompt)
                return response.text.strip()
        except Exception as e:
            logger.warning(f"Gemini failed: {e}, falling back to Azure OpenAI")

    # Fallback to Azure
    try:
        client, deployment = get_azure_openai_client()
        if client and deployment:
            completion = client.chat.completions.create(
            model=deployment,
            messages=[
                {"role": "system", "content": "You are an expert project scope generator."},
                {"role": "user", "content": prompt},
            ]
        )

            text = completion.choices[0].message.content.strip()
            logger.info("✅ Azure OpenAI response generated successfully")
            return text
    except Exception as e:
        logger.error(f"Azure OpenAI failed: {e}")

    raise RuntimeError("No LLM client available.")

# def generate_gemini_response(prompt: str, temperature: float = 0.7) -> str:
#     """
#     Wrapper for Gemini API that returns plain text response.
#     Used by scope_engine.py for project scope and architecture generation.
#     """
#     import google.generativeai as genai
#     import os
#     try:
#         api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
#         if not api_key:
#             raise RuntimeError("Gemini API key not found")
#         genai.configure(api_key=api_key)
#         model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
#         model = genai.GenerativeModel(model_name)
#         response = model.generate_content(prompt, generation_config={"temperature": temperature})
#         return response.text.strip() if response and hasattr(response, "text") else ""
#     except Exception as e:
#         logger.error(f"Gemini generation failed: {e}")
#         return ""
