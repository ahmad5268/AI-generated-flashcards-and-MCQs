# dl_utils.py

import torch
import torch.nn as nn
import numpy as np
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
import textstat

from .model_DL import DifficultyClassifier

def load_dl_model(model_path: str, device: str, input_dim=775) -> DifficultyClassifier:
    """
    Loads the trained DifficultyClassifier for inference onto a specific device.
    """
    model = DifficultyClassifier(input_dim=input_dim)
    state_dict = torch.load(model_path, map_location='cpu')
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()
    print(f"✅ DL model loaded for inference on '{device}'.")
    return model

def extract_dl_features(mcq: Dict[str, Any], embedder: SentenceTransformer) -> np.ndarray:
    """
    Extracts numerical + embedding features for a single MCQ for DL model inference.
    FIX: Accepts the embedder model as a parameter instead of using a global one.
    """
    question = mcq.get('question', '')
    
    # Use placeholders for features not easily available in this isolated function
    q_length = len(question)
    q_readability = textstat.flesch_reading_ease(question) if question else 100
    has_qmark = int(question.strip().endswith("?"))
    opt_len_mean = 15.0  # A more realistic average
    opt_len_std = 5.0    # A more realistic average
    num_options_filled = len(mcq.get('options', {}))
    avg_distractor_similarity = 0.5 # Placeholder

    numeric_feats = [q_length, q_readability, has_qmark, opt_len_mean, opt_len_std, num_options_filled, avg_distractor_similarity]
    
    # Generate embedding for the question
    embedding = embedder.encode([question], convert_to_numpy=True)[0]
    
    combined = numeric_feats + embedding.tolist()
    return np.array(combined, dtype=np.float32)

def predict_difficulty_for_mcqs(mcq_list: List[Dict[str, Any]], model: DifficultyClassifier, embedder: SentenceTransformer, device: str) -> List[Dict[str, Any]]:
    """
    Takes a list of MCQs, predicts their difficulty, and adds the result to each MCQ dict.
    FIX: Accepts both the classifier and the embedder as parameters.
    """
    if not mcq_list:
        return []

    # Extract features for all MCQs in the list
    feature_list = [extract_dl_features(mcq, embedder) for mcq in mcq_list]
    
    # Convert to a tensor and move to the correct device
    feature_tensor = torch.tensor(np.stack(feature_list), dtype=torch.float32).to(device)

    with torch.no_grad():
        outputs = model(feature_tensor)
        _, predicted_indices = torch.max(outputs, 1)
        predicted_labels = predicted_indices.cpu().numpy()

    # Attach the predicted labels back to the MCQ dictionaries
    for mcq, pred_label in zip(mcq_list, predicted_labels):
        mcq['predicted_difficulty'] = int(pred_label)

    print("✅ DL difficulty predictions attached to MCQs.")
    return mcq_list