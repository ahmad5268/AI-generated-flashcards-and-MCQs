import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sentence_transformers import SentenceTransformer, util
import textstat
import joblib

# === Load Data ===
df = pd.read_csv("mcq_dataset.csv")
print(f"✅ Loaded dataset with shape: {df.shape}")

# === Load Sentence Transformer ===
model = SentenceTransformer('all-MiniLM-L6-v2')

# === Feature Extraction ===
def extract_features(row):
    q_text = str(row['question'])
    q_length = len(q_text)
    q_readability = textstat.flesch_reading_ease(q_text)
    has_qmark = int(q_text.strip().endswith("?"))

    options = {
        'A': row['option_a'],
        'B': row['option_b'],
        'C': row['option_c'],
        'D': row['option_d'],
        'E': row['option_e']
    }
    option_lengths = [len(str(opt)) for opt in options.values() if str(opt).strip()]
    opt_len_mean = np.mean(option_lengths) if option_lengths else 0
    opt_len_std = np.std(option_lengths) if option_lengths else 0
    num_options_filled = len(option_lengths)

    correct = str(options.get(row['answer'], ""))
    distractors = [str(v) for k, v in options.items() if k != row['answer'] and str(v).strip()]
    if correct.strip() and distractors:
        embeddings = model.encode([correct] + distractors)
        sims = [util.cos_sim(embeddings[0], embeddings[i+1]).item() for i in range(len(distractors))]
        avg_sim = np.mean(sims)
    else:
        avg_sim = 0.0

    return pd.Series({
        'q_length': q_length,
        'q_readability': q_readability,
        'has_qmark': has_qmark,
        'opt_len_mean': opt_len_mean,
        'opt_len_std': opt_len_std,
        'num_options_filled': num_options_filled,
        'avg_distractor_similarity': avg_sim
    })

features_df = df.apply(extract_features, axis=1)
print("✅ Feature extraction complete.")

# === Prepare Data ===
X = features_df
y = df['label']

# === Train-Test Split ===
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# === Train Model ===
clf = RandomForestClassifier(n_estimators=150, random_state=42)
clf.fit(X_train, y_train)

# === Evaluate ===
y_pred = clf.predict(X_test)
print("✅ Accuracy:", accuracy_score(y_test, y_pred))
print(classification_report(y_test, y_pred))
print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred))

# === Save Model ===
joblib.dump(clf, "mcq_quality_filter.pkl")
print("✅ Model saved as mcq_quality_filter.pkl")
