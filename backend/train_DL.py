import torch
from torch.utils.data import TensorDataset, DataLoader
import torch.nn as nn
import torch.optim as optim
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
import numpy as np
import os
from utils import extract_features_from_df  # Your utils.py should have this

from model_DL import DifficultyClassifier  # You will create this for clarity

# === Load your CSV dataset ===
import pandas as pd
df = pd.read_csv("dataset/mcq_difficulty_dataset.csv")
features, labels = extract_features_from_df(df)
print(f"✅ Feature shape: {features.shape}")  # This will print (num_samples, 775)


device = 'cuda' if torch.cuda.is_available() else 'cpu'

X_train, X_val, y_train, y_val = train_test_split(
    features, labels, test_size=0.2, random_state=42, stratify=labels)

X_train_tensor = torch.tensor(X_train, dtype=torch.float32).to(device)
y_train_tensor = torch.tensor(y_train, dtype=torch.long).to(device)
X_val_tensor = torch.tensor(X_val, dtype=torch.float32).to(device)
y_val_tensor = torch.tensor(y_val, dtype=torch.long).to(device)

train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)

model = DifficultyClassifier(input_dim=X_train.shape[1]).to(device)

class_weights = compute_class_weight(
    class_weight='balanced',
    classes=np.unique(labels),
    y=labels
)
weights = torch.tensor(class_weights, dtype=torch.float).to(device)
criterion = nn.CrossEntropyLoss(weight=weights)

optimizer = optim.Adam(model.parameters(), lr=5e-4, weight_decay=1e-4)
scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=5, factor=0.5)

patience = 7
trigger_times = 0
min_delta = 1e-4
epochs = 60
best_val_loss = float('inf')

# Ensure model directory
os.makedirs("saved_models", exist_ok=True)

for epoch in range(epochs):
    model.train()
    total_loss = 0
    for xb, yb in train_loader:
        optimizer.zero_grad()
        preds = model(xb)
        loss = criterion(preds, yb)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()

    # Validation
    model.eval()
    with torch.no_grad():
        val_outputs = model(X_val_tensor)
        val_loss = criterion(val_outputs, y_val_tensor).item()
        _, val_predicted = torch.max(val_outputs, 1)
        val_acc = (val_predicted == y_val_tensor).float().mean().item()

    print(f"Epoch {epoch+1}/{epochs}, Train Loss: {total_loss/len(train_loader):.4f}, "
          f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc*100:.2f}%")

    scheduler.step(val_loss)

    if val_loss + min_delta < best_val_loss:
        best_val_loss = val_loss
        trigger_times = 0
        torch.save(model.state_dict(), "saved_models/difficulty_classifier_best.pt")
        print(f"✅ Saved best model at epoch {epoch+1} with val_loss {val_loss:.4f}")
    else:
        trigger_times += 1
        print(f"⚠️ No improvement for {trigger_times} epoch(s).")
        if trigger_times >= patience:
            print(f"⛔ Early stopping triggered at epoch {epoch+1}. Stopping training.")
            break

print("✅ Training complete.")
