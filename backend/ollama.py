import os
import logging

# Import the centralized configuration
from .config import OLLAMA_HOST, OLLAMA_MODEL
# Import the LangChain component for Ollama
from langchain_ollama import OllamaLLM
from typing import Optional, List

# --- LangChain LLM Initialization ---
llm = None
# Create a single, reusable instance of the Ollama client.
# This is more efficient and uses the settings from your config.py.
try:
    if OLLAMA_HOST and OLLAMA_MODEL:
        llm = OllamaLLM(base_url=OLLAMA_HOST, model=OLLAMA_MODEL)
        logging.info(f"✅ LangChain Ollama client initialized successfully, connected to {OLLAMA_HOST}")
    else:
        llm = None
        logging.warning("⚠️ Ollama environment variables (OLLAMA_HOST, OLLAMA_MODEL) not set. LLM functionality will be disabled.")
except Exception as e:
    llm = None
    logging.error(f"🚨 Failed to initialize LangChain Ollama client: {e}")

import logging
from .config import OLLAMA_HOST, OLLAMA_MODEL
from langchain_ollama import OllamaLLM
from typing import List, Optional

# --- LangChain LLM Initialization ---
llm = None
try:
    if OLLAMA_HOST and OLLAMA_MODEL:
        llm = OllamaLLM(base_url=OLLAMA_HOST, model=OLLAMA_MODEL)
        logging.info(f"✅ LangChain Ollama client initialized successfully, connected to {OLLAMA_HOST}")
    else:
        llm = None
        logging.warning("⚠️ Ollama environment variables not set. LLM functionality will be disabled.")
except Exception as e:
    llm = None
    logging.error(f"🚨 Failed to initialize LangChain Ollama client: {e}")

async def async_generate_with_ollama(prompt: str, previous_questions: Optional[List[str]] = None) -> str:
    """
    A single, reusable async function to stream from the LLM.

    It now includes the logic to avoid generating duplicate questions if a list
    of previous questions is provided.
    """
    if not llm:
        logging.error("🚨 Ollama client is not available. Cannot generate content.")
        return ""

    final_prompt = prompt
    if previous_questions:
        # Add the de-duplication instruction to the prompt
        exclude_section = (
            "Avoid generating content for the following topics/questions that have already been created:\n"
            + "\n".join(f"- {q}" for q in previous_questions)
            + "\n\n"
        )
        final_prompt = f"{exclude_section}{prompt}"

    output_text = ""
    try:
        # Use the asynchronous stream method for non-blocking I/O
        async for chunk in llm.astream(final_prompt):
            output_text += chunk
    except Exception as e:
        logging.error(f"🚨 An error occurred during LangChain async stream: {e}")
        return ""
        
    return output_text.strip()

