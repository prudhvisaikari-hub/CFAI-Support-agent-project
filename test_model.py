import joblib

model = joblib.load("category_model.pkl")

print("Model loaded successfully!")
print(type(model))