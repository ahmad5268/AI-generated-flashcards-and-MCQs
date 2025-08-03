# main.py

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import pandas as pd
import numpy as np
import torch
import joblib
import re
import logging
import os
import requests
from sentence_transformers import SentenceTransformer, util
from contextlib import asynccontextmanager
import textstat
import nltk
from pathlib import Path
import asyncio


# === Local modules ===
from .model_DL import DifficultyClassifier
from .dl_utils import load_dl_model, predict_difficulty_for_mcqs
from .ollama import async_generate_with_ollama 
from .notes_processer import process_uploaded_files
models = {}
BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR.parent / "saved_models" # Assuming saved_models is in the project root

async def process_file_concurrently(file: UploadFile):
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
    print("INFO:     Server starting up...")
    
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
    print("INFO:     Loading models...")
    models['device'] = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"INFO:     Using device: {models['device']}")
    
    try:
        if not MODEL_DIR.exists():
            raise FileNotFoundError(f"Model directory not found: {MODEL_DIR}")
        # Load ML model
        models['clf'] = joblib.load(MODEL_DIR / "mcq_quality_filter.pkl")
        models['embed_model'] = SentenceTransformer('all-MiniLM-L6-v2', device=models['device'])
        
        # Load DL model
        dl_model = DifficultyClassifier(input_dim=775)
        state_dict = torch.load("saved_models/difficulty_classifier_best.pt", map_location=models['device'])
        dl_model.load_state_dict(state_dict)
        dl_model.to(models['device'])
        dl_model.eval()
        models['dl_model'] = dl_model
        
        print("INFO:     Models loaded successfully.")
    except FileNotFoundError as e:
        print(f"FATAL:    Could not load model file: {e}. Please ensure model files are in 'saved_models/'.")
        # In a real app, you might want to exit or handle this more gracefully
        raise e

    yield # The application runs here
    # This code runs ONCE when the server shuts down.
    print("INFO:     Server shutting down...")
    models.clear()


app = FastAPI(lifespan=lifespan)

# === CORS ===
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost", 
        "http://frontend", 
        "http://localhost:80", 
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# === Request schema ===
class NotesRequest(BaseModel):
    text: str

# === Helpers ===
def chunk_text(text, max_words=400):
    from nltk.tokenize import sent_tokenize
    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = ""
    current_count = 0

    for sent in sentences:
        words = sent.split()
        if current_count + len(words) <= max_words:
            current_chunk += " " + sent
            current_count += len(words)
        else:
            chunks.append(current_chunk.strip())
            current_chunk = sent
            current_count = len(words)
    if current_chunk:
        chunks.append(current_chunk.strip())
    return chunks

# Unicode superscript and subscript maps (including minus, letters, etc.)
SUPERSCRIPT_MAP = str.maketrans(
    "0123456789+-=()nijkabderstABDEGHIJKLMNOPRTUVWcfoxyzghlmu",
    "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱʲᵏᵃᵇᵈᵉʳˢᵗᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵀᵁⱽᵂᶜᶠᵒˣʸᶻᵍʰˡᵐᵘ"
)
SUBSCRIPT_MAP = str.maketrans(
    "0123456789+-=()aeijorstuvxn",
    "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑᵢⱼₒᵣₛₜᵤᵥₓₙ"
)

# Map for Greek and scientific symbols (expand as needed)
SYMBOL_MAP = {
    # Math operators and relations
    '->': '→',
    '<-': '←',
    '<=': '≤',
    '>=': '≥',
    '!=': '≠',
    '+-': '±',
    '...': '…',
    'sqrt': '√',
    'infty': '∞',
    'approx': '≈',
    'propto': '∝',
    'neq': '≠',
    'equiv': '≡',
    'cdot': '⋅',
    'times': '×',
    'div': '÷',
    'subset': '⊂',
    'supset': '⊃',
    'subseteq': '⊆',
    'supseteq': '⊇',
    'perp': '⊥',
    'parallel': '∥',
    'angle': '∠',
    'deg': '°',
    'ohm': 'Ω',

    # Calculus and algebra
    'int': '∫',
    'sum': '∑',
    'prod': '∏',
    'partial': '∂',
    'nabla': '∇',

    # Greek letters (lowercase and uppercase)
    'alpha': 'α',
    'beta': 'β',
    'gamma': 'γ',
    'delta': 'δ',
    'epsilon': 'ε',
    'zeta': 'ζ',
    'eta': 'η',
    'theta': 'θ',
    'iota': 'ι',
    'kappa': 'κ',
    'lambda': 'λ',
    'mu': 'μ',
    'nu': 'ν',
    'xi': 'ξ',
    'omicron': 'ο',
    'pi': 'π',
    'rho': 'ρ',
    'sigma': 'σ',
    'tau': 'τ',
    'upsilon': 'υ',
    'phi': 'φ',
    'chi': 'χ',
    'psi': 'ψ',
    'omega': 'ω',

    'Alpha': 'Α',
    'Beta': 'Β',
    'Gamma': 'Γ',
    'Delta': 'Δ',
    'Epsilon': 'Ε',
    'Zeta': 'Ζ',
    'Eta': 'Η',
    'Theta': 'Θ',
    'Iota': 'Ι',
    'Kappa': 'Κ',
    'Lambda': 'Λ',
    'Mu': 'Μ',
    'Nu': 'Ν',
    'Xi': 'Ξ',
    'Omicron': 'Ο',
    'Pi': 'Π',
    'Rho': 'Ρ',
    'Sigma': 'Σ',
    'Tau': 'Τ',
    'Upsilon': 'Υ',
    'Phi': 'Φ',
    'Chi': 'Χ',
    'Psi': 'Ψ',
    'Omega': 'Ω',

    # Other common math/physics
    'hbar': 'ℏ',
    'bra': '⟨',
    'ket': '⟩',
    'dagger': '†',
    'ell': 'ℓ',
    'Re': 'ℜ',
    'Im': 'ℑ',
    'aleph': 'ℵ',
    'wp': '℘',
    'forall': '∀',
    'emptyset': '∅',
    'notin': '∉',
    'ni': '∋',
    'wedge': '∧',
    'vee': '∨',
    'cap': '∩',
    'cup': '∪',
    'int': '∫',
    'oint': '∮',
    'sim': '∼',
    'simeq': '≃',
    'cong': '≅',
    'asymp': '≈',

    # Financial symbols
    'usd': '$',
    'eur': '€',
    'gbp': '£',
    'yen': '¥',
    'rs': '₨',
    'btc': '₿',
    'cent': '¢',

    # Units and constants
    'degC': '°C',
    'degF': '°F',
    'mol': 'mol',
    'Pa': 'Pa',
    'atm': 'atm',
    'Hz': 'Hz',
    'J': 'J',
    'N': 'N',
    'kg': 'kg',
    'm': 'm',
    'cm': 'cm',
    'mm': 'mm',
    'μm': 'µm',
    'nm': 'nm',
    
}

def format_scientific_text(text):
       # Scientific notation (e.g., 1.2e-5 → 1.2×10⁻⁵)
    text = re.sub(r'(\d+(?:\.\d+)?)e([+-]?\d+)',
                  lambda m: f"{m.group(1)}×10{m.group(2).translate(SUPERSCRIPT_MAP)}",
                  text, flags=re.IGNORECASE)

    # LaTeX-style superscripts/subscripts
    text = re.sub(r'([A-Za-z0-9α-ωΑ-Ω])\^\{([^{}]+)\}',
                  lambda m: m.group(1) + m.group(2).translate(SUPERSCRIPT_MAP), text)
    text = re.sub(r'([A-Za-z0-9α-ωΑ-Ω])_\{([^{}]+)\}',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP), text)

    # Special: Combined chemical charge notation: CO_3^{2-}
    text = re.sub(r'([A-Za-z0-9]+)_\{(\d+)\}\^\{([+\-]?\d+)\}',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP) + m.group(3).translate(SUPERSCRIPT_MAP), text)

    # Inline power notation: x^2
    text = re.sub(r'([A-Za-zα-ωΑ-Ω0-9\)])\^([A-Za-z0-9+\-]+)',
                  lambda m: m.group(1) + m.group(2).translate(SUPERSCRIPT_MAP), text)

    # Simple subscripts: H2O → H₂O
    text = re.sub(r'([A-Za-zα-ωΑ-Ω\)])(\d+)',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP), text)

    # Single-character subscripts like x_0
    text = re.sub(r'([A-Za-zα-ωΑ-Ω])_([0-9aeijorstuvxnkgh])',
                  lambda m: m.group(1) + m.group(2).translate(SUBSCRIPT_MAP), text)

    # Replace math/Greek/etc. keywords using SYMBOL_MAP
    for k, v in SYMBOL_MAP.items():
        if k == 'int':
            text = re.sub(r'(?<!\w)int(?!\w)', v, text, flags=re.IGNORECASE)
        else:
            text = re.sub(rf'\b{re.escape(k)}\b', v, text, flags=re.IGNORECASE)

    # Recursively process inside $...$ if needed
    def latex_inline_replacer(match):
        return format_scientific_text(match.group(1))
    text = re.sub(r'\$([^$]+)\$', latex_inline_replacer, text)

    return text


def extract_formulas(text):
    lines = text.split("\n")
    """
    Extracts mathematical formulas including:
    - Negative exponents (x⁻¹, y⁻²)
    - Unicode subscripts/superscripts (₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁻)
    - Greek letters (α-ω, Α-Ω)
    - Calculus (∂, ∇, ∮, etc.)
    - Linear algebra (⋅, ×, ⊗, etc.)
    - Relations (∼, ≅, ≡, etc.)
    - Operators (⊕, ⊖, ⊙, etc.)
    - Matrices/brackets ([], {}, ⟦⟧, etc.)
    """
    patterns = [
        # 1. Equations with assignments (x = ...)
        r'(?:^|\s)([A-Za-zα-ωΑ-Ω][\wα-ωΑ-Ω₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁻_]*\s*=[^=\n]+)',
        
        # 2. Standalone math expressions (now with ⁻ support)
        r'''(?:^|\s)((?:
            [\(\{\[]?  # Optional opening brackets
            [A-Za-zα-ωΑ-Ω0-9₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁻_]+  # Variables/numbers (added ⁻)
            (?:[\s+\-*/^×÷⋅⊙⊘⊕⊖⊗⊘=∼≅≈≡≠≤≥≪≫→⇒⇔∈∉⊆⊂∅∪∩∇∂∮∯∰∑∏]  # Operators
            [\(\{\[]?
            [A-Za-zα-ωΑ-Ω0-9₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁻_]+)+  # More vars/numbers (added ⁻)
            [\)\}\]]?  # Optional closing brackets
        ))''',
        
        # 3. Greek letters/standalone symbols
        r'(?:^|\s)([α-ωΑ-Ω∂∆∇∏∑∫∮∯∰⊕⊗⊙⊘→⇒⇔∈∉⊆⊂])',
        
        # 4. Vectors/matrices
        r'(?:\\vec\{[^}]+\}|\\mathbf\{[^}]+\}|[A-Za-zα-ωΑ-Ω]\s*→\s*[A-Za-zα-ωΑ-Ω])',
        
        # 5. LaTeX-style formulas ($...$)
        r'(\$[^$]+\$)'
    ]
    formulas = []
    for line in lines:
        line = line.strip()
        for pattern in patterns:
            matches = re.findall(pattern, line, re.VERBOSE)
            for match in matches:
                if isinstance(match, tuple):  # Handle capture groups
                    match = next(m for m in match if m)
                if match and len(match) >= 2:  # Minimum length check
                    formulas.append(match)
    return list(set(formulas))  # Remove duplicates

def extract_features_from_mcq(mcq_dict):
    q_text = str(mcq_dict['question'])
    q_length = len(q_text)
    q_readability = textstat.flesch_reading_ease(q_text)
    has_qmark = int(q_text.strip().endswith("?"))

    options = mcq_dict['options']
    option_lengths = [len(str(opt)) for opt in options.values() if str(opt).strip()]
    opt_len_mean = np.mean(option_lengths) if option_lengths else 0
    opt_len_std = np.std(option_lengths) if option_lengths else 0
    num_options_filled = len(option_lengths)

    correct = str(options.get(mcq_dict['answer'], ""))
    distractors = [str(v) for k, v in options.items() if k != mcq_dict['answer'] and str(v).strip()]
    if correct.strip() and distractors:
        embeddings = models['embed_model'].encode([correct] + distractors)
        sims = [util.cos_sim(embeddings[0], embeddings[i+1]).item() for i in range(len(distractors))]
        avg_sim = np.mean(sims)
    else:
        avg_sim = 0.0

    return [q_length, q_readability, has_qmark, opt_len_mean, opt_len_std, num_options_filled, avg_sim]

# === Prompt Builders ===
def build_flashcard_prompt(chunk, num_flashcards, extracted_formulas=None):
    if extracted_formulas:
        formulas_list = "\n".join(f"- {f}" for f in extracted_formulas)
        formulas_section = f"📐 KEY FORMULAS TO FOCUS ON:\n{formulas_list}\n\n"
        instruction = (
            "🎯 COGNITIVE PRIORITY: Design flashcards that transform abstract formulas into concrete understanding. "
            "For each formula, engage multiple learning pathways: "
            "(1) CONCEPTUAL: What does this formula represent in the real world? "
            "(2) PROCEDURAL: Break down each variable and its role in the calculation "
            "(3) CONTEXTUAL: Provide a worked example with realistic numbers "
            "(4) TRANSFER: Connect to a relatable, everyday application "
            "Use the 'Bridge Method': start with familiar concepts, build bridges to new knowledge."
        )
    else:
        formulas_section = ""
        instruction = (
            "🎯 COGNITIVE PRIORITY: Create flashcards that activate deep processing and meaningful connections. "
            "Apply the 'Triple-Layer Learning' approach: "
            "(1) SURFACE: What is the essential definition? "
            "(2) DEEP: How does this connect to bigger concepts or prior knowledge? "
            "(3) TRANSFER: When and why would someone use this in practice? "
            "Make abstract concepts tangible through analogies that match the learner's experience level."
        )

    return f"""
🧠 ROLE: You are a Master Learning Architect with expertise in cognitive science, educational psychology, and memory optimization. You specialize in transforming complex academic content into memorable, interconnected knowledge structures.

🎯 MISSION: Create exactly {num_flashcards} scientifically-optimized flashcards that maximize retention, understanding, and knowledge transfer.

🔬 LEARNING SCIENCE FOUNDATION:
- Spacing Effect: Design for spaced repetition effectiveness
- Testing Effect: Create questions that strengthen retrieval pathways  
- Elaboration Effect: Build rich connections between concepts
- Dual Coding Theory: Engage both verbal and visual processing
- Schema Building: Connect new information to existing knowledge frameworks

📋 ENHANCED REQUIREMENTS:

✅ COGNITIVE ENGAGEMENT:
- Questions mirror natural curiosity patterns ("Why does...", "How would...", "What happens when...")
- Trigger active retrieval, not passive recognition
- Create productive cognitive load without overwhelming

✅ PEDAGOGICAL EXCELLENCE:
- Use "Explain-Example-Apply" structure in answers
- Bridge abstract concepts to concrete experiences
- Include prediction/estimation opportunities where relevant
- Address common misconceptions preemptively

✅ MEMORY OPTIMIZATION:
- Chunk information into 3-5 meaningful units per answer
- Use vivid, unusual analogies that create memorable mental images
- Include emotional or personal connection hooks
- Create inter-card connections for knowledge web building

🧪 QUALITY CHECKPOINTS - Ask yourself:
1. "Would a student understand this without the textbook?"
2. "Does this create an 'aha!' moment or deeper insight?"
3. "Can the student apply this knowledge in a new situation?"
4. "Is the analogy accurate AND memorable?"

📝 PRECISION FORMAT (maintain exactly):

Card 1:
Q: [Natural, curiosity-driven question that requires deep retrieval]
A: [Layered answer: Definition + Concrete Example + Memorable Analogy + Connection to bigger picture]

Card 2:
Q: [Natural, curiosity-driven question that requires deep retrieval]
A: [Layered answer: Definition + Concrete Example + Memorable Analogy + Connection to bigger picture]

{formulas_section}

🎓 COGNITIVE STRATEGY:
{instruction}

📚 SOURCE MATERIAL:
{chunk}

🔄 SELF-VALIDATION: Before finalizing each card, verify:
- Does this promote understanding over memorization?
- Will students remember this a month from now?
- Does it connect to their existing knowledge?
- Is the cognitive load appropriate?

⚠️ CRITICAL OUTPUT RULE: Generate ONLY the flashcards in the exact format specified. No headers, commentary, or additional text beyond the cards themselves.
"""

def build_mcq_prompt(chunk, num_mcqs, extracted_formulas):
    if extracted_formulas:
        formulas_list = "\n".join(f"- {f}" for f in extracted_formulas)
        formulas_section = f"📐 KEY FORMULAS TO FOCUS ON:\n{formulas_list}\n\n"
        instruction = (
            "🎯 ASSESSMENT MASTERY PRIORITY: Design calculation-based MCQs that reveal deep mathematical reasoning. "
            "Apply the 'Authentic Problem Framework': "
            "(1) CONTEXTUAL REALISM: Present scenarios students might encounter in practice "
            "(2) COGNITIVE DEMAND: Require multi-step reasoning, not just formula substitution "
            "(3) ERROR ANALYSIS: Create distractors that capture common calculation mistakes and conceptual errors "
            "(4) METACOGNITIVE AWARENESS: Include options that test understanding of when/why to use specific formulas "
            "Design questions that distinguish between students who truly understand vs. those who memorize procedures."
        )
    else:
        formulas_section = ""
        instruction = (
            "🎯 ASSESSMENT MASTERY PRIORITY: Create conceptual MCQs that probe the depth of understanding and transfer capability. "
            "Use the 'Layered Thinking Assessment': "
            "(1) KNOWLEDGE ACTIVATION: What concepts must students retrieve and connect? "
            "(2) APPLICATION CHALLENGE: How can students demonstrate understanding in novel contexts? "
            "(3) DISCRIMINATION POWER: What misconceptions reveal surface-level vs. deep learning? "
            "(4) COGNITIVE FLEXIBILITY: Can students adapt their knowledge to unexpected scenarios? "
            "Craft questions that expose the difference between genuine comprehension and rote learning."
        )

    return f"""
🧠 ROLE: You are a Master Assessment Psychologist with deep expertise in cognitive science, measurement theory, and learning diagnostics. You specialize in designing assessments that accurately measure understanding while promoting learning through the testing process itself.

🎯 MISSION: Generate exactly {num_mcqs} psychometrically sound MCQs that serve dual purposes: precise measurement of learning AND enhancement of understanding through thoughtful engagement.

🔬 ASSESSMENT SCIENCE FOUNDATION:
- Cognitive Load Theory: Balance complexity without overwhelming working memory
- Bloom's Taxonomy: Target higher-order thinking skills (apply, analyze, evaluate)
- Misconception Research: Leverage known student error patterns for authentic distractors
- Transfer Theory: Test ability to apply knowledge in novel, meaningful contexts
- Metacognitive Assessment: Reveal students' awareness of their own thinking processes

📋 ENHANCED REQUIREMENTS:

✅ COGNITIVE SOPHISTICATION:
- Questions demand synthesis, not just recognition or recall
- Scenarios require students to select relevant information and ignore irrelevant details
- Multiple valid reasoning paths may exist, but only one best answer
- Cognitive demand matches the learning objectives being assessed

✅ DISTRACTOR ENGINEERING:
- Each incorrect option represents a plausible, well-researched misconception
- Distractors reveal specific gaps in understanding or procedural errors
- Options are parallel in structure, length, and grammatical form
- No "throwaway" options - every choice provides diagnostic information

✅ AUTHENTIC ASSESSMENT:
- Real-world contexts that matter to students and professionals
- Problems require genuine decision-making, not just calculation
- Scenarios include appropriate complexity and ambiguity
- Questions prepare students for practical application

✅ LEARNING ENHANCEMENT:
- Process of answering teaches something valuable
- Wrong answers provide learning opportunities through explanation
- Questions build confidence in correct reasoning while exposing flawed logic
- Assessment experience mirrors real-world problem-solving demands

🧪 QUALITY VALIDATION MATRIX - Verify each question:

**COGNITIVE DEMAND**: Does this require meaningful thinking, not just memory?
**DISCRIMINATION**: Will this separate students who understand from those who don't?
**AUTHENTICITY**: Would professionals in this field face similar decisions?
**FAIRNESS**: Are all distractors equally plausible to someone with incomplete understanding?
**LEARNING VALUE**: Does engaging with this question enhance understanding?

⚠️ CRITICAL FORMAT RULES:
- Each option (A-E) must be a SINGLE, CONCISE answer choice
- NO explanations, calculations, or reasoning within the options themselves
- Options should be 1-2 sentences maximum
- Keep explanations separate in the "Explanation:" section only
- Do NOT include phrases like "By solving..." or "The answer is..." in options

📝 PRECISION FORMAT (maintain exactly):

--- START OF MCQ ---
Q: [Engaging scenario-based question requiring analysis/application/evaluation]
Options:
A) [Single, concise answer choice - NO internal explanations or calculations]
B) [Single, concise answer choice - NO internal explanations or calculations]  
C) [Single, concise answer choice - NO internal explanations or calculations]
D) [Single, concise answer choice - NO internal explanations or calculations]
E) [Single, concise answer choice - NO internal explanations or calculations]
Answer: [Correct Option Letter A/B/C/D/E]
Explanation: [Comprehensive analysis: Why correct answer demonstrates mastery + What each incorrect option reveals about student thinking + Learning insights]
--- END OF MCQ ---

{formulas_section}

🎓 ASSESSMENT STRATEGY:
{instruction}

📚 SOURCE MATERIAL:
{chunk}

🔍 DIAGNOSTIC FRAMEWORK: Each MCQ should function as a window into student thinking:
- **Correct Choice**: Reveals comprehensive understanding and appropriate application (can be any option A-E)
- **Incorrect Options**: Each represents a different misconception, procedural error, or incomplete reasoning pattern
- **Explanation**: Serves as a teaching tool that advances learning beyond the test

🎯 COGNITIVE ARCHITECTURE GOALS:
1. **Surface Processing** ❌ → **Deep Processing** ✅
2. **Pattern Matching** ❌ → **Principled Reasoning** ✅  
3. **Isolated Facts** ❌ → **Connected Understanding** ✅
4. **Test Anxiety** ❌ → **Learning Confidence** ✅

⚠️ CRITICAL OUTPUT RULE: Generate ONLY the MCQs in the exact format specified. No headers, commentary, or additional text beyond the questions themselves.

🧬 META-ASSESSMENT: After creating each question, mentally verify:
"If a student gets this wrong, will I understand exactly what they misunderstood and how to help them?"
"""

# === Routes ===

@app.post("/api/generate_flashcards")
async def generate_flashcards_endpoint(req: NotesRequest):
    try:
        notes_text = req.text
        chunks = chunk_text(notes_text, max_words=400)
        extracted_formulas = extract_formulas(notes_text)
        # Create a list of generation tasks to run in parallel
        tasks = []
        for chunk in chunks:
            num_flashcards = max(5, len(chunk.split()) // 100)
            prompt = build_flashcard_prompt(chunk, num_flashcards, extracted_formulas)
            tasks.append(async_generate_with_ollama(prompt))

        # Run all LLM calls concurrently and wait for them to complete
        generated_texts = await asyncio.gather(*tasks, return_exceptions=True)
        all_flashcards = []
        for cards_text in generated_texts:
            if isinstance(cards_text, Exception) or not cards_text.strip():
                if isinstance(cards_text, Exception):
                    logging.error(f"LLM call failed during flashcard generation: {cards_text}")
                continue
            cards_split = cards_text.split("Card ")
            for card in cards_split:
                if not card.strip():
                    continue
                try:
                    q_parts = card.split("Q:")
                    if len(q_parts) < 2:
                        logging.warning(f"⚠️ Missing 'Q:' in card: {card}")
                        continue
                    q_part = q_parts[1].split("A:")[0].strip()
                    a_parts = card.split("A:")
                    if len(a_parts) < 2:
                        logging.warning(f"⚠️ Missing 'A:' in card: {card}")
                        continue
                    a_part = a_parts[1].strip()
                    # Apply formatting
                    q_part = format_scientific_text(q_part)
                    a_part = format_scientific_text(a_part)
                    all_flashcards.append({
                        "question": q_part,
                        "answer": a_part
                    })
                except Exception as e:
                    logging.error(f"⚠️ Parsing error in card: {e}")
                    continue
        if not all_flashcards:
            raise HTTPException(status_code=404, detail="No flashcards could be generated. Please check your notes or Ollama connection.")
        return {"flashcards": all_flashcards}
    except Exception as e:
        logging.error(f"Error in /api/generate_flashcards: {str(e)}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred during flashcard generation.")
        return {"error": f"Error in /api/generate_flashcards: {str(e)}"}

@app.post("/api/generate_mcqs")
async def generate_mcqs_endpoint(req: NotesRequest):
    try:
        notes_text = req.text
        chunks = chunk_text(notes_text, max_words=400)
        extracted_formulas = extract_formulas(notes_text)
          # --- PERFORMANCE: Create all LLM tasks to run concurrently ---
        tasks = []
        for chunk in chunks:
            num_mcqs = max(3, len(chunk.split()) // 300)
            #  The de-duplication prompt is less effective in concurrent calls.
            # We will filter for duplicates after generation for better results.
            prompt = build_mcq_prompt(chunk, num_mcqs, extracted_formulas)
            tasks.append(async_generate_with_ollama(prompt))

        # --- PERFORMANCE: Run all LLM requests in parallel ---
        llm_results = await asyncio.gather(*tasks)
        mcqs_text = mcqs_text = "\n\n".join(llm_results)
        mcq_blocks = re.findall(r"--- START OF MCQ ---.*?--- END OF MCQ ---", mcqs_text, re.DOTALL)
        mcqs_parsed = []
        for raw in mcq_blocks:
            try:
                q_match = re.search(r"Q:\s*(.*?)\n", raw, re.DOTALL)
                if not q_match:
                    logging.warning(f"⚠️ Missing 'Q:' in MCQ block: {raw[:100]}...")  # Log first 100 chars
                    continue
                question = q_match.group(1).strip().replace("\n", " ")
                # Format question
                question = format_scientific_text(question)

                options_match = re.findall(r"([A-E])\)\s*(.*?)\n", raw)
                if len(options_match) != 5:
                    logging.warning(f"⚠️ Incorrect number of options in MCQ block: {raw[:100]}...")
                    continue

                options_temp = {opt[0]: opt[1].strip() for opt in options_match}
                clean_options = {}
                for k, v in options_temp.items():
                    v_lower = v.lower()
                    # Skip options that contain explanation-like phrases
                    explanation_indicators = [
                        "hence", "therefore", "explanation", "because", "option", "correct", "answer", 
                        "note", "remarks", "by solving", "we find", "this means", "thus", "so", 
                        "consequently", "as a result", "this gives", "calculating", "solving",
                        "the answer is", "the result is", "we get", "this yields"
                    ]
                    if any(indicator in v_lower for indicator in explanation_indicators):
                        logging.warning(f"⚠️ Skipping option due to explanation indicator: {v}")
                        continue
                    # Skip options that are too long (likely explanations)
                    if len(v.split()) > 25:
                        logging.warning(f"⚠️ Skipping option due to length: {v}")
                        continue
                    # Skip options that are just punctuation/symbols
                    if re.fullmatch(r"[^a-zA-Z0-9]+", v):
                        logging.warning(f"⚠️ Skipping option due to symbols: {v}")
                        continue
                    # Skip options that start with explanation-like patterns
                    if re.match(r"^(by|we|this|thus|so|hence|therefore|consequently)", v_lower.strip()):
                        logging.warning(f"⚠️ Skipping option due to starting pattern: {v}")
                        continue
                    clean_options[k] = v
                # Format each option
                clean_options = {k: format_scientific_text(v) for k, v in clean_options.items()}

                if len(clean_options) != 5:
                    logging.warning(f"⚠️ Not enough clean options, skipping MCQ")
                    continue

                answer_match = re.search(r"Answer:\s*([A-E])", raw)
                if not answer_match or answer_match.group(1) not in clean_options:
                    logging.warning(f"⚠️ Invalid answer in MCQ block: {raw[:100]}...")
                    continue
                answer = answer_match.group(1).strip()

                explanation_match = re.search(r"Explanation:\s*(.*?)\n", raw, re.DOTALL)
                explanation = explanation_match.group(1).strip() if explanation_match else "No explanation provided."
                # Format explanation
                explanation = format_scientific_text(explanation)

                mcq = {
                    "question": question,
                    "options": clean_options,
                    "answer": answer,
                    "explanation": explanation
                }
                mcqs_parsed.append(mcq)
            except Exception as e:
                logging.error(f"Parsing error in MCQ block: {e}")
                continue
        # ML filtering
        filtered_mcqs = []
        if mcqs_parsed:
            feature_list = [extract_features_from_mcq(mcq) for mcq in mcqs_parsed]
            feature_df = pd.DataFrame(feature_list, columns=[
                'q_length', 'q_readability', 'has_qmark',
                'opt_len_mean', 'opt_len_std', 'num_options_filled',
                'avg_distractor_similarity'
            ])
            preds = models['clf'].predict(feature_df)
            filtered_mcqs = [mcq for mcq, pred in zip(mcqs_parsed, preds) if pred == 1]
            filtered_mcqs = [
                mcq for mcq in filtered_mcqs
                if all(len(opt.strip().split()) > 1 for opt in mcq["options"].values())
            ]
        # DL difficulty prediction
        if filtered_mcqs:
            filtered_mcqs = predict_difficulty_for_mcqs(filtered_mcqs, models['dl_model'])
            difficulty_map = {0: "Easy", 1: "Medium", 2: "Hard"}
            for mcq in filtered_mcqs:
                predicted_label = mcq.get("predicted_difficulty")
                mcq["difficulty"] = difficulty_map.get(predicted_label, "Unknown")
        return {"mcqs": filtered_mcqs}
    except Exception as e:
        logging.error(f"Error in /api/generate_mcqs: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during MCQ generation.")
        return {"error": f"Error in /api/generate_mcqs: {str(e)}"}

@app.post("/api/regenerate_mcq")
async def regenerate_mcq_endpoint(req: NotesRequest, index: int = None):
    try:
        notes_text = req.text
        # Optionally, you could use the index to focus on a specific chunk or context, but for now, just use the full notes
        extracted_formulas = extract_formulas(notes_text)
        # Always generate 1 MCQ
        prompt = build_mcq_prompt(notes_text, 1, extracted_formulas)
        # --- PERFORMANCE IMPROVEMENT ---
        # Use the non-blocking async function to call the LLM
        mcq_text = await async_generate_with_ollama(prompt)
        mcq_blocks = re.findall(r"--- START OF MCQ ---.*?--- END OF MCQ ---", mcq_text, re.DOTALL)

        new_mcq = None
        for raw in mcq_blocks:
            try:
                q_match = re.search(r"Q:\s*(.*?)\n", raw, re.DOTALL)
                if not q_match:
                    logging.warning(f"⚠️ Missing 'Q:' in MCQ block: {raw[:100]}...")  # Log first 100 chars
                    continue
                question = q_match.group(1).strip().replace("\n", " ")
                # Format question
                question = format_scientific_text(question)

                options_match = re.findall(r"([A-E])\)\s*(.*?)\n", raw)
                if len(options_match) != 5:
                    logging.warning(f"⚠️ Incorrect number of options in MCQ block: {raw[:100]}...")
                    continue

                options_temp = {opt[0]: opt[1].strip() for opt in options_match}

                clean_options = {}
                for k, v in options_temp.items():
                    v_lower = v.lower()
                    # Skip options that contain explanation-like phrases
                    explanation_indicators = [
                        "hence", "therefore", "explanation", "because", "option", "correct", "answer", 
                        "note", "remarks", "by solving", "we find", "this means", "thus", "so", 
                        "consequently", "as a result", "this gives", "calculating", "solving",
                        "the answer is", "the result is", "we get", "this yields"
                    ]
                    if any(indicator in v_lower for indicator in explanation_indicators):
                        logging.warning(f"⚠️ Skipping option due to explanation indicator: {v}")
                        continue
                    # Skip options that are too long (likely explanations)
                    if len(v.split()) > 25:
                        logging.warning(f"⚠️ Skipping option due to length: {v}")
                        continue
                    # Skip options that are just punctuation/symbols
                    if re.fullmatch(r"[^a-zA-Z0-9]+", v):
                        logging.warning(f"⚠️ Skipping option due to symbols: {v}")
                        continue
                    # Skip options that start with explanation-like patterns
                    if re.match(r"^(by|we|this|thus|so|hence|therefore|consequently)", v_lower.strip()):
                        logging.warning(f"⚠️ Skipping option due to starting pattern: {v}")
                        continue
                    clean_options[k] = v

                if len(clean_options) != 5:
                    logging.warning(f"⚠️ Not enough clean options, skipping MCQ")
                    continue

                answer_match = re.search(r"Answer:\s*([A-E])", raw)
                if not answer_match or answer_match.group(1) not in clean_options:
                    logging.warning(f"⚠️ Invalid answer in MCQ block: {raw[:100]}...")
                    continue
                answer = answer_match.group(1).strip()

                explanation_match = re.search(r"Explanation:\s*(.*?)\n", raw, re.DOTALL)
                explanation = explanation_match.group(1).strip() if explanation_match else "No explanation provided."

                mcq = {
                    "question": question,
                    "options": clean_options,
                    "answer": answer,
                    "explanation": explanation
                }
                new_mcq = mcq
                break
            except Exception as e:
                logger.error(f"Parsing error in MCQ block: {e}")
                continue

        # ML filtering
        if new_mcq:
            features = extract_features_from_mcq(new_mcq)
            feature_df = pd.DataFrame([features], columns=[
                'q_length', 'q_readability', 'has_qmark',
                'opt_len_mean', 'opt_len_std', 'num_options_filled',
                'avg_distractor_similarity'
            ])
            pred = models['clf'].predict(feature_df)[0]
            if pred != 1 or not all(len(opt.strip().split()) > 1 for opt in new_mcq["options"].values()):
                return {"mcq": None}

            # DL difficulty prediction
            new_mcq = predict_difficulty_for_mcqs([new_mcq], models['dl_model'])[0]
            difficulty_map = {0: "Easy", 1: "Medium", 2: "Hard"}
            predicted_label = new_mcq.get("predicted_difficulty")
            new_mcq["difficulty"] = difficulty_map.get(predicted_label, "Unknown")

        return {"mcq": new_mcq}
    except Exception as e:
        logging.error(f"Error in /api/regenerate_mcq: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during MCQ regeneration.")
        return {"error": f"Error in /api/regenerate_mcq: {str(e)}"}
    
@app.post("/api/upload_notes")
async def upload_notes(files: List[UploadFile] = File(...)):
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

        
        texts = []
        processing_results = []
        
        for res in results:
            # The helper function returns a dict with 'text' and other info.
            # We pop 'text' to avoid duplicating it in the final response.
            text = res.pop("text", None)
            if res.get('status') == 'success' and text:
                texts.append(text)
                # Add text_length to the result for the frontend.
                res['text_length'] = len(text)
                res['message'] = f"Successfully extracted {len(text)} characters"
            
            processing_results.append(res)
        
        combined_text = "\n\n".join(texts) if texts else ""
        
        return {
            "text": combined_text,
            "total_files": len(files),
            "successful_files": len(texts),
            "processing_results": processing_results
        }
    except Exception as e:
        logger.error(f"Error in upload_notes endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/api/test_upload")
async def test_upload(file: UploadFile = File(...)):
    """
    Simple test endpoint for file upload to debug issues.
    """
    try:
        content = await file.read()
        return {
            "filename": file.filename,
            "content_type": file.content_type,
            "size": len(content),
            "message": "File received successfully"
        }
    except Exception as e:
        logger.error(f"Error in test_upload: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")