import React from 'react';
import { Note } from './StudyFastMain'; // We will export this type from StudyFastMain
import { PlusCircle, Trash2 } from 'lucide-react';

interface NotesListProps {
  notes: Note[];
  selectedNoteId: string | null;
  onSelectNote: (note: Note) => void;
  onNewNote: () => void;
  onDeleteNote: (noteId: string) => void;
  loading: boolean;
}

const NotesList: React.FC<NotesListProps> = ({ notes, selectedNoteId, onSelectNote, onNewNote, onDeleteNote, loading }) => {
  return (
    <div className="notes-sidebar card">
      <div className="card-header d-flex justify-content-between align-items-center">
        <h3 className="h5 mb-0">My Notes</h3>
        <button onClick={onNewNote} className="btn btn-sm btn-outline-primary" title="Create new note">
          <PlusCircle size={20} />
        </button>
      </div>
      <div className="list-group list-group-flush">
        {loading && <div className="list-group-item">Loading...</div>}
        {!loading && notes.map((note) => {
          const isActive = note.id === selectedNoteId;
          return (
            <div key={note.id} className={`list-group-item list-group-item-action d-flex justify-content-between align-items-center ${isActive ? 'active' : ''}`}>
              <button
                className="btn btn-link text-start p-0 border-0 text-decoration-none w-100"
                style={{ color: 'inherit' }} // Inherit color from parent
                onClick={() => onSelectNote(note)}
              >
                {note.title || 'Untitled Note'}
              </button>
              <button className="btn btn-sm btn-outline-danger" onClick={(e) => { e.stopPropagation(); onDeleteNote(note.id); }} title="Delete note">
                <Trash2 size={16} />
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default NotesList;
