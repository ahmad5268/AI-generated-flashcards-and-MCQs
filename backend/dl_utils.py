# dl_utils.py

import torch
import torch.nn as nn
import numpy as np
from sentence_transformers import SentenceTransformer
import textstat

from .model_DL import DifficultyClassifier

# === Initialize embedder ===
embedder = SentenceTransformer('all-mpnet-base-v2')

device = 'cuda' if torch.cuda.is_available() else 'cpu'

def load_dl_model(model_path="saved_models/difficulty_classifier_best.pt", input_dim=775):
    """
    Loads the trained DifficultyClassifier for inference.
    """
    model = DifficultyClassifier(input_dim=input_dim)
    state_dict = torch.load(model_path, map_location='cpu')  # safe CPU load
    model.load_state_dict(state_dict)                        # load weights
    model.eval()                                             # eval mode
    model.to(device)                                         # move to CUDA if available
    print("✅ DL model loaded for inference.")
    return model

def extract_dl_features(mcq):
    """
    Extracts numerical + embedding features for a single MCQ for DL model inference.
    """
    question = mcq['question']
    q_length = len(question)
    q_readability = textstat.flesch_reading_ease(question)
    has_qmark = int(question.strip().endswith("?"))
    opt_len_mean = 5                # typical MCQs
    opt_len_std = 0                 # placeholder
    num_options_filled = 5          # typical MCQs
    avg_distractor_similarity = 0.5 # placeholder

    numeric_feats = [q_length, q_readability, has_qmark, opt_len_mean, opt_len_std, num_options_filled, avg_distractor_similarity]
    embedding = embedder.encode([question])[0]
    combined = numeric_feats + embedding.tolist()
    return np.array(combined, dtype=np.float32)

def predict_difficulty_for_mcqs(mcq_list, model):
    """
    Takes a list of MCQs (dicts) and the loaded DL model,
    predicts difficulties, and adds 'predicted_difficulty' to each MCQ.
    """
    feature_list = [extract_dl_features(mcq) for mcq in mcq_list]
    feature_tensor = torch.tensor(np.stack(feature_list), dtype=torch.float32).to(device)

    with torch.no_grad():
        outputs = model(feature_tensor)
        _, predicted = torch.max(outputs, 1)
        predicted = predicted.cpu().numpy()

    for mcq, pred_label in zip(mcq_list, predicted):
        mcq['predicted_difficulty'] = int(pred_label)

    print("✅ DL difficulty predictions attached to MCQs.")
    return mcq_list
