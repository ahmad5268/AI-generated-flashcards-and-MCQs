import torch
import pandas as pd
import numpy as np
from utils import extract_features_from_df
from model_DL import DifficultyClassifier

# Load new MCQs to predict
df = pd.read_csv("dataset/new_mcqs_for_prediction.csv")
features, _ = extract_features_from_df(df)

device = 'cuda' if torch.cuda.is_available() else 'cpu'
model = DifficultyClassifier(input_dim=features.shape[1])
print(f"✅ Feature shape: {features.shape}")  # This will print (num_samples, 775)
model.load_state_dict(torch.load("saved_models/difficulty_classifier_best.pt", map_location=device))
model.eval()

features_tensor = torch.tensor(features, dtype=torch.float32).to(device)

with torch.no_grad():
    outputs = model(features_tensor)
    _, predicted = torch.max(outputs, 1)

df['predicted_difficulty'] = predicted.cpu().numpy()
df.to_csv("dataset/predicted_mcqs.csv", index=False)
print("✅ Predictions saved to dataset/predicted_mcqs.csv")
print(df[['question', 'predicted_difficulty']].head())
