# StudyFast

Turns lecture notes into flashcards and multiple-choice questions, then uses two trained models to filter out weak questions and rate the difficulty of the rest.

Upload a PDF, Word document, slide deck or image. An LLM drafts the study material, and the models check it before it reaches the student.

## How it works

```mermaid
flowchart LR
    A[Notes: PDF, DOCX, PPTX, image] --> B[Text extraction and OCR]
    B --> C[LLM drafts flashcards]
    B --> D[LLM drafts questions]
    D --> E[Random forest quality filter]
    E --> F[PyTorch difficulty classifier]
    C --> G[React study dashboard]
    F --> G
```

**Quality filter.** A random forest scores each question on seven features, including readability, option lengths, and how similar the wrong answers are to the right one (cosine similarity of `all-MiniLM-L6-v2` embeddings).

**Difficulty classifier.** A three-layer PyTorch network labels each question easy, medium or hard. Its 775 inputs are a 768-dimension `all-mpnet-base-v2` sentence embedding plus seven numeric features. Training uses a class-weighted loss, dropout, batch normalisation and early stopping.

**LLM layer.** LangChain calls a DeepSeek model through OpenRouter, with exponential backoff on rate limits. Changing the model is a one-line edit in `backend/__init__.py`.

**Accounts and storage.** Supabase handles sign-in and stores each user's notes.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Machine learning | PyTorch, scikit-learn, Sentence Transformers |
| LLM | LangChain, OpenRouter |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| Data and auth | Supabase (PostgreSQL) |

## Run it locally

You need Python 3.11, Node 20, [Tesseract](https://github.com/tesseract-ocr/tesseract) for images, a Supabase project and an OpenRouter API key.

1. Clone the repository:
   ```bash
   git clone https://github.com/ahmad5268/AI-generated-flashcards-and-MCQs.git
   cd AI-generated-flashcards-and-MCQs
   ```
2. Create `.env` in the project root:
   ```
   OPENROUTER_API_KEY=...
   SUPABASE_URL=...
   SUPABASE_SERVICE_KEY=...
   ```
3. Start the backend:
   ```bash
   pip install -r backend/requirements.txt
   uvicorn backend.main:app --reload
   ```
4. Create `frontend/.env` with `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`, then start the frontend in a second terminal:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Where to look

| Path | Contents |
|---|---|
| `backend/main.py` | API endpoints and model loading |
| `backend/mcq_pipeline.py`, `backend/flashcard_pipeline.py` | Prompts and generation |
| `backend/model_DL.py`, `backend/train_DL.py` | Difficulty classifier and its training |
| `backend/train_mcq_filter_local.py` | Quality filter training |
| `backend/notes_processer.py` | Text extraction and OCR |
| `frontend/src/` | React application |

## Known limits

- The training datasets are not in the repository, so the models can be used but not retrained from here.
- When rating difficulty, the API uses fixed averages for three of the 775 inputs (two option-length features and distractor similarity) instead of computing them per question.
