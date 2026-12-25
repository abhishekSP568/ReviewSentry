import sys, joblib, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "sample_reviews.csv")
df = df.rename(columns={"text_": "text"})
y = df["label"].isin(["fake", "CG"]).astype(int)   # 1 = fake
Xtr, Xte, ytr, yte = train_test_split(df["text"], y, test_size=0.2, stratify=y, random_state=42)
model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=1000))
model.fit(Xtr, ytr)
print(classification_report(yte, model.predict(Xte), target_names=["genuine", "fake"]))
joblib.dump(model, "model.pkl")
