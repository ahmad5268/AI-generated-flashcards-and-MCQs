import asyncio
import logging
import openai
import groq
from typing import List, Optional
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from . import chain  # This now correctly imports the 'chain' object from __init__.py

async def async_generate_with_groq(prompt_text: str, previous_items: Optional[List[str]] = None, max_retries=3, initial_delay=5) -> str:
    """
    Asynchronously generates content using the Groq API, with de-duplication and robust retry logic.
    """
    if not chain:
        raise ConnectionError("Groq model chain not initialized.")

    # Append a de-duplication instruction if previous items are provided
    if previous_items:
        existing_items_str = "\n".join(f"- {item}" for item in previous_items)
        prompt_text += f"\n\nIMPORTANT: Avoid generating items that are similar to the following:\n{existing_items_str}"

    prompt_template = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful assistant. Generate content based on the user's request. Be concise and accurate."),
        ("human", "{user_prompt}")
    ])
    
    generation_chain = prompt_template | chain | StrOutputParser()
    
    for attempt in range(max_retries):
        try:
            # Invoke the chain asynchronously
            response = await generation_chain.ainvoke({"user_prompt": prompt_text})
            return response
        except asyncio.CancelledError:
            # Don’t swallow cancellations
            raise
        except (openai.RateLimitError, groq.RateLimitError) as e:
            status_code = e.status_code if hasattr(e, 'status_code') else 429

            if attempt < max_retries - 1:
                delay = initial_delay * (2 ** attempt)
                logging.warning(f"Rate limit error with status {status_code}. Retrying in {delay} seconds...")
                await asyncio.sleep(delay)
            else:
                logging.error(f"Max retries reached for rate limit error {status_code}. Aborting.")
                raise e
        # Catch other API-related errors (non-rate-limit)
        except Exception as e:
            # Prefer SDK-specific API errors if available, otherwise log and propagate
            logging.error(f"Unhandled API error: {e}", exc_info=True)
            if attempt < max_retries - 1:
                await asyncio.sleep(initial_delay * (2 ** attempt))
            else:
                raise e
    
    return ""