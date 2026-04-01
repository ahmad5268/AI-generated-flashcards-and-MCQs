import React from 'react';
import { Save, Sparkles } from 'lucide-react';

interface NoteInputProps {
  title: string;
  setTitle: (title: string) => void;
  content: string;
  setContent: (content: string) => void;
  loading: boolean;
  handleSave: () => Promise<void>; // New prop for the save function
  handleGenerate: () => Promise<void>;
  isNoteSaved: boolean;
}

const NoteInput: React.FC<NoteInputProps> = ({ title, setTitle, content, setContent, loading, handleSave, handleGenerate, isNoteSaved }) => {
  return (
    <div className="note-input-container card">
      <div className="card-body">
        <div className="d-flex justify-content-end mb-3 gap-2">
          <button 
            className="btn btn-primary d-flex align-items-center gap-2"
            onClick={handleSave}
            disabled={loading} // Disable if any loading operation is in progress
          >
            <Save size={18} />
            {loading ? 'Saving...' : 'Save Note'}
          </button>
          <button 
            className="btn btn-success d-flex align-items-center gap-2"
            onClick={handleGenerate}
            disabled={loading || !isNoteSaved}
            title={!isNoteSaved ? "Save the note first to enable generation" : "Generate Flashcards & MCQs"}
          >
            <Sparkles size={18} />
            {loading ? 'Generating...' : 'Generate'}
          </button>
        </div>
        <div className="form-group mb-3">
          <label htmlFor="note-title" className="form-label fw-bold">Note Title</label>
          <input
            id="note-title"
            type="text"
            className="form-control"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Enter a title for your note..."
            disabled={loading}
          />
        </div>
        <div className="form-group">
          <label htmlFor="note-content" className="form-label fw-bold">Note Content</label>
          <textarea
            id="note-content"
            className="form-control"
            rows={10}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste your notes here or start typing..."
            disabled={loading}
          />
        </div>
      </div>
    </div>
  );
};

export default NoteInput;