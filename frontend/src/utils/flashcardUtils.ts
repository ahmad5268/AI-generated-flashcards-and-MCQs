import { Flashcard } from '../components/StudyFastMain';

// This interface represents the structure of a flashcard object as it comes from the backend API.
interface BackendFlashcard {
  question: string;
  answer: string;
  // Add any other properties that might come from the backend in the future.
}

/**
 * Maps a flashcard object from the backend format to the frontend format.
 * @param backendCard The flashcard object from the backend.
 * @returns A flashcard object formatted for the frontend.
 */
export const mapBackendFlashcardToFrontend = (backendCard: BackendFlashcard): Flashcard => {
  return {
    front: backendCard.question,
    back: backendCard.answer,
  };
};

