# from flask import Flask, request, render_template_string, jsonify
# import pandas as pd
# import os, re
# from sklearn.feature_extraction.text import TfidfVectorizer
# from sklearn.cluster import KMeans
# from sklearn.metrics.pairwise import cosine_similarity
# from sklearn.neighbors import NearestCentroid
# import joblib

# DATA_FILE = "Database.xlsx"
# MODEL_FILE = "email_model.pkl"
# VEC_FILE = "vectorizer.pkl"
# CATEGORY_FILE = "categories.csv"

# app = Flask(__name__)

# # ---------------- TEXT CLEANING ----------------
# def clean_text(text):
#     text = str(text or "")
#     text = re.sub(r'\s+', ' ', text)
#     text = re.sub(r'http\S+', '', text)
#     return text.strip().lower()


# # ---------------- TRAIN MODEL ----------------
# def train_model(n_clusters=6):

#     if not os.path.exists(DATA_FILE):
#         return False, "Database.xlsx not found — run email fetcher first"

#     df = pd.read_excel(DATA_FILE)

#     df["content"] = df["content"].apply(clean_text)
#     texts = df["content"].tolist()

#     # Vectorize email text
#     vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
#     X = vectorizer.fit_transform(texts)

#     # Learn categories using KMeans
#     kmeans = KMeans(n_clusters=n_clusters, random_state=42)
#     labels = kmeans.fit_predict(X)

#     # Learn centroid classifier for future prediction
#     centroid_clf = NearestCentroid()
#     centroid_clf.fit(X.toarray(), labels)

#     # Save models
#     joblib.dump(centroid_clf, MODEL_FILE)
#     joblib.dump(vectorizer, VEC_FILE)

#     # Save sample representative text for UI
#     df["category"] = labels
#     df[["content","category"]].to_csv(CATEGORY_FILE, index=False)

#     return True, f"Model trained on {len(df)} emails into {n_clusters} categories"


# # ---------------- CLASSIFY NEW EMAIL ----------------
# def classify_email(text, threshold=0.45):

#     if not os.path.exists(MODEL_FILE):
#         return "MODEL_NOT_TRAINED"

#     clf = joblib.load(MODEL_FILE)
#     vectorizer = joblib.load(VEC_FILE)

#     text = clean_text(text)
#     vec = vectorizer.transform([text])

#     # Predict nearest category
#     pred = clf.predict(vec.toarray())[0]

#     # Compute similarity score
#     centroids = clf.centroids_
#     sim = cosine_similarity(vec.toarray(), [centroids[pred]])[0][0]

#     if sim < threshold:
#         return "NEW TYPE"

#     return int(pred)


# # ---------------------- FRONTEND ----------------------
# HTML_PAGE = """
# <!DOCTYPE html>
# <html>
# <head>
# <title>Email Category Analyzer</title>
# <style>
# body {font-family: Arial; background:#0f172a; color:#e5e7eb; padding:20px;}
# .container {max-width:900px; margin:auto;}
# .card {background:#020617; padding:20px; border-radius:16px; margin-bottom:18px; border:1px solid #1f2937;}
# h1 {color:#38bdf8;}
# button {padding:10px 18px; border-radius:10px; border:none; cursor:pointer;}
# .train {background:#22c55e;}
# .classify {background:#6366f1;}
# textarea {width:100%; height:130px; border-radius:10px; padding:10px;}
# .category {padding:10px; background:#111827; border-radius:10px; margin-top:8px;}
# </style>
# </head>

# <body>
# <div class="container">

# <h1>📧 Email Category Analyzer</h1>

# <div class="card">
# <h3>🔹 Train / Rebuild Categories</h3>
# <form method="post" action="/train">
# <button class="train">Train From Existing Emails</button>
# </form>
# </div>

# <div class="card">
# <h3>🧠 Classify New Email</h3>
# <form method="post" action="/classify">
# <textarea name="email_text" placeholder="Paste email text here..."></textarea>
# <br><br>
# <button class="classify">Classify Email</button>
# </form>

# {% if result %}
# <div class="category">
# <strong>Result:</strong> {{ result }}
# </div>
# {% endif %}
# </div>

# <div class="card">
# <h3>📂 Existing Categories</h3>

# {% for c in categories %}
# <div class="category">
# <b>Category {{c.category}}</b><br>
# <i>Example:</i> {{c.content[:140]}}...
# </div>
# {% endfor %}
# </div>

# </div>
# </body>
# </html>
# """


# @app.route("/")
# def home():
#     categories = []
#     if os.path.exists(CATEGORY_FILE):
#         df = pd.read_csv(CATEGORY_FILE)
#         categories = df.groupby("category").head(1).to_dict(orient="records")
#     return render_template_string(HTML_PAGE, categories=categories)


# @app.route("/train", methods=["POST"])
# def train():
#     ok, msg = train_model()
#     return render_template_string(HTML_PAGE, result=msg, categories=[])


# @app.route("/classify", methods=["POST"])
# def classify():
#     text = request.form.get("email_text","")
#     result = classify_email(text)
#     return render_template_string(HTML_PAGE, result=result, categories=[])


# @app.route("/api/classify", methods=["POST"])
# def api_classify():
#     text = request.json.get("text","")
#     return jsonify({"category": classify_email(text)})


# if __name__ == "__main__":
#     app.run(debug=True)




from flask import Flask, request, render_template_string
import pandas as pd
import os

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity

import re

# ==========================
# CONFIG
# ==========================
EXCEL_FILE = "Database.xlsx"
N_CLUSTERS = 5
SIM_THRESHOLD = 0.45   # below this → mark as NEW TYPE
# ==========================

app = Flask(__name__)

kmeans_model = None
vectorizer = None
category_keywords = []


# --------- TEXT CLEANER ----------
def clean_text(t):
    if t is None:
        return ""
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"http\S+", "", t)
    return t.lower().strip()


# --------- KEYWORD LABEL EXTRACTOR ----------
def extract_keywords(X, labels, vectorizer, top_n=4):
    feature_names = vectorizer.get_feature_names_out()
    keywords = []

    for c in range(max(labels) + 1):
        cluster_ids = (labels == c)

        if cluster_ids.sum() == 0:
            keywords.append("Unknown Cluster")
            continue

        cluster_center = X[cluster_ids].mean(axis=0)

        word_ids = cluster_center.toarray().ravel().argsort()[-top_n:]
        words = [feature_names[i] for i in word_ids]

        keywords.append(" / ".join(words))

    return keywords


# ============= TRAIN MODEL =============
@app.route("/train", methods=["POST"])
def train_model():
    global kmeans_model, vectorizer, category_keywords

    if not os.path.exists(EXCEL_FILE):
        return {"error": "DATABASE_NOT_FOUND",
                "message": "Run the Gmail fetcher script to create Database.xlsx first."}, 400

    df = pd.read_excel(EXCEL_FILE, engine="openpyxl")

    if "content" not in df.columns:
        return {"error": "INVALID_SCHEMA",
                "message": "Database.xlsx must contain a 'content' column."}, 400

    df = df[df["content"].astype(str).str.strip() != ""]
    df["content"] = df["content"].apply(clean_text)

    if len(df) < 10:
        return {"error": "NOT_ENOUGH_EMAILS",
                "message": f"Only {len(df)} emails found. Need at least 10 to cluster."}, 400

    print(f"📊 Training on {len(df)} emails...")

    vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
    X = vectorizer.fit_transform(df["content"])

    k = min(N_CLUSTERS, max(2, len(df) // 10))  # auto adjust

    kmeans = KMeans(n_clusters=k, random_state=42)
    labels = kmeans.fit_predict(X)

    kmeans_model = kmeans
    category_keywords = extract_keywords(X, labels, vectorizer)

    return {
        "status": "TRAINED",
        "total_emails_used": int(len(df)),
        "num_categories": int(len(category_keywords)),
        "categories": category_keywords
    }


# ============= CLASSIFY NEW EMAIL =============
@app.route("/classify", methods=["POST"])
def classify_email():
    global kmeans_model, vectorizer, category_keywords

    if kmeans_model is None or vectorizer is None:
        return {"error": "MODEL_NOT_TRAINED"}, 400

    text = request.form.get("email_text", "").strip()

    if not text:
            return {"error": "EMPTY_TEXT"}, 400

    text = clean_text(text)

    vec = vectorizer.transform([text])
    sims = cosine_similarity(vec, kmeans_model.cluster_centers_)

    best_cluster = sims.argmax()
    score = sims[0][best_cluster]

    if score < SIM_THRESHOLD:
        category_name = "NEW TYPE"
    else:
        category_name = category_keywords[best_cluster]

    return {
        "predicted_cluster": int(best_cluster),
        "similarity_score": float(score),
        "category_name": category_name,
        "total_categories": len(category_keywords),
        "categories": category_keywords
    }


# ============= FRONTEND UI (HTML + CSS) =============
@app.route("/")
def home():
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
<title>Email Classifier</title>

<style>
body{
  font-family: Arial;
  background:#0f172a;
  color:white;
  padding:30px;
}
.container{
  max-width:900px;
  margin:auto;
}
.card{
  background:#020617;
  padding:20px;
  border-radius:14px;
  margin-bottom:20px;
}
button{
  padding:10px 18px;
  border-radius:8px;
  border:none;
  cursor:pointer;
  font-weight:bold;
}
.train{ background:#38bdf8; }
.classify{ background:#4ade80; }
textarea{
  width:100%;
  height:160px;
  padding:10px;
  border-radius:8px;
}
#result{
  background:#020617;
  padding:20px;
  border-radius:12px;
  margin-top:15px;
  white-space:pre-line;
}
</style>

</head>
<body>

<div class="container">

<div class="card">
  <h2>📊 Train Email Category Model</h2>
  <button class="train" onclick="train()">Train From Database.xlsx</button>
  <p id="train_status"></p>
</div>

<div class="card">
  <h2>📬 Classify New Email</h2>

  <form id="classifyForm">
    <textarea name="email_text" placeholder="Paste email body here..."></textarea><br><br>
    <button class="classify" type="submit">Classify Email</button>
  </form>

  <div id="result"></div>
</div>

</div>


<script>

function train(){
 fetch("/train", {method:"POST"})
 .then(r => r.json())
 .then(d => {
   if(d.error){
      document.getElementById("train_status").innerText =
        "❌ " + d.error + "\\n" + (d.message || "");
      return;
   }

   document.getElementById("train_status").innerText =
     "✅ Model Trained\\n" +
     "Emails Used: " + d.total_emails_used + "\\n" +
     "Categories: " + d.num_categories + "\\n\\n" +
     d.categories.map((c,i)=> (i+" ➝ "+c)).join("\\n");
 });
}


document.getElementById("classifyForm").addEventListener("submit", e=>{
 e.preventDefault();

 let formData = new FormData(e.target);

 fetch("/classify", {method:"POST", body:formData})
 .then(r => r.json())
 .then(d => {

   if(d.error){
      document.getElementById("result").innerText =
        "❌ " + d.error;
      return;
   }

   document.getElementById("result").innerHTML =
     "📌 Predicted Category: " + d.category_name + "\\n" +
     "Cluster Index: " + d.predicted_cluster + "\\n" +
     "Similarity Score: " + d.similarity_score.toFixed(3) + "\\n" +
     "Total Categories: " + d.total_categories + "\\n\\n" +
     "📚 Existing Categories:\\n" +
     d.categories.map((c,i)=> (i+" ➝ "+c)).join("\\n");
 });
});

</script>

</body>
</html>
""")


# ============= START APP =============
if __name__ == "__main__":
    print("🚀 Email Classifier Running...")
    app.run(debug=True)
