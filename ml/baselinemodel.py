from pathlib import Path
import argparse

import pandas as pd
from sklearn.model_selection import train_test_split

# Load the dataset from an explicit path or from this script's directory.
parser = argparse.ArgumentParser(description="Train and evaluate the traffic model")
parser.add_argument(
    "dataset",
    nargs="?",
    default="Banglore_traffic_Dataset.csv",
    help="CSV path; defaults to Banglore_traffic_Dataset.csv beside this script",
)
args = parser.parse_args()

dataset_path = Path(args.dataset)
if not dataset_path.is_absolute():
    dataset_path = Path(__file__).resolve().parent / dataset_path

if not dataset_path.exists():
    raise FileNotFoundError(
        f"Dataset not found: {dataset_path}\n"
        "Place the Kaggle CSV in the ml folder or pass its path, "
        "for example: python baselinemodel.py path\\to\\dataset.csv"
    )

df = pd.read_csv(dataset_path)

# Split into teaching (80%) and testing (20%) piles
train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)

print("Teaching pile size:", train_df.shape)
print("Testing pile size:", test_df.shape)

from sklearn.metrics import mean_absolute_error

# Guesser 1: just always predict the overall average
overall_avg = train_df['Congestion Level'].mean()
print("Guesser 1 always predicts:", overall_avg)

# Apply this same guess to every row in the test pile
guess1_predictions = [overall_avg] * len(test_df)

# Check how wrong it was
guess1_mae = mean_absolute_error(test_df['Congestion Level'], guess1_predictions)
print("Guesser 1 wrongness score (MAE):", guess1_mae)


 # Guesser 2: predict each road's own average congestion
road_averages = train_df.groupby('Road/Intersection Name')['Congestion Level'].mean()

# For each row in the test pile, look up that road's average
guess2_predictions = test_df['Road/Intersection Name'].map(road_averages)

# Check how wrong it was
guess2_mae = mean_absolute_error(test_df['Congestion Level'], guess2_predictions)
print("Guesser 2 wrongness score (MAE):", guess2_mae)

#Guesser 3 (Random Forest using multiple features)
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

# Copy data so we don't mess up the original
train_ml = train_df.copy()
test_ml = test_df.copy()

# Pick the features (inputs) we'll use to predict Congestion Level
features = ['Area Name', 'Road/Intersection Name', 'Traffic Volume', 
            'Average Speed', 'Road Capacity Utilization', 
            'Incident Reports', 'Weather Conditions']

# Machine learning models need numbers, not text — so convert text columns to numbers
encoders = {}
for col in ['Area Name', 'Road/Intersection Name', 'Weather Conditions', 'Roadwork and Construction Activity']:
    le = LabelEncoder()
    train_ml[col] = le.fit_transform(train_ml[col])
    test_ml[col] = le.transform(test_ml[col])
    encoders[col] = le

X_train = train_ml[features]
y_train = train_ml['Congestion Level']
X_test = test_ml[features]
y_test = test_ml['Congestion Level']

# Build and train the Random Forest
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Make predictions and check wrongness
guess3_predictions = model.predict(X_test)
guess3_mae = mean_absolute_error(y_test, guess3_predictions)
print("Guesser 3 (Random Forest) wrongness score (MAE):", guess3_mae)


# Version without possibly-leaking features
features_clean = ['Area Name', 'Road/Intersection Name', 'Weather Conditions', 'Incident Reports']

X_train_clean = train_ml[features_clean]
X_test_clean = test_ml[features_clean]

model_clean = RandomForestRegressor(n_estimators=100, random_state=42)
model_clean.fit(X_train_clean, y_train)

guess3_clean_predictions = model_clean.predict(X_test_clean)
guess3_clean_mae = mean_absolute_error(y_test, guess3_clean_predictions)
print("Guesser 3 (clean features) wrongness score (MAE):", guess3_clean_mae)

# Compare additional non-leaking features one at a time.
feature_experiments = [
    ("v1", "Area, Road, Weather, Incidents", features_clean),
    ("v2", "Area, Road, Weather, Incidents, Parking Usage", features_clean + ['Parking Usage']),
    ("v3", "Area, Road, Weather, Incidents, Pedestrian Count", features_clean + ['Pedestrian and Cyclist Count']),
    ("v5", "Area, Road, Weather, Incidents, Public Transport Usage", features_clean + ['Public Transport Usage']),
    ("v6", "Area, Road, Weather, Incidents, Roadwork Activity", features_clean + ['Roadwork and Construction Activity']),
    ("v7", "Area, Road, Weather, Incidents, Traffic Signal Compliance", features_clean + ['Traffic Signal Compliance']),
    ("v8", "Area, Road, Weather, Incidents, Environmental Impact", features_clean + ['Environmental Impact']),
]

experiment_scores = {"v1": guess3_clean_mae}
experiment_models = {"v1": model_clean}
for version, description, experiment_features in feature_experiments[1:]:
    experiment_model = RandomForestRegressor(n_estimators=100, random_state=42)
    experiment_model.fit(train_ml[experiment_features], y_train)
    predictions = experiment_model.predict(test_ml[experiment_features])
    experiment_scores[version] = mean_absolute_error(y_test, predictions)
    experiment_models[version] = experiment_model
    print(f"{version} ({description}) MAE: {experiment_scores[version]}")

# The dataset has Date rather than a day-name column, so derive a weekend flag.
train_ml['Is Weekend'] = (pd.to_datetime(train_df['Date']).dt.dayofweek >= 5).astype(int)
test_ml['Is Weekend'] = (pd.to_datetime(test_df['Date']).dt.dayofweek >= 5).astype(int)
weekend_features = features_clean + ['Is Weekend']
weekend_model = RandomForestRegressor(n_estimators=100, random_state=42)
weekend_model.fit(train_ml[weekend_features], y_train)
weekend_predictions = weekend_model.predict(test_ml[weekend_features])
weekend_mae = mean_absolute_error(y_test, weekend_predictions)
print("v4 (clean features + Weekday/Weekend) MAE:", weekend_mae)
experiment_scores["v4"] = weekend_mae
experiment_models["v4"] = weekend_model

safe_versions = [version for version in experiment_scores if version != "v8"]
best_version = min(safe_versions, key=experiment_scores.get)
best_features = next(
    experiment_features
    for version, _, experiment_features in feature_experiments
    if version == best_version
)
if best_version == "v4":
    best_features = weekend_features
best_model = experiment_models[best_version]
print(f"Best model: {best_version} with MAE {experiment_scores[best_version]}")

results_path = Path(__file__).resolve().parent / "results.md"
results_path.write_text(
    "# ML Experiment Results\n\n"
    "| Version | Features Used | Wrongness Score (MAE) |\n"
    "|---|---|---:|\n"
    f"| v1 | Area, Road, Weather, Incidents | {experiment_scores['v1']:.2f} |\n"
    f"| v2 | + Parking Usage | {experiment_scores['v2']:.2f} |\n"
    f"| v3 | + Pedestrian Count | {experiment_scores['v3']:.2f} |\n"
    f"| v4 | + Weekday vs Weekend | {weekend_mae:.2f} |\n"
    f"| v5 | + Public Transport Usage | {experiment_scores['v5']:.2f} |\n"
    f"| v6 | + Roadwork Activity | {experiment_scores['v6']:.2f} |\n"
    f"| v7 | + Traffic Signal Compliance | {experiment_scores['v7']:.2f} |\n"
    f"| v8 | + Environmental Impact (review for leakage) | {experiment_scores['v8']:.2f} |\n",
    encoding="utf-8",
)
print(f"Results table saved to {results_path}")


import joblib

# Save the best tested model and its input feature contract.
joblib.dump(best_model, Path(__file__).resolve().parent / "congestion_model.pkl")
joblib.dump(encoders, Path(__file__).resolve().parent / "encoders.pkl")
joblib.dump(best_features, Path(__file__).resolve().parent / "model_features.pkl")

# Also save the encoders — we'll need them later to convert
# text (like "Koramangala") into the same numbers the model was trained on
print(f"Model, encoders, and feature contract saved for {best_version}!")