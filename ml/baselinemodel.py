import pandas as pd
from sklearn.model_selection import train_test_split

# Load your data
df = pd.read_csv("Banglore_traffic_Dataset.csv")  # match your actual filename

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
for col in ['Area Name', 'Road/Intersection Name', 'Weather Conditions']:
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


import joblib

# Save the trained model to a file
joblib.dump(model_clean, "congestion_model.pkl")

# Also save the encoders — we'll need them later to convert
# text (like "Koramangala") into the same numbers the model was trained on
joblib.dump(encoders, "encoders.pkl")

print("Model and encoders saved!")