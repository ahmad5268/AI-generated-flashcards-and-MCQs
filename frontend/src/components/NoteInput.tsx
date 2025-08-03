import React, { useRef, useState } from 'react';
import { Upload } from 'lucide-react';

interface NoteInputProps {
  setNotes: (notes: string) => void;
  notes: string;
  loading: boolean;
}

const MAX_FILES = 5;

const NoteInput: React.FC<NoteInputProps> = ({ setNotes, notes, loading }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);

  // Handle file selection
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length + selectedFiles.length > MAX_FILES) {
      alert(`You can upload a maximum of ${MAX_FILES} files.`);
      return;
    }
    // Filter out duplicates by name
    const uniqueFiles = files.filter(
      (file) => !selectedFiles.some((f) => f.name === file.name)
    );
    setSelectedFiles((prev) => [...prev, ...uniqueFiles]);
  };

  // Remove a file from the list
  const handleRemoveFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  // Remove BACKEND_URL and use relative path for API
  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      alert('Please select at least one file.');
      return;
    }
    const formData = new FormData();
    selectedFiles.forEach((file) => formData.append('files', file));
    try {
      const res = await fetch('/api/upload_notes', {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (data.error) {
        alert('❌ ' + data.error);
      } else if (data.text) {
        setNotes(data.text); // Use combined text for further processing
        alert('✅ Files uploaded and processed!');
      } else {
        alert('❌ Failed to process files.');
      }
    } catch (err) {
      alert('❌ Upload error.');
      console.error(err);
    }
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setNotes(e.target.value);
  };

  return (
    <div>
      <div className="note-input-container" onClick={() => fileInputRef.current?.click()}>
        <Upload className="note-input-icon" />
        <div className="note-input-title">Drop your study notes here or click to upload</div>
        <div className="note-input-subtitle">
          Supports: .txt, .pdf, .docx, .md, .pptx (max {MAX_FILES} files)
        </div>
        <button
          type="button"
          className="note-input-button"
          onClick={(e) => { e.stopPropagation(); fileInputRef.current?.click(); }}
          disabled={loading}
        >
          {loading ? 'Uploading...' : 'Choose Files'}
        </button>
        <input
          type="file"
          accept=".txt,.pdf,.docx,.md,.pptx"
          ref={fileInputRef}
          className="note-input-file"
          onChange={handleFileChange}
          disabled={loading}
          multiple
          style={{ display: 'none' }}
        />
      </div>

      {/* File List Preview */}
      {selectedFiles.length > 0 && (
        <div className="mt-3">
          <strong>Selected files:</strong>
          <ul>
            {selectedFiles.map((file, idx) => (
              <li key={file.name + idx}>
                {file.name}
                <button
                  type="button"
                  style={{ marginLeft: 8 }}
                  onClick={(e) => { e.stopPropagation(); handleRemoveFile(idx); }}
                  disabled={loading}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <button
            type="button"
            className="btn-custom btn-custom-primary"
            onClick={handleUpload}
            disabled={loading}
          >
            {loading ? 'Uploading...' : 'Upload & Process Files'}
          </button>
        </div>
      )}

      <div className="mt-4">
        <div className="fw-semibold mb-2">Or paste your notes directly:</div>
        <textarea
          className="note-textarea"
          placeholder="Paste your study notes here... (will auto-generate flashcards and MCQs)"
          onChange={handleTextChange}
          disabled={loading}
          style={{ width: '100%', minHeight: '150px', padding: '0.5rem' }}
        />
      </div>

      {/* Preview */}
      <div className="mt-4">
        <h5>Notes Preview (first 500 chars):</h5>
        <pre
          className="bg-light p-3 rounded"
          style={{ maxHeight: '200px', overflow: 'auto', whiteSpace: 'pre-wrap' }}
        >
          {loading ? 'Loading...' : (notes.slice(0, 500) || 'No notes uploaded yet.')}
        </pre>
      </div>
    </div>
  );
};

export default NoteInput;

declare global {
  interface ImportMetaEnv {
    readonly VITE_BACKEND_URL?: string;
  }
  interface ImportMeta {
    readonly env: ImportMetaEnv;
  }
}
