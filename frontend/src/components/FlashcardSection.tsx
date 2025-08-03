import React, { useState } from 'react';
import { Flashcard } from './StudyFastMain';
import jsPDF from 'jspdf';

interface FlashcardSectionProps {
  flashcards: Flashcard[];
  loading: boolean;
}

const FlashcardSection: React.FC<FlashcardSectionProps> = ({ flashcards, loading }) => {
  const [flipped, setFlipped] = useState<number | null>(null);

  const handleFlip = (idx: number) => {
    setFlipped(flipped === idx ? null : idx);
  };

  const downloadText = () => {
    const content = flashcards.map((c, i) => `Card ${i + 1}:\nQ: ${c.front}\nA: ${c.back}\n`).join('\n');
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'flashcards.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadPDF = () => {
    const doc = new jsPDF();
    let y = 10;
    flashcards.forEach((c, i) => {
      doc.setFontSize(12);
      // Wrap card header
      const cardLines = doc.splitTextToSize(`Card ${i + 1}:`, 180);
      doc.text(cardLines, 10, y);
      y += cardLines.length * 7;
      // Wrap question
      const qLines = doc.splitTextToSize(`Q: ${c.front}`, 170);
      doc.text(qLines, 14, y);
      y += qLines.length * 7;
      // Wrap answer
      const aLines = doc.splitTextToSize(`A: ${c.back}`, 170);
      doc.text(aLines, 14, y);
      y += aLines.length * 7 + 5;
      if (y > 270) { doc.addPage(); y = 10; }
    });
    doc.save('flashcards.pdf');
  };

  return (
    <div>
      <div className="section-header">
        <h2 className="section-title">Flashcards</h2>
        <div className="section-actions">
          <button onClick={downloadText} className="btn-custom btn-custom-primary">Download .txt</button>
          <button onClick={downloadPDF} className="btn-custom btn-custom-secondary">Download PDF</button>
        </div>
      </div>
      
      {loading ? (
        <div className="empty-state">
          <div className="loading-spinner"></div>
          <p>Generating flashcards...</p>
        </div>
      ) : flashcards.length === 0 ? (
        <div className="empty-state">No flashcards to display.</div>
      ) : (
        <div className="flashcards-grid">
          {flashcards.map((card, idx) => (
            <div
              key={idx}
              className={`flashcard ${flipped === idx ? 'flipped' : ''}`}
              onClick={() => handleFlip(idx)}
            >
              <div className="flashcard-inner">
                <div className="flashcard-front">
                  <div>
                    <div className="text-muted small mb-2">Question</div>
                    <div>{card.front}</div>
                  </div>
                </div>
                <div className="flashcard-back">
                  <div>
                    <div className="text-muted small mb-2">Answer</div>
                    <div>{card.back}</div>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default FlashcardSection; 