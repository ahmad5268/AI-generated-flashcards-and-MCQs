import React, { useState, useEffect } from 'react';
import NoteInput from './NoteInput';
import FlashcardSection from './FlashcardSection';
import MCQSection from './MCQSection';

export interface Flashcard {
  front: string;
  back: string;
}

export interface MCQ {
  question: string;
  options: string[];
  correct_answer: number;
  explanation: string;
  difficulty: 'Easy' | 'Medium' | 'Hard';
}

const StudyFastMain: React.FC = () => {
  const [notes, setNotes] = useState<string>('');
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [mcqs, setMcqs] = useState<MCQ[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
  if (!notes.trim()) {
    setFlashcards([]);
    setMcqs([]);
    return;
  }
  setLoading(true);
  const fetchData = async () => {
    try {
      const [fcRes, mcqRes] = await Promise.all([
        fetch('/api/generate_flashcards', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: notes }),
        }),
        fetch('/api/generate_mcqs', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: notes }),
        }),
      ]);

      const fcData = await fcRes.json();
      const mcqData = await mcqRes.json();

      // 🩹 Map backend flashcards {question, answer} to frontend {front, back}
      setFlashcards(
        (fcData.flashcards || []).map((c: { question: string; answer: string }) => ({
          front: c.question,
          back: c.answer
        }))
      );

      // 🩹 Map backend MCQs with {options: {A,B,C,D,E}, answer: 'C'} to frontend shape
      setMcqs(
        (mcqData.mcqs || []).map((mcq: { 
          question: string; 
          options: { [key: string]: string }; 
          answer: string; 
          explanation: string; 
          difficulty: string; 
        }) => {
          const optionsArray = ["A", "B", "C", "D", "E"].map(letter => mcq.options[letter]);
          const correctIdx = "ABCDE".indexOf(mcq.answer);
          return {
            question: mcq.question,
            options: optionsArray,
            correct_answer: correctIdx,
            explanation: mcq.explanation,
            difficulty: mcq.difficulty
          };
        })
      );

    } catch (e) {
      console.error(e);
      setFlashcards([]);
      setMcqs([]);
    } finally {
      setLoading(false);
    }
  };
  fetchData();
}, [notes]);


  return (
    <div className="main-content">
      <div className="main-header">
        <h1 className="main-title">StudyFast AI</h1>
        <p className="main-subtitle">Transform your notes into flashcards and quizzes instantly</p>
      </div>
      <div className="hero-section">
        <h2 className="hero-title">Supercharge Your Learning</h2>
        <p className="hero-description">
          Upload or paste your study notes and watch as our AI instantly creates personalized flashcards and multiple choice questions to accelerate your learning.
        </p>
        <NoteInput setNotes={setNotes} notes={notes} loading={loading} />
      </div>
      <div className="section">
        <FlashcardSection flashcards={flashcards} loading={loading} />
      </div>
      <div className="section">
        <MCQSection
          mcqs={mcqs}
          loading={loading}
          setMcqs={setMcqs}
          setLoading={setLoading}
          notes={notes}
        />
      </div>
    </div>
  );
};

export default StudyFastMain; 