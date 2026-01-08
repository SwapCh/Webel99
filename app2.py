from flask import Flask, request, jsonify, Response
import pandas as pd
import os, json, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics import pairwise_distances_argmin_min

EXCEL_FILE = "Database.xlsx"
MODEL_FILE = "categories_model.json"

app = Flask(__name__)

# ---------------------------------------
# UTILITIES
# ---------------------------------------

def ensure_database():
    """Create Database.xlsx if missing"""
    if not os.path.exists(EXCEL_FILE):
        df = pd.DataFrame(columns=["content"])
        df.to_excel(EXCEL_FILE, index=False)

def load_dataset():
    ensure_database()
    return pd.read_excel(EXCEL_FILE, engine="openpyxl")

def save_model(data):
    with open(MODEL_FILE, "w") as f:
        json.dump(data, f, indent=2)

def load_model():
    if not os.path.exists(MODEL_FILE):
        return None
    with open(MODEL_FILE, "r") as f:
        return json.load(f)

def clean(text):
    text = str(text).lower()
    text = re.sub(r"http\S+|[^a-zA-Z0-9\s]", " ", text)
    return " ".join(text.split())


# ---------------------------------------
# FRONTEND HTML (SERVED FROM FLASK)
# ---------------------------------------

@app.route("/")
def ui():
    html = """
<!DOCTYPE html>
<html>
<head>
  <title>Email Classifier</title>
  <style>
    body { font-family: Arial; margin: 30px; }
    textarea { width: 100%; height: 120px; }
    button { padding: 10px 20px; margin-top: 10px; }
    pre { background: #f4f4f4; padding: 10px; }
  </style>
</head>
<body>

<h2>📌 Train Email Categories</h2>
<button onclick="train()">Train Model</button>
<pre id="trainResult"></pre>

<hr>

<h2>📌 Classify New Email</h2>
<textarea id="emailText" placeholder="Paste email text..."></textarea>
<button onclick="classify()">Classify</button>
<pre id="classifyResult"></pre>

<script>
async function train() {
  const res = await fetch("/train", { method: "POST" });
  const data = await res.json();
  document.getElementById("trainResult").textContent =
    JSON.stringify(data, null, 2);
}

async function classify() {
  const text = document.getElementById("emailText").value;
  const res = await fetch("/classify", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ text })
  });
  const data = await res.json();
  document.getElementById("classifyResult").textContent =
    JSON.stringify(data, null, 2);
}
</script>

</body>
</html>
"""
    return Response(html, mimetype="text/html")


# ---------------------------------------
# TRAIN MODEL
# ---------------------------------------

@app.route("/train", methods=["POST"])
def train_model():
    df = load_dataset()

    if df.empty or df["content"].dropna().shape < (5,):
        return jsonify({
            "status": "error",
            "message": "Not enough emails to train. Add more emails first."
        }), 400

    texts = df["content"].fillna("").apply(clean).tolist()

    vectorizer = TfidfVectorizer(stop_words="english", min_df=2)
    X = vectorizer.fit_transform(texts)

    # Auto-select K based on dataset size
    k = min(10, max(2, len(texts)//40))

    model = KMeans(n_clusters=k, random_state=42)
    labels = model.fit_predict(X)

    df["category_id"] = labels

    categories = {}

    for c in range(k):
        cluster_texts = df[df["category_id"] == c]["content"].tolist()
        categories[str(c)] = {
            "label": f"Category {c+1}",
            "examples": cluster_texts[:3]
        }

    model_data = {
        "vectorizer_vocab": vectorizer.vocabulary_,
        "cluster_centers": model.cluster_centers_.tolist(),
        "categories": categories
    }

    save_model(model_data)

    return jsonify({
        "status": "success",
        "total_emails": len(df),
        "total_categories": len(categories),
        "categories": categories
    })


# ---------------------------------------
# CLASSIFY NEW EMAIL
# ---------------------------------------

@app.route("/classify", methods=["POST"])
def classify_email():
    data = request.get_json()

    if not data or "text" not in data:
        return jsonify({"error": "Missing 'text' field"}), 400

    text = clean(data["text"])

    model_data = load_model()
    if not model_data:
        return jsonify({
            "status": "error",
            "message": "MODEL_NOT_TRAINED — Train first."
        }), 400

    vectorizer = TfidfVectorizer(vocabulary=model_data["vectorizer_vocab"])
    X = vectorizer.fit_transform([text])

    centers = np.array(model_data["cluster_centers"])
    closest, _ = pairwise_distances_argmin_min(X, centers)

    category_id = str(int(closest[0]))

    if category_id in model_data["categories"]:
        label = model_data["categories"][category_id]["label"]
    else:
        label = "NEW TYPE"

    return jsonify({
        "status": "success",
        "assigned_category": label,
        "category_id": category_id,
        "known_categories": model_data["categories"]
    })


# ---------------------------------------
# RUN APP
# ---------------------------------------

if __name__ == "__main__":
    ensure_database()
    app.run(debug=True)
