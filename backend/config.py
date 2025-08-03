import os
from dotenv import load_dotenv

load_dotenv()

# Load the Ollama host from an environment variable.
# Defaults to http://localhost:11434 if not set, which is perfect for local development.
# On RunPod, we will set this environment variable to point to the local Ollama service.
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# No changes needed for the model name, but it's good practice to have it here.
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")