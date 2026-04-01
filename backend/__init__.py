import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

# --- Initialize the Groq LLM Chain ---
# Load environment variables from the .env file in the project root
load_dotenv()
# Ensure the Groq API key is set in your environment variables
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    raise ValueError("OPENROUTER_API_KEY not found. Make sure it's set in your .env file.")

# Initialize the Chat model using ChatOpenAI, but point it to OpenRouter's API
# This gives you access to dozens of models through one interface.
llm = ChatOpenAI(
    # To test different models, just change this string!
    model_name="deepseek/deepseek-chat-v3-0324:free", # A great free model for reasoning and code
    temperature=0,
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1", # This is the crucial part
    default_headers={
        "HTTP-Referer": "http://localhost", # Recommended by OpenRouter for local dev
        "X-Title": "AI Flashcards Project", # Optional: Name your project
    },
)

# Create a simple chain that pipes the model to a string output parser
# This 'chain' object can now be imported from the 'backend' package
chain = llm | StrOutputParser()

