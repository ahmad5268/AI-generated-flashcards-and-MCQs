import React, { useState, useEffect } from 'react';
import NoteInput from './NoteInput';
import FlashcardSection from './FlashcardSection';
import MCQSection from './MCQSection';
import NotesList from './NotesList'; // New component for the sidebar
import { useAuth } from '../contexts/AuthContext'; // To get user session and supabase client
import { mapBackendMcqToFrontend } from '../utils/mcqUtils';
import { mapBackendFlashcardToFrontend } from '../utils/flashcardUtils'; // Import the new utility
import { toast } from 'sonner';
import NoteUploadModal from './NoteUploadModal'; // Import the new modal
import { UploadCloud } from 'lucide-react'; // Import an icon for the button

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

// New interface for a Note, matching our database schema
export interface Note {
  id: string; // Changed from number to string to handle UUIDs
  title: string;
  content: string;
  owner_id: string;
  created_at: string;
}

const StudyFastMain: React.FC = () => {
  // --- New State Management ---
  const { supabase, session } = useAuth(); // Get auth state, including session
  const [notesList, setNotesList] = useState<Note[]>([]);
  const [selectedNote, setSelectedNote] = useState<Note | null>(null);

  // State for the text inputs, decoupled from the selected note for editing
  const [activeNoteTitle, setActiveNoteTitle] = useState('');
  const [activeNoteContent, setActiveNoteContent] = useState('');

  // --- Existing State ---
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [mcqs, setMcqs] = useState<MCQ[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadingNotes, setLoadingNotes] = useState(true);
  const [isSaving, setIsSaving] = useState(false); // Specific state for save operations
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  // --- Effect to fetch all of the user's notes on component mount ---
  useEffect(() => {
    const fetchNotes = async () => {
      if (!supabase) {
        console.error('Supabase client not initialized');
        setLoadingNotes(false);
        return;
      }
      setLoadingNotes(true);
      const { data, error } = await supabase
        .from('notes')
        .select('*')
        .order('created_at', { ascending: false });

      if (error) {
        console.error('Error fetching notes:', error);
      } else {
        setNotesList(data);
      }
      setLoadingNotes(false);
    };

    fetchNotes();
  }, [supabase]); // Re-run if supabase client changes

  // --- Effect to log the access token for easy debugging ---
  useEffect(() => {
    if (session) {
      console.log("--- SUPABASE SESSION ---");
      console.log("You can use this access_token to authorize in Swagger UI:");
      console.log(session.access_token);
    }
  }, [session]);

  // --- Effect to react to changes in the selected note ---
  useEffect(() => {
    // If no note is selected (e.g., creating a new one), clear everything.
    if (!selectedNote) {
      setActiveNoteTitle('');
      setActiveNoteContent('');
      setFlashcards([]);
      setMcqs([]);
      return;
    }

    // When a note is selected, populate the input fields with its data.
    setActiveNoteTitle(selectedNote.title);
    setActiveNoteContent(selectedNote.content);

    // In this phase, we will just clear the old generated content.
    // In the next phases, we will fetch existing content or generate new content here.
    setFlashcards([]);
    setMcqs([]);

  }, [selectedNote]);

  // --- Handlers for note selection ---
  const handleSelectNote = (note: Note) => {
    setSelectedNote(note);
  };

  const handleNewNote = () => {
    setSelectedNote(null); // Deselect any current note to signal a new one
  };

  // --- Handler to receive text from the upload modal ---
  const handleTextFromUpload = (text: string) => {
    // This populates the editor with the text from uploaded files
    setActiveNoteContent(text);
    // We can also suggest a title
    setActiveNoteTitle('Note from Uploaded Files');
    // Ensure we are in "new note" mode
    setSelectedNote(null);
    // Close the modal
    setIsUploadModalOpen(false);
    toast.success('Text from files loaded into the editor. Please review and save.');
  };

  // --- Handler for saving or updating a note ---
  const handleSaveNote = async () => {
    if (!session) {
      toast.warning('You must be logged in to save notes.');
      return;
    }
    setIsSaving(true);

    const noteData = {
      title: activeNoteTitle || 'Untitled Note', // Default title if empty
      content: activeNoteContent,
    };

    try {
      if (selectedNote) {
        // --- UPDATE existing note ---
        const { data, error } = await supabase
          .from('notes')
          .update(noteData)
          .eq('id', selectedNote.id)
          .select()
          .single();

        if (error) throw error;
        setNotesList(notesList.map(n => (n.id === data.id ? data : n)));
        setSelectedNote(data);
        toast.success('Note updated successfully!');
      } else {
        // --- CREATE new note ---
        const { data, error } = await supabase
          .from('notes')
          .insert({ ...noteData, owner_id: session.user.id })
          .select()
          .single();

        if (error) throw error;
        setNotesList([data, ...notesList]);
        setSelectedNote(data);
        toast.success('Note saved successfully!');
      }
    } catch (error: any) {
      console.error('Error saving note:', error);
      toast.error(`Error saving note: ${error.message}`);
    } finally {
      setIsSaving(false);
    }
  };

  // --- Handler for deleting a note ---
  const handleDeleteNote = async (noteId: string) => {
    if (!window.confirm('Are you sure you want to delete this note? This action cannot be undone.')) {
      return;
    }

    try {
      const { error } = await supabase
        .from('notes')
        .delete()
        .eq('id', noteId);

      if (error) throw error;

      // If the deleted note was the selected one, clear the editor
      if (selectedNote?.id === noteId) {
        setSelectedNote(null);
      }

      setNotesList(notesList.filter(n => n.id !== noteId));
      toast.success('Note deleted successfully.');
    } catch (error: any) {
      console.error('Error deleting note:', error);
      toast.error(`Error deleting note: ${error.message}`);
    }
  };

  // --- Handler for generating content ---
  const handleGenerate = async () => {
    if (!session) {
      toast.warning('You must be logged in to generate content.');
      return;
    }
    if (!selectedNote) {
      toast.info('Please save your note before generating content.');
      return;
    }

    setLoading(true);
    setFlashcards([]);
    setMcqs([]);

    try {
      const [fcRes, mcqRes] = await Promise.all([
        fetch('/api/generate_flashcards', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session.access_token}`,
          },
          // FIX: Send the note_id as a string (UUID), which now matches the backend.
          body: JSON.stringify({ note_id: selectedNote.id }),
        }),
        fetch('/api/generate_mcqs', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${session.access_token}`,
          },
          // FIX: Send the note_id as a string (UUID), which now matches the backend.
          body: JSON.stringify({ note_id: selectedNote.id }),
        }),
      ]);

      if (!fcRes.ok || !mcqRes.ok) {
        // FIX: Robust error handling to get detailed messages from the backend.
        // This attempts to parse JSON, but falls back to plain text if that fails.
        const getErrorBody = (res: Response) => res.json().catch(() => res.text());

        const fcError = !fcRes.ok ? await getErrorBody(fcRes) : null;
        const mcqError = !mcqRes.ok ? await getErrorBody(mcqRes) : null;

        // Log the full error bodies to the console for detailed debugging
        console.error("Flashcard generation error response:", fcError);
        console.error("MCQ generation error response:", mcqError);

        const getErrorMessage = (errorObj: any): string => {
          if (!errorObj) return '';
          if (typeof errorObj === 'string') return errorObj; // Handle plain text errors
          if (errorObj && typeof errorObj.detail === 'string') return errorObj.detail; // Handle FastAPI's default error format
          return JSON.stringify(errorObj); // Fallback to show the full object
        };

        const fcMsg = getErrorMessage(fcError);
        const mcqMsg = getErrorMessage(mcqError);
        // Construct a clear error message showing both potential failures
        throw new Error(`Flashcards: ${fcMsg} | MCQs: ${mcqMsg}`);
      }

      const fcData = await fcRes.json();
      const mcqData = await mcqRes.json();

      // Use the new utility function for cleaner, more maintainable mapping
      setFlashcards((fcData.flashcards || []).map(mapBackendFlashcardToFrontend));
      // Map backend MCQs to the required frontend shape
      setMcqs((mcqData.mcqs || []).map(mapBackendMcqToFrontend));
      toast.success('Content generated successfully!');
    } catch (e: any) {
      console.error(e);
      toast.error(`Generation Failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* Render the modal, controlled by our new state variable */}
      <NoteUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploadComplete={handleTextFromUpload}
      />
      <div className="row g-4">
        {/* --- Notes Sidebar (Column 1) --- */}
        <div className="col-lg-3">
          {/* Add the "Upload Files" button here */}
          <div className="d-grid gap-2 mb-3">
            <button className="btn btn-outline-primary" onClick={() => setIsUploadModalOpen(true)}>
              <UploadCloud size={16} className="me-2" />
              Upload Files
            </button>
          </div>
          <NotesList
            notes={notesList}
            selectedNoteId={selectedNote?.id || null}
            onSelectNote={handleSelectNote}
            onNewNote={handleNewNote}
            onDeleteNote={handleDeleteNote}
            loading={loadingNotes}
          />
        </div>

        {/* --- Main Content Area (Column 2) --- */}
        <div className="col-lg-9">
          <NoteInput
            title={activeNoteTitle}
            content={activeNoteContent}
            setTitle={setActiveNoteTitle}
            setContent={setActiveNoteContent}
            loading={isSaving || loading} // Combine loading states
            handleSave={handleSaveNote}
            handleGenerate={handleGenerate}
            isNoteSaved={!!selectedNote}
          />
          <div className="mt-4">
            <FlashcardSection flashcards={flashcards} loading={loading} />
          </div>
          <div className="mt-4">
            <MCQSection mcqs={mcqs} loading={loading} setMcqs={setMcqs} setLoading={setLoading} />
          </div>
        </div>
      </div>
    </>
  );
};

export default StudyFastMain; 