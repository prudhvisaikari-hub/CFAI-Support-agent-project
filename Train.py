import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib

df = pd.read_csv("tickets.csv")

X = df["text"]
y_cat = df["category"]
y_pri = df["priority"]

X_train, X_test, y_cat_train, y_cat_test = train_test_split(X, y_cat, test_size=0.2)
_, _, y_pri_train, y_pri_test = train_test_split(X, y_pri, test_size=0.2)

cat_model = Pipeline([
    ("tfidf", TfidfVectorizer()),
    ("clf", LogisticRegression())
])

pri_model = Pipeline([
    ("tfidf", TfidfVectorizer()),
    ("clf", LogisticRegression())
])

cat_model.fit(X_train, y_cat_train)
pri_model.fit(X_train, y_pri_train)

joblib.dump(cat_model, "category_model.pkl")
joblib.dump(pri_model, "priority_model.pkl")

print("Models trained and saved.")


