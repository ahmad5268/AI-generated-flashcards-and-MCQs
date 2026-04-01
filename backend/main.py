# main.py

from fastapi import FastAPI, UploadFile, File, HTTPException, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional, Any, Tuple, Union
import pandas as pd
import numpy as np
import torch
import re
import logging
import os
from sentence_transformers import SentenceTransformer, util
import joblib
from contextlib import asynccontextmanager
import textstat
import nltk
from pathlib import Path
import asyncio
import json
from dotenv import load_dotenv

# Best practice: Load environment variables from .env file at the very top.
load_dotenv()

# === Local modules ===
from .model_DL import DifficultyClassifier
from .dl_utils import load_dl_model, predict_difficulty_for_mcqs
from .llm_utils import async_generate_with_groq 
from .notes_processer import process_uploaded_files
from .mcq_pipeline import generate_mcq_pipeline
from .flashcard_pipeline import generate_flashcard_pipeline
from .text_utils import chunk_text, format_scientific_text, extract_formulas
# --- Supabase and new Auth ---
from supabase import acreate_client, AsyncClient
from .auth_supabase import get_current_user_id
# --- Environment and Supabase Client Setup ---
# This reads the variables from your .env file
supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_SERVICE_KEY")
# Create a single, reusable client instance
supabase: AsyncClient = None

ml_models: Dict[str, Any] = {}
BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR.parent / "saved_models" # Assuming saved_models is in the project root

async def process_file_concurrently(file: UploadFile) -> Dict[str, Any]:
    """
    Processes a single file in a separate thread to avoid blocking the main server process.
    """
    try:
        content = await file.read()
        if not content:
            return {"filename": file.filename, "status": "error", "message": "File is empty", "text": None}
        
        # Run the blocking CPU-bound function in a thread pool
        text = await asyncio.to_thread(process_uploaded_files, file.filename, content)
        
        if text:
            return {"filename": file.filename, "status": "success", "text": text}
        else:
            return {"filename": file.filename, "status": "warning", "message": "No text extracted", "text": None}
    except Exception as e:
        logging.error(f"Error processing {file.filename}: {str(e)}")
        return {"filename": file.filename, "status": "error", "message": str(e), "text": None}


# --- FastAPI Lifespan for loading models on startup ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # This code runs ONCE when the server starts up.
    global supabase
    print("INFO:     Server starting up...")
     # 0. Initialize Supabase client asynchronously
    logging.info("Initializing Supabase client...")
    if not supabase_url or not supabase_key:
        # This check prevents the app from starting without proper configuration.
        raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in environment.")
    supabase = await acreate_client(supabase_url, supabase_key)
    logging.info("Supabase client initialized successfully.")
    
    # 1. Download NLTK data robustly.
    # nltk.download is idempotent; it won't re-download if data is present and correct.
    # This is simpler and more reliable than using nltk.data.find().
    print("INFO:     Ensuring NLTK data is available...")
    nltk_packages = ['punkt', 'averaged_perceptron_tagger', 'maxent_ne_chunker', 'words']
    for package in nltk_packages:
        try:
            nltk.download(package, quiet=True)
        except Exception as e:
            print(f"FATAL:    Failed to download NLTK package '{package}': {e}")
            # This is a critical failure, the app likely can't run without it.
            raise
    print("INFO:     NLTK check complete.")

     # 2. Load ML/DL models
    logging.info("Loading models...")
    ml_models['device'] = 'cuda' if torch.cuda.is_available() else 'cpu'
    logging.info(f"Using device: {ml_models['device']}")
    
    try:
        if not MODEL_DIR.exists():
            raise FileNotFoundError(f"Model directory not found: {MODEL_DIR}")
        
        # FIX: Centralize all model loading here
        ml_models['clf'] = joblib.load(MODEL_DIR / "mcq_quality_filter.pkl")
        ml_models['embed_model'] = SentenceTransformer('all-MiniLM-L6-v2', device=ml_models['device'])
        ml_models['dl_embedder'] = SentenceTransformer('all-mpnet-base-v2', device=ml_models['device']) # For difficulty prediction
        ml_models['dl_model'] = load_dl_model(
            model_path=str(MODEL_DIR / "difficulty_classifier_best.pt"),
            device=ml_models['device']
        )
        logging.info("All models loaded successfully.")
    except FileNotFoundError as e:
        logging.critical(f"FATAL: Could not load model file: {e}. Please ensure model files are in 'saved_models/'.")
        raise e

    # 3. Initialize API semaphore
    ml_models['api_semaphore'] = asyncio.Semaphore(1)
    logging.info("API concurrency limiter initialized.")
    
    yield
    
    logging.info("Server shutting down...")
    ml_models.clear()


app = FastAPI(lifespan=lifespan)

# === CORS ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
#This includes all the routes like /login, /register, /logout, etc.
# provided by fastapi-users.



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# === Request schema ===
# --- Pydantic Models for API Request/Response ---
# We define these here now that schemas.py is deleted.

class GenerationRequest(BaseModel):
    note_id: str # Changed from int to str to handle UUIDs

class FlashcardResponse(BaseModel):
    flashcards: List[Dict[str, str]]

class MCQResponse(BaseModel):
    mcqs: List[Dict[str, Any]]

class NoteCreate(BaseModel):
    title: str
    content: str

class NoteRead(NoteCreate):
    id: str # Changed from int to str to handle UUIDs
    
class RegenerateRequest(BaseModel):
    text: str


class FileProcessResult(BaseModel):
    filename: str
    status: str
    message: Optional[str] = None
    text: Optional[str] = None

class UploadResponse(BaseModel):
    results: List[FileProcessResult]
    combined_text: str


# === Helpers ===




def extract_features_from_mcq(mcq_dict: Dict[str, Any]) -> List[float]:
    q_text = str(mcq_dict.get('question', ''))
    options = mcq_dict.get('options', {})
    answer_key = mcq_dict.get('answer', '')
    
    q_length = len(q_text)
    q_readability = textstat.flesch_reading_ease(q_text) if q_text else 100
    has_qmark = int(q_text.strip().endswith("?"))

    option_lengths = [len(str(opt)) for opt in options.values() if str(opt).strip()]
    opt_len_mean = np.mean(option_lengths) if option_lengths else 0
    opt_len_std = np.std(option_lengths) if option_lengths else 0
    num_options_filled = len(option_lengths)

    correct_text = str(options.get(answer_key, ""))
    distractors = [str(v) for k, v in options.items() if k != answer_key and str(v).strip()]
    
    avg_sim = 0.0
    if correct_text.strip() and distractors:
        try:
            # Use the embedder loaded for this purpose
            embeddings = ml_models['embed_model'].encode([correct_text] + distractors)
            sims = util.cos_sim(embeddings[0], embeddings[1:])
            avg_sim = sims.mean().item()
        except Exception as e:
            logging.warning(f"Could not compute embedding similarity for MCQ: {e}")

    return [q_length, q_readability, has_qmark, opt_len_mean, opt_len_std, num_options_filled, avg_sim]

# === Prompt Builders ===

# === Routes ===

@app.post("/api/generate_flashcards", response_model=FlashcardResponse)
async def generate_flashcards_endpoint(req: GenerationRequest, user_id: str = Depends(get_current_user_id)):
    """
    Generates flashcards for a given note_id.
    First, it checks the database for a cached result.
    If no cache exists, it generates, saves, and then returns the result.
    """
    # 1. Check for a cached result in Supabase
    try:
        # FIX: Use a standard query instead of .maybe_single() to avoid exceptions on "not found".
        # A standard query will return an empty list if no record is found, which is easier to handle.
        cached_response = await supabase.table("flashcards_set").select("flashcards_json").eq("note_id", req.note_id).execute()
        if cached_response.data and cached_response.data[0].get("flashcards_json"):
            logger.info(f"Cache HIT for flashcards on note_id: {req.note_id}")
            return {"flashcards": json.loads(cached_response.data[0]["flashcards_json"])}
    except Exception as e:
        logger.error(f"Error checking flashcard cache in Supabase: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Could not connect to database to check cache.")

    # 2. If no cache, get the note content from Supabase, ensuring ownership
    logger.info(f"Cache MISS for flashcards on note_id: {req.note_id}. Generating new set.")
    try:
        note_response = await supabase.table("notes").select("content").eq("id", req.note_id).eq("owner_id", user_id).single().execute()
        note_content = note_response.data.get("content")
    except Exception: # Catches errors from .single() if no row is found
        logger.warning(f"User {user_id} tried to access non-existent or unauthorized note {req.note_id}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found or you do not have permission to access it.")

    if not note_content:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note content is empty.")

    try:
        chunks = chunk_text(note_content)
        if not chunks:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Input text is too short to process.")

        async def process_chunk(chunk: str) -> Tuple[List[Dict], bool]:
            async with ml_models['api_semaphore']:
                formulas = extract_formulas(chunk)
                return await generate_flashcard_pipeline(chunk, formulas)

        pipeline_tasks = [process_chunk(chunk) for chunk in chunks]
        results_from_pipelines = await asyncio.gather(*pipeline_tasks, return_exceptions=True)

        all_flashcards = []
        any_pipeline_failed = False

        # Process results from asyncio.gather robustly
        for result in results_from_pipelines:
            if isinstance(result, Exception):
                logging.error(f"A flashcard pipeline run failed entirely: {result}")
                any_pipeline_failed = True
            elif isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], list):
                cards, has_errors = result
                all_flashcards.extend(cards)
                if has_errors:
                    any_pipeline_failed = True
            else:
                logging.error(f"Received an unexpected result from a pipeline: {result}")
                any_pipeline_failed = True

        if not all_flashcards:
            if any_pipeline_failed:
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The content generation service failed. Please try again later.")
            else:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No flashcards could be generated from the provided text.")
        
        for card in all_flashcards:
            card['question'] = format_scientific_text(card.get('question', ''))
            card['answer'] = format_scientific_text(card.get('answer', ''))
            # 4. Save the generated flashcards to Supabase
        try:
            await supabase.table("flashcards_set").insert({
                "note_id": req.note_id,
                "flashcards_json": json.dumps(all_flashcards)
            }).execute()
            logger.info(f"Successfully cached new flashcard set for note_id: {req.note_id}")
        except Exception as e:
            logger.error(f"Failed to cache flashcards for note {req.note_id}: {e}")
            # We can still return the result to the user even if caching fails

        return {"flashcards": all_flashcards}
    except Exception as e:
        logging.error(f"Critical error in /api/generate_flashcards endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected server error occurred.")


@app.post("/api/generate_mcqs", response_model=MCQResponse)
async def generate_mcqs_endpoint(req: GenerationRequest, user_id: str = Depends(get_current_user_id)):
    """
     Generates MCQs for a given note_id, with Supabase caching.
    """
    # 1. Check for a cached result in Supabase
    try:
        # FIX: Use a standard query instead of .maybe_single() to avoid exceptions on "not found".
        cached_response = await supabase.table("mcqs_set").select("mcqs_json").eq("note_id", req.note_id).execute()
        if cached_response.data and cached_response.data[0].get("mcqs_json"):
            logger.info(f"Cache HIT for MCQs on note_id: {req.note_id}")
            return {"mcqs": json.loads(cached_response.data[0]["mcqs_json"])}
    except Exception as e:
        logger.error(f"Error checking MCQ cache in Supabase: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Could not connect to database to check cache.")

    # 2. If no cache, get the note content from Supabase, ensuring ownership
    logger.info(f"Cache MISS for MCQs on note_id: {req.note_id}. Generating new set.")
    try:
        note_response = await supabase.table("notes").select("content").eq("id", req.note_id).eq("owner_id", user_id).single().execute()
        note_content = note_response.data.get("content")
    except Exception: # Catches errors from .single() if no row is found
        logger.warning(f"User {user_id} tried to access non-existent or unauthorized note {req.note_id}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found or you do not have permission to access it.")

    if not note_content:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note content is empty.")

    try:
        chunks = chunk_text(note_content)
        if not chunks:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Input text is too short to process.")

        async def process_chunk(chunk: str) -> Tuple[List[Dict], bool]:
            async with ml_models['api_semaphore']:
                formulas = extract_formulas(chunk)
                return await generate_mcq_pipeline(chunk, formulas)

        pipeline_tasks = [process_chunk(chunk) for chunk in chunks]
        results_from_pipelines = await asyncio.gather(*pipeline_tasks, return_exceptions=True)

        all_mcqs = []
        any_pipeline_failed = False

        # Process results from asyncio.gather robustly
        for result in results_from_pipelines:
            if isinstance(result, Exception):
                logging.error(f"An MCQ pipeline run failed entirely: {result}")
                any_pipeline_failed = True
            elif isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], list):
                mcqs, has_errors = result
                all_mcqs.extend(mcqs)
                if has_errors:
                    any_pipeline_failed = True
            else:
                logging.error(f"Received an unexpected result from a pipeline: {result}")
                any_pipeline_failed = True

        if not all_mcqs:
            if any_pipeline_failed:
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The content generation service failed. Please try again later.")
            else:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No MCQs could be generated from the provided text.")

        # Post-processing with ML/DL models
        try:
            for mcq in all_mcqs:
                mcq['question'] = format_scientific_text(mcq.get('question', ''))
                mcq['explanation'] = format_scientific_text(mcq.get('explanation', ''))
                if isinstance(mcq.get('options'), dict):
                    for key, val in mcq['options'].items():
                        mcq['options'][key] = format_scientific_text(val)
            
            feature_list = [extract_features_from_mcq(mcq) for mcq in all_mcqs]
            feature_df = pd.DataFrame(feature_list)
            preds = ml_models['clf'].predict(feature_df)
            quality_mcqs = [mcq for mcq, pred in zip(all_mcqs, preds) if pred == 1]

            if quality_mcqs:
                # FIX: Pass all required dependencies to the prediction function
                final_mcqs = predict_difficulty_for_mcqs(
                    mcq_list=quality_mcqs,
                    model=ml_models['dl_model'],
                    embedder=ml_models['dl_embedder'],
                    device=ml_models['device']
                )
                difficulty_map = {0: "Easy", 1: "Medium", 2: "Hard"}
                for mcq in final_mcqs:
                    mcq["difficulty"] = difficulty_map.get(mcq.get("predicted_difficulty"), "Unknown")
            else:
                final_mcqs = []
        except Exception as e:
            logging.error(f"Error during ML/DL post-processing: {e}. Returning MCQs without filtering.")
            final_mcqs = all_mcqs
        
        # 4. Save the generated MCQs to Supabase
        try:
            await supabase.table("mcqs_set").insert({
                "note_id": req.note_id,
                "mcqs_json": json.dumps(final_mcqs)
            }).execute()
            logger.info(f"Successfully cached new MCQ set for note_id: {req.note_id}")
        except Exception as e:
            logger.error(f"Failed to cache MCQs for note {req.note_id}: {e}")
            # We can still return the result to the user even if caching fails

        return {"mcqs": final_mcqs}
    except Exception as e:
        logging.error(f"Critical error in /api/generate_mcqs endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected server error occurred.")


@app.post("/api/regenerate_mcq")
async def regenerate_mcq_endpoint(req: RegenerateRequest, user_id: str = Depends(get_current_user_id)):
    """
    Regenerates a single MCQ using the full, robust pipeline for maximum quality.
    """
    try:
        formulas = extract_formulas(req.text)
        # The pipeline returns a tuple: (list_of_mcqs, has_errors_bool)
        mcqs, has_errors = await generate_mcq_pipeline(req.text, formulas)

        if has_errors or not mcqs:
            raise HTTPException(status_code=502, detail="Pipeline failed to regenerate a valid MCQ.")

        new_mcq = mcqs[0]

        try:
            # FIX: Pass all required dependencies to the prediction function
            filtered_list = predict_difficulty_for_mcqs(
                mcq_list=[new_mcq],
                model=ml_models['dl_model'],
                embedder=ml_models['dl_embedder'],
                device=ml_models['device']
            )
            if filtered_list:
                difficulty_map = {0: "Easy", 1: "Medium", 2: "Hard"}
                final_mcq = filtered_list[0]
                final_mcq["difficulty"] = difficulty_map.get(final_mcq.get("predicted_difficulty"), "Unknown")
                return {"mcq": final_mcq}
        except Exception as e:
            logging.error(f"Post-processing failed for regenerated MCQ: {e}")
        
        # Fallback to returning the MCQ without difficulty if post-processing fails
        return {"mcq": new_mcq}

    except Exception as e:
        logging.error(f"Error in /api/regenerate_mcq: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred during MCQ regeneration.")

    
@app.post("/api/upload_notes")
async def upload_notes(files: List[UploadFile] = File(...), user_id: str = Depends(get_current_user_id)):
    """
    Accepts multiple files, processes each using notes_processer.py,
    and returns the combined extracted text with detailed processing info.
    """
    try:
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        tasks = [process_file_concurrently(file) for file in files]

        # 2. Run all file processing tasks in parallel and wait for them to complete.
        #    asyncio.gather executes all awaitables concurrently.
        results = await asyncio.gather(*tasks)

        sanitized_texts = []
        processing_results = []
        
        for res in results:
            # The helper function returns a dict with 'text' and other info.
            # We pop 'text' to avoid duplicating it in the final response.
            text = res.pop("text", None)
            if res.get('status') == 'success' and text:
                # Sanitize the text to handle problematic backslashes that can cause
                # errors during JSON serialization or database insertion.
                sanitized_text = text.replace('\\', '\\\\')
                sanitized_texts.append(sanitized_text)

                # Add text_length to the result for the frontend.
                res['text_length'] = len(text)
                res['message'] = f"Successfully extracted {len(text)} characters"
            
            processing_results.append(res)

        combined_text = "\n\n".join(sanitized_texts) if sanitized_texts else ""
        
        return {
            "results": processing_results,
            "combined_text": combined_text
        }
    except Exception as e:
        logger.error(f"Error in upload_notes endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
@app.post("/api/notes", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def create_note(note: NoteCreate, user_id: str = Depends(get_current_user_id)):
    # Creates a new note in Supabase for the authenticated user.
    try:
        note_data = {"title": note.title, "content": note.content, "owner_id": user_id}
        response = await supabase.table("notes").insert(note_data).execute()

        if response.data:
            new_note = response.data[0]
            logger.info(f"User {user_id} created note with ID: {new_note['id']}")
            return new_note
        else:
            logger.error(f"Supabase note insertion failed for user {user_id}: {response.error}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create note.")
    except Exception as e:
        logger.error(f"Error in create_note endpoint: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred.")

@app.get("/api/notes/me", response_model=List[NoteRead])
async def get_my_notes(user_id: str = Depends(get_current_user_id)):
    """Retrieves all notes for the currently authenticated user."""
    response = await supabase.table("notes").select("*").eq("owner_id", user_id).execute()
    return response.data if response.data else []


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
