from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict
import datetime
# --- User Schemas ---
# These are required by fastapi-users
class UserRead(BaseModel):
    id: int
    email: EmailStr
    is_active: bool

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    email: EmailStr
    password: str

# --- Note Schemas ---
class NoteBase(BaseModel):
    title: str
    content: Optional[str] = None

class NoteCreate(NoteBase):
    pass

class NoteRead(NoteBase):
    id: int
    owner_id: int
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# --- Generation Schemas ---
class GenerationRequest(BaseModel):
    note_id: int

class Flashcard(BaseModel):
    question: str
    answer: str

class FlashcardResponse(BaseModel):
    flashcards: List[Flashcard]

class MCQ(BaseModel):
    question: str
    options: Dict[str, str]
    answer: str
    explanation: str

class MCQResponse(BaseModel):
    mcqs: List[MCQ]

