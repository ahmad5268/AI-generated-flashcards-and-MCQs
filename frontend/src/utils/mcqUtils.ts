import { MCQ } from '../components/StudyFastMain';

// Define the shape of the raw MCQ data from the backend
type BackendMCQ = {
  question: string;
  options: { [key: string]: string };
  answer: string;
  explanation: string;
  difficulty: 'Easy' | 'Medium' | 'Hard' | 'Unknown';
};


export const mapBackendMcqToFrontend = (backendMcq: BackendMCQ): MCQ => {
  const LETTERS = ['A', 'B', 'C', 'D', 'E'] as const;
  const items = LETTERS
    .map((letter) => {
      const text = backendMcq.options[letter];
      return text ? { letter, text } : null;
    })
    .filter((x): x is { letter: typeof LETTERS[number]; text: string } => x !== null);

  if (items.length < 2) {
    throw new Error('MCQ must contain at least two options.');
  }

  const correctIndex = items.findIndex((it) => it.letter === backendMcq.answer);
  if (correctIndex < 0) {
    throw new Error(`Invalid MCQ answer "${backendMcq.answer}" or missing option for the answer.`);
  }

  return {
    question: backendMcq.question,
    options: items.map((it) => it.text),
    correct_answer: correctIndex,
    explanation: backendMcq.explanation,
    difficulty: backendMcq.difficulty === 'Unknown' ? 'Medium' : backendMcq.difficulty,
  };
};

