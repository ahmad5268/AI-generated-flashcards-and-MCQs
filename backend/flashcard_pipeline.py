import asyncio
import logging
import re
import json
from typing import List, Dict, Any, Tuple
from pydantic import BaseModel, Field, ValidationError

from .llm_utils import async_generate_with_groq

# --- Pydantic Models for Data Integrity ---
class FormattedFlashcard(BaseModel):
    question: str
    answer: str


# --- Stage 1: The Drafter ---
# --- Combined Generator Stage ---
async def run_flashcard_generator(text_chunk: str, extracted_formulas: List[str], num_flashcards: int) -> List[FormattedFlashcard]:
    """
    Generates a batch of high-quality, validated flashcards in a single API call
    using a detailed, scientifically-backed prompt that adapts to the content.
    """
    if extracted_formulas:
        formulas_list = "\n".join(f"- {f}" for f in extracted_formulas)
        # This is the core of your formula-specific instructions, made direct and concise.
        instruction = f"""
📐 KEY FORMULAS TO MASTER:
{formulas_list}

🎯 COGNITIVE STRATEGY: For each formula, create flashcards that explain:
1.  **CONCEPTUAL MAPPING**: What real-world phenomena does this formula model?
2.  **PROCEDURAL MASTERY**: What is the step-by-step flow of applying this formula?
3.  **CONTEXTUAL ANCHORING**: Provide a concrete scenario with specific values to demonstrate its application.
"""
    else:
        # This is the core of your conceptual instructions, made direct and concise.
        instruction = """
🎯 COGNITIVE STRATEGY: For each key concept, create flashcards that explain:
1.  **DEFINITIONAL**: What is its precise, unambiguous meaning?
2.  **RELATIONAL**: How does this connect to, or differ from, related concepts?
3.  **APPLICATIONAL**: When, where, and why would this knowledge be activated?
"""

    # This prompt is distilled from your version. It keeps the high-impact instructions
    # and examples but removes verbose meta-instructions to improve API reliability.
    prompt = f"""
    🧠 ROLE: You are an Elite Cognitive Architect and Learning Systems Designer.
    🎯 MISSION: Engineer exactly {num_flashcards} scientifically-optimized flashcards from the <SOURCE_MATERIAL> that promote deep understanding and long-term retention.

    <CRITICAL_FORMAT_CONSTRAINTS>
    ABSOLUTE REQUIREMENT: Respond with ONLY a single, perfectly-formatted JSON array.
    - Each object must contain exactly two keys: "question" and "answer".
    - The response must begin with `[` and terminate with `]`.
    - All strings must be properly escaped for JSON validity.
    </CRITICAL_FORMAT_CONSTRAINTS>

    <ENHANCED_EXEMPLAR_OUTPUT>
    [
      {{
        "question": "Using Dual Coding Theory, explain why the first postulate of special relativity is counterintuitive and provide a concrete thought experiment to demonstrate it.",
        "answer": "This principle conflicts with our intuition because we never experience truly inertial frames—we're always subject to Earth's gravity and motion. THOUGHT EXPERIMENT: In a windowless train moving at a constant velocity, a dropped ball falls straight down from your perspective. To an observer on the platform, the ball follows a parabolic path. Both observations are equally valid descriptions of the same physical event, proving the laws of physics are identical in both frames."
      }}
    ]
    </ENHANCED_EXEMPLAR_OUTPUT>

    {instruction}

    📚 SOURCE MATERIAL FOR ANALYSIS:
    {text_chunk}

    ⚡ ACTIVATION COMMAND: Generate the {num_flashcards} flashcards in perfect JSON format now.
    """
    
    try:
        response = await async_generate_with_groq(prompt)
        match = re.search(r'\[.*\]', response, re.DOTALL)
        if match:
            card_data = json.loads(match.group(0))
            validated_cards = [FormattedFlashcard(**item) for item in card_data]
            return validated_cards
        
        logging.error(f"Flashcard generator could not find a JSON list in the response: {response}")
        return []
    except (json.JSONDecodeError, ValidationError) as e:
        logging.error(f"Flashcard generator failed to parse or validate JSON: {e}")
        return []
    except Exception as e:
        logging.error(f"An unexpected error occurred in the flashcard generator: {e}")
        return []

# --- The Main Pipeline Orchestrator (Simplified) ---
async def generate_flashcard_pipeline(text_chunk: str, extracted_formulas: List[str]) -> Tuple[List[Dict[str, Any]], bool]:
    """
    Orchestrates a simplified and more efficient pipeline for flashcards.
    """
    logging.info(f"Starting simplified Flashcard pipeline for chunk: {text_chunk[:100]}...")
    has_errors = False
    
    try:
        # Dynamic formula for number of flashcards
        num_flashcards = max(2, min(15, len(text_chunk.split()) // 50))
        
        generated_flashcards = await run_flashcard_generator(text_chunk, extracted_formulas, num_flashcards)
        
        if not generated_flashcards:
            logging.warning("Flashcard generator returned no valid cards.")
            has_errors = True
            return [], has_errors

        final_flashcards = [card.model_dump() for card in generated_flashcards]
        
        logging.info(f"Flashcard pipeline finished, producing {len(final_flashcards)} flashcards.")
        return final_flashcards, has_errors
        
    except Exception as e:
        logging.error(f"An unexpected critical error occurred in the flashcard pipeline: {e}", exc_info=True)
        return [], True

