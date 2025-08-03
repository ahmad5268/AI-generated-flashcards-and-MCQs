# utils.py

from sentence_transformers import SentenceTransformer
import numpy as np
import textstat
import pandas as pd

# Initialize embedding model once
embedder = SentenceTransformer('all-mpnet-base-v2')

def extract_features_from_df(df):
    """
    Extracts numerical + embedding features from a DataFrame of MCQs.
    Returns:
        features: np.ndarray
        labels: np.ndarray if 'label' exists, else None
    """

    features = []

    # Precompute embeddings for all questions efficiently
    print("🔹 Computing embeddings...")
    embeddings = embedder.encode(df["question"].tolist(), batch_size=32, show_progress_bar=True)

    for idx, question in enumerate(df["question"]):
        # === Numerical Features ===
        q_length = len(question)
        q_readability = textstat.flesch_reading_ease(question)
        has_qmark = int(question.strip().endswith("?"))

        opt_len_mean = 5                # typical MCQs have 5 options
        opt_len_std = 0                 # fixed
        num_options_filled = 5          # typical
        avg_distractor_similarity = 0.5 # placeholder

        numeric_feats = [
            q_length,
            q_readability,
            has_qmark,
            opt_len_mean,
            opt_len_std,
            num_options_filled,
            avg_distractor_similarity
        ]

        combined_feats = numeric_feats + embeddings[idx].tolist()
        features.append(combined_feats)

    features = np.array(features)

    # Check if labels exist
    if "label" in df.columns:
        labels = df["label"].values
        print(f"✅ Features shape: {features.shape}, Labels shape: {labels.shape}")
    else:
        labels = None
        print(f"✅ Features shape: {features.shape}, No labels found (predict mode).")

    return features, labels
