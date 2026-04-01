import { getAuthHeaders } from './auth';

const API_BASE_URL = '/api';

export interface ApiResponse<T> {
  data?: T;
  error?: string;
}

export const fetchWithAuth = async <T>(endpoint: string, options: RequestInit = {}): Promise<ApiResponse<T>> => {
  try {
    const headers = {
      ...getAuthHeaders(),
      ...options.headers,
    };

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      if (response.status === 401) {
        // Token expired or invalid
        localStorage.removeItem('token');
        window.location.href = '/login';
        return { error: 'Session expired. Please log in again.' };
      }

      const errorData = await response.json();
      return { error: errorData.detail || 'An error occurred' };
    }

    const data = await response.json();
    return { data };
  } catch (error) {
    console.error('API request failed:', error);
    return { error: 'Network error. Please try again.' };
  }
};

// Notes API
export const getUserNotes = () => fetchWithAuth<any[]>('/notes');

export const createNote = (title: string, content: string) => 
  fetchWithAuth<any>('/notes', {
    method: 'POST',
    body: JSON.stringify({ title, content }),
  });

export const uploadNotes = (files: File[]) => {
  const formData = new FormData();
  files.forEach(file => formData.append('files', file));
  
  return fetchWithAuth<any>('/upload_notes', {
    method: 'POST',
    body: formData,
    headers: {
      // Don't set Content-Type for FormData; browser will set it with boundary
    },
  });
};
// Flashcards API
export const generateFlashcards = (noteId: number) => 
  fetchWithAuth<any>('/generate_flashcards', {
    method: 'POST',
    body: JSON.stringify({ note_id: noteId }),
  });

// MCQs API
export const generateMCQs = (noteId: number) => 
  fetchWithAuth<any>('/generate_mcqs', {
    method: 'POST',
    body: JSON.stringify({ note_id: noteId }),
  });