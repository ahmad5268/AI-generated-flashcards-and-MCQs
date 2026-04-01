import asyncio
import logging
import json
import re
from typing import List, Dict, Any, Literal, Tuple
from pydantic import BaseModel, Field, ValidationError, field_validator

from .llm_utils import async_generate_with_groq

# --- Pydantic Models for Data Integrity ---
# --- Pydantic Models ---
class FormattedMCQ(BaseModel):
    question: str
    options: Dict[str, str]
    answer: str
    explanation: str

    @field_validator('options')
    def check_options(cls, v):
        if len(v) < 4:
            raise ValueError("Options dictionary must contain at least 4 choices.")
        return v

    
    @field_validator('answer')
    def check_answer_exists_in_options(cls, v, info):
        if 'options' in info.data and v not in info.data['options']:
            raise ValueError("The answer must be one of the keys in the options dictionary.")
        return v# --- Stage Functions ---


async def run_batch_mcq_generator(text_chunk: str, extracted_formulas: List[str], num_mcqs: int) -> List[FormattedMCQ]:
    """
    Generates a batch of high-quality, validated MCQs in a single API call
    using a detailed, psychometrically-sound prompt.
    """
    formulas_section = ""
    if extracted_formulas:
        formulas_list = "\n".join(f"- {f}" for f in extracted_formulas)
        formulas_section = f"📐 KEY FORMULAS TO REFERENCE:\n{formulas_list}"

    # This is the distilled version of your prompt. It is more direct, includes a
    # high-quality example, and is more reliable for API calls.
    prompt = f"""
    🧠 ROLE: Expert Assessment Designer.
    🎯 MISSION: Generate exactly {num_mcqs} high-quality MCQs from the <SOURCE_TEXT>.

    <INSTRUCTIONS>
    1.  **Question Diversity**: Create a mix of:
        - **Conceptual Questions**: Test core definitions, theories, and "why/what" knowledge.
        - **Problem-Solving Questions**: Require applying formulas from the text to solve practical problems.
    2.  **Distractor Quality**: Incorrect options must be plausible and target common student errors.
    3.  **JSON Format**: Respond ONLY with a valid JSON array. Each object must match the schema in the example. Do not add any commentary.
    </INSTRUCTIONS>

    <EXEMPLAR_OUTPUT>
    [
      {{
        "question": "A particle's Lorentz factor (γ) is 2. What is its speed as a fraction of the speed of light (c), given γ = 1 / sqrt(1 - v²/c²)?",
        "options": {{
          "A": "0.5c",
          "B": "0.75c",
          "C": "0.866c",
          "D": "0.99c"
        }},
        "answer": "C",
        "explanation": "To solve for v, rearrange the formula to v = c * sqrt(1 - 1/γ²). Plugging in γ=2 gives v = c * sqrt(1 - 1/4) = c * sqrt(0.75), which is approximately 0.866c."
      }}
    ]
    </EXEMPLAR_OUTPUT>

    {formulas_section}

    <SOURCE_TEXT>
    {text_chunk}
    </SOURCE_TEXT>

    ⚡ ACTIVATION COMMAND: Generate the {num_mcqs} MCQs in perfect JSON format now.
    """

    
    try:
        response = await async_generate_with_groq(prompt)
        match = re.search(r'\[.*\]', response, re.DOTALL)
        if match:
            mcq_data = json.loads(match.group(0))
            validated_mcqs = [FormattedMCQ(**item) for item in mcq_data]
            return validated_mcqs
        
        logging.error(f"MCQ generator could not find a JSON list in the response: {response}")
        return []
    except (json.JSONDecodeError, ValidationError) as e:
        logging.error(f"MCQ generator failed to parse or validate JSON: {e}")
        return []
    except Exception as e:
        logging.error(f"An unexpected error occurred in the MCQ generator: {e}")
        return []

# --- The Main Pipeline Orchestrator (Simplified) ---
async def generate_mcq_pipeline(text_chunk: str, extracted_formulas: List[str]) -> Tuple[List[Dict[str, Any]], bool]:
    """Orchestrates a simplified and more efficient pipeline for MCQs."""
    logging.info(f"Starting simplified MCQ pipeline for chunk: {text_chunk[:100]}...")
    has_errors = False
    
    try:
        # Dynamic formula for number of MCQs
        num_mcqs = max(1, min(10, len(text_chunk.split()) // 100))
        
        generated_mcqs = await run_batch_mcq_generator(text_chunk, extracted_formulas, num_mcqs)
        
        if not generated_mcqs:
            logging.warning("MCQ generator returned no valid MCQs.")
            has_errors = True
            return [], has_errors

        final_mcqs = [mcq.model_dump() for mcq in generated_mcqs]
        
        logging.info(f"MCQ pipeline finished, producing {len(final_mcqs)} MCQs.")
        return final_mcqs, has_errors

    except Exception as e:
        logging.error(f"An unexpected critical error occurred in the MCQ pipeline: {e}", exc_info=True)
        return [], True

