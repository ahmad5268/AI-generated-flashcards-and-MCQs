# StudyFast: AI-Powered Adaptive Learning System

StudyFast is an end-to-end, full-stack application designed to revolutionize the way students study. By leveraging state-of-the-art Large Language Models (LLMs), Machine Learning (ML), and Deep Learning (DL), StudyFast automatically transforms static notes and documents into interactive, high-quality flashcards and multiple-choice questions (MCQs).

This project was built with a focus on **cognitive science-backed content generation** and **automated quality assurance** through custom-trained ML models.

---

## 🚀 Key Features

- **Automated Note Processing:** Upload PDFs or text files; the system extracts core content and scientific formulas with high precision.
- **AI-Driven Generation:** Utilizes Groq-powered LLMs with sophisticated prompting (Dual Coding Theory & Bloom's Taxonomy) to generate conceptually deep flashcards.
- **Scientific Formula Support:** Specialized handling for LaTeX and scientific notation, ensuring STEM subjects are accurately represented.
- **ML-Powered Quality Filter:** Automatically identifies and removes low-quality MCQs using a Random Forest classifier.
- **DL-Based Difficulty Classification:** Predicts question difficulty (Easy, Medium, Hard) using a custom Deep Learning neural network and SBERT embeddings.
- **Interactive Study Dashboard:** A sleek React-based UI for managing notes, studying flashcards, and taking timed MCQ quizzes.
- **Secure Authentication:** Integrated with Supabase for robust user management and persistent storage.

---

## 🧠 ML/DL Architecture (Deep Dive)

The core of StudyFast lies in its multi-stage intelligence pipeline, which goes beyond simple text generation to ensure academic rigor.

### 1. Flashcard & MCQ Generation (LLM Layer)
- **Engine:** Groq LPU™ Inference Engine (utilizing Llama-3/Mixtral models).
- **Strategy:** Employs "Elite Cognitive Architect" prompts that enforce structural constraints (JSON output) and pedagogical strategies like **Conceptual Mapping**, **Procedural Mastery**, and **Contextual Anchoring**.

### 2. MCQ Quality Filtering (Random Forest)
To ensure the generated distractors (wrong answers) are plausible and the questions are linguistically sound, we use a **Random Forest Classifier**:
- **Features:** 
    - **Linguistic:** Flesch Reading Ease, Question length, presence of interrogative markers.
    - **Structural:** Mean/Std Dev of option lengths, number of distractors.
    - **Semantic:** Average Cosine Similarity between the correct answer and distractors (using `all-MiniLM-L6-v2` embeddings).
- **Impact:** Filters out trivial or "giveaway" questions, maintaining a high standard of assessment.

### 3. Difficulty Classification (Deep Neural Network)
We implemented a custom Feed-Forward Neural Network (FFNN) in **PyTorch** to categorize MCQs:
- **Architecture:** 3-Layer MLP with Batch Normalization, ReLU activation, and Dropout for regularization.
- **Input Vector (775-D):** Combines 768-D SBERT embeddings (`all-mpnet-base-v2`) with 7-D engineered linguistic features.
- **Training:** Optimized using Adam with a Plateau Learning Rate Scheduler and Weighted Cross-Entropy loss to handle class imbalance.
- **Output:** Multi-class classification into **Easy**, **Medium**, or **Hard**.

---

## 🛠 Tech Stack

### Backend
- **Framework:** FastAPI (Python)
- **ML/DL Libraries:** PyTorch, Scikit-learn, Sentence Transformers, NLTK, Textstat
- **LLM Orchestration:** Groq API, Pydantic (for data validation)
- **Database/Auth:** Supabase (PostgreSQL, GoTrue)
- **Asynchronous Ops:** `asyncio` for concurrent API processing and file handling

### Frontend
- **Framework:** React 19 (TypeScript)
- **Build Tool:** Vite
- **Styling:** Tailwind CSS + Bootstrap (for layout components)
- **UI Components:** Headless UI, Lucide React, Sonner (Toasts)
- **PDF Generation:** jsPDF, html2canvas (for exporting study sets)

### Infrastructure
- **Containerization:** Docker & Docker Compose
- **Web Server:** Nginx (for serving the frontend and proxying API requests)

---

## 📊 Metrics & Performance

- **MCQ Quality Filter:** Achieved high precision in identifying distractors that are too similar or too different from the correct answer.
- **Difficulty Model:** The PyTorch model employs **Early Stopping** to prevent overfitting, reaching optimal validation accuracy within 60 epochs.
- **Efficiency:** Utilizes an `asyncio.Semaphore` to manage API rate limits while processing large documents in parallel chunks.

---

## 📂 Project Structure

```text
├── backend/                # FastAPI Application
│   ├── flashcard_pipeline.py # LLM orchestration for flashcards
│   ├── mcq_pipeline.py       # LLM orchestration for MCQs
│   ├── model_DL.py           # PyTorch model architecture
│   ├── train_DL.py           # DL training script
│   ├── train_mcq_filter.py   # RF training script
│   └── main.py               # API Endpoints
├── frontend/               # React + Vite Application
│   ├── src/components/       # UI Components (Flashcards, MCQs, Upload)
│   └── src/contexts/         # Auth & Supabase Contexts
├── saved_models/           # Serialized ML/DL models (pkl/pt)
└── docker-compose.yml      # Full-stack orchestration
```

---

## 🔧 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ahmad5268/AI-generated-flashcards-and-MCQs
   cd AI-generated-flashcards-and-MCQs
   ```

2. **Backend Setup:**
   - Create a `.env` in `backend/` with `GROQ_API_KEY`, `SUPABASE_URL`, and `SUPABASE_SERVICE_KEY`.
   - Install dependencies: `pip install -r backend/requirements.txt`
   - Run: `uvicorn backend.main:app --reload`

3. **Frontend Setup:**
   - Install dependencies: `cd frontend && npm install`
   - Run: `npm run dev`

4. **Docker Deployment:**
   ```bash
   docker-compose up --build
   ```

---

## 💡 Why This Project?

This project demonstrates my ability to bridge the gap between **Generative AI** and **Classical Machine Learning**. By building custom classifiers to validate LLM outputs, I've created a system that isn't just "generative" but "evaluative"—ensuring the highest quality of educational content for the end-user.
