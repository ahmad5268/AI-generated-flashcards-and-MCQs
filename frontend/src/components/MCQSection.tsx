import React, { useState } from 'react';
import { MCQ } from './StudyFastMain';
import { RefreshCw } from 'lucide-react';
import jsPDF from 'jspdf';
import { useAuth } from '../contexts/AuthContext';
import { mapBackendMcqToFrontend } from '../utils/mcqUtils';
import { toast } from 'sonner';
import SkeletonLoader from './SkeletonLoader';

interface MCQSectionProps {
  mcqs: MCQ[];
  loading: boolean;
  setMcqs: React.Dispatch<React.SetStateAction<MCQ[]>>;
  setLoading: React.Dispatch<React.SetStateAction<boolean>>;
}

const MCQSection: React.FC<MCQSectionProps> = ({
  mcqs, loading, setMcqs, setLoading
}) => {
  const [answers, setAnswers] = useState<{ [idx: number]: number | null }>({});
  const [checked, setChecked] = useState<{ [idx: number]: boolean }>({});
  const { session } = useAuth(); // Get session for secure API calls

  const handleSelect = (idx: number, opt: number) => {
    if (checked[idx]) return;
    setAnswers({ ...answers, [idx]: opt });
  };

  const handleCheck = (idx: number) => {
    setChecked({ ...checked, [idx]: true });
  };

  const handleRegenerate = async (idx: number) => {
    try {
      if (!session) {
        toast.error('You must be logged in to regenerate questions.');
        return;
      }
      setLoading(true);
      const res = await fetch(`/api/regenerate_mcq?index=${idx}`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session.access_token}`,
        },
        // Optimization: Send only the text of the question being regenerated,
        // not the entire note. This makes the request smaller and more focused.
        // The backend's regenerate endpoint is designed to handle this.
        body: JSON.stringify({ text: mcqs[idx].question }),
      });
      const data = await res.json();
      if (data.mcq) {
        const updated = [...mcqs];
        // Use the centralized mapping function
        updated[idx] = mapBackendMcqToFrontend(data.mcq);
        setMcqs(updated);
        setChecked((prev) => ({ ...prev, [idx]: false }));
        setAnswers((prev) => ({ ...prev, [idx]: null }));
        toast.success('Question regenerated!');
      } else {
        toast.error('Failed to regenerate MCQ.');
      }
    } catch (error: any) {
      console.error('Regenerate error:', error);
      toast.error(`Regeneration failed: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };


  const downloadText = () => {
    const content = mcqs.map((q, i) => {
      const opts = q.options.map((o, j) => `${String.fromCharCode(65 + j)}) ${o}`).join('\n');
      return `Q${i + 1}: ${q.question}\n${opts}\nAnswer: ${String.fromCharCode(65 + q.correct_answer)}\nExplanation: ${q.explanation}\nDifficulty: ${q.difficulty}\n`;
    }).join('\n---\n');
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'mcqs.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadPDF = () => {
    const doc = new jsPDF();
    let y = 10;
    mcqs.forEach((q, i) => {
      doc.setFontSize(12);
      // Wrap question
      const qLines = doc.splitTextToSize(`Q${i + 1}: ${q.question}`, 180);
      doc.text(qLines, 10, y);
      y += qLines.length * 7;
      // Wrap options
      q.options.forEach((opt, j) => {
        const optLines = doc.splitTextToSize(`${String.fromCharCode(65 + j)}) ${opt}`, 170);
        doc.text(optLines, 14, y);
        y += optLines.length * 7;
      });
      // Wrap answer, explanation, difficulty
      const ansLines = doc.splitTextToSize(`Answer: ${String.fromCharCode(65 + q.correct_answer)}`, 170);
      doc.text(ansLines, 14, y);
      y += ansLines.length * 7;
      const expLines = doc.splitTextToSize(`Explanation: ${q.explanation}`, 170);
      doc.text(expLines, 14, y);
      y += expLines.length * 7;
      const diffLines = doc.splitTextToSize(`Difficulty: ${q.difficulty}`, 170);
      doc.text(diffLines, 14, y);
      y += diffLines.length * 7 + 5;
      if (y > 270) { doc.addPage(); y = 10; }
    });
    doc.save('mcqs.pdf');
  };

  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty.toLowerCase()) {
      case 'easy': return 'bg-success';
      case 'medium': return 'bg-warning';
      case 'hard': return 'bg-danger';
      default: return 'bg-secondary';
    }
  };

  return (
    <div>
      <div className="section-header">
        <h2 className="section-title">MCQs</h2>
        <div className="section-actions">
          <button onClick={downloadText} className="btn-custom btn-custom-primary">Download .txt</button>
          <button onClick={downloadPDF} className="btn-custom btn-custom-secondary">Download PDF</button>
        </div>
      </div>
      
      {loading ? (
        <SkeletonLoader type="mcq" />
      ) : mcqs.length === 0 ? (
        <div className="empty-state">No MCQs to display.</div>
      ) : (
        <div className="d-flex flex-column gap-4">
          {mcqs.map((mcq, idx) => (
            <div key={idx} className="mcq-container">
              {/* Question Header */}
              <div className="d-flex align-items-center justify-content-between mb-3">
                <div className="d-flex align-items-center gap-3">
                  <span className="text-primary fw-bold fs-5">Q{idx + 1}.</span>
                  <span className="mcq-question-text">{mcq.question}</span>
                </div>
                <div className="d-flex align-items-center gap-2">
                  <span className={`badge ${getDifficultyColor(mcq.difficulty)} text-white px-2 py-1 rounded-pill`}>
                    {mcq.difficulty}
                  </span>
                  <button 
                    className="btn btn-sm btn-outline-secondary rounded-circle p-2"
                    onClick={() => handleRegenerate(idx)}
                    title="Regenerate question"
                  >
                    <RefreshCw size={16} />
                  </button>
                </div>
              </div>

              {/* Answer Options */}
              <div className="mcq-options">
                {mcq.options.map((opt, j) => {
                  let optionClass = 'mcq-option';
                  if (checked[idx]) {
                    if (j === mcq.correct_answer) {
                      optionClass += ' correct';
                    } else if (answers[idx] === j) {
                      optionClass += ' incorrect';
                    }
                  } else if (answers[idx] === j) {
                    optionClass += ' selected';
                  }
                  
                  return (
                    <div
                      key={j}
                      className={optionClass}
                      onClick={() => handleSelect(idx, j)}
                    >
                      <div className="mcq-option-letter">{String.fromCharCode(65 + j)}</div>
                      <span className="mcq-option-text">{opt}</span>
                    </div>
                  );
                })}
              </div>
              
              {/* Check Answer Button */}
              {!checked[idx] && (
                <div className="text-center mt-4">
                  <button
                    className="btn-custom btn-custom-primary"
                    onClick={() => handleCheck(idx)}
                    disabled={answers[idx] == null}
                  >
                    Check Answer
                  </button>
                </div>
              )}
              
              {/* Feedback */}
              {checked[idx] && (
                <div className={`mcq-feedback ${answers[idx] === mcq.correct_answer ? 'correct' : 'incorrect'}`}>
                  {answers[idx] === mcq.correct_answer ? (
                    <div className="fw-bold">✅ Correct! Well done!</div>
                  ) : (
                    <div className="fw-bold">❌ Incorrect. The correct answer is {String.fromCharCode(65 + mcq.correct_answer)}</div>
                  )}
                  <div className="mt-3 small opacity-75">
                    <div><strong>Explanation:</strong> {mcq.explanation}</div>
                    <div><strong>Difficulty:</strong> {mcq.difficulty}</div>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default MCQSection; 