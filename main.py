from flask import Flask, request, render_template_string, jsonify
import pandas as pd
import os
import re
import json
import joblib
from datetime import datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestCentroid
from email.parser import Parser
from imap_tools import MailBox, AND
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ==========================
# CONFIGURATION
# ==========================
EMAIL = "testingforwebel@gmail.com"
PASSWORD = "wobyqjnhivhretat"
IMAP_SERVER = "imap.gmail.com"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EXCEL_FILE = "Database.xlsx"
EML_DIR = "emails"
MODEL_FILE = "email_model.pkl"
VEC_FILE = "vectorizer.pkl"
CATEGORY_FILE = "categories.json"
REPLY_PATTERNS_FILE = "reply_patterns.json"
SIM_THRESHOLD = 0.35  # Below this → NEW TYPE
# ==========================

app = Flask(__name__)

# ==========================
# UTILITY FUNCTIONS
# ==========================

def clean_text(text):
    """Clean and normalize text"""
    if not text:
        return ""
    text = str(text).lower()
    text = re.sub(r'http\S+', '', text)
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def read_eml_files():
    """Read all .eml files from emails directory"""
    emails_data = []
    
    if not os.path.exists(EML_DIR):
        return emails_data
    
    for filename in os.listdir(EML_DIR):
        if filename.endswith('.eml'):
            filepath = os.path.join(EML_DIR, filename)
            try:
                # Try reading as binary first
                try:
                    with open(filepath, 'rb') as f:
                        msg = Parser().parsebytes(f.read())
                except:
                    # Fallback to text reading
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        msg = Parser().parse(f)
                    
                # Extract email content
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        if content_type == "text/plain":
                            payload = part.get_payload(decode=True)
                            if payload:
                                body = payload.decode('utf-8', errors='ignore')
                                break
                        elif content_type == "text/html" and not body:
                            payload = part.get_payload(decode=True)
                            if payload:
                                body = payload.decode('utf-8', errors='ignore')
                else:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        body = payload.decode('utf-8', errors='ignore')
                    elif isinstance(msg.get_payload(), str):
                        body = msg.get_payload()
                
                emails_data.append({
                    'from': str(msg.get('From', '')),
                    'subject': str(msg.get('Subject', '')),
                    'content': body,
                    'date': str(msg.get('Date', '')),
                    'eml_file': filename
                })
            except Exception as e:
                print(f"Error reading {filename}: {e}")
                # Try simple text reading as last resort
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        # Simple extraction
                        emails_data.append({
                            'from': '',
                            'subject': filename,
                            'content': content,
                            'date': '',
                            'eml_file': filename
                        })
                except:
                    pass
    
    return emails_data


def load_reply_patterns():
    """Load learned reply patterns"""
    if os.path.exists(REPLY_PATTERNS_FILE):
        with open(REPLY_PATTERNS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_reply_patterns(patterns):
    """Save learned reply patterns"""
    with open(REPLY_PATTERNS_FILE, 'w', encoding='utf-8') as f:
        json.dump(patterns, f, indent=2, ensure_ascii=False)


def generate_reply(email_text, category_id, category_name):
    """Generate auto-reply based on learned patterns"""
    patterns = load_reply_patterns()
    
    # Check if we have a pattern for this category
    if str(category_id) in patterns:
        pattern = patterns[str(category_id)]
        # Use the most common reply template
        if pattern.get('replies'):
            return pattern['replies'][0]  # Use first/most common reply
    
    # Default reply if no pattern exists
    return f"Thank you for your email. We have received your message regarding: {category_name}. We will get back to you soon.\n\nBest regards,\nSupport Team"


# ==========================
# ML MODEL FUNCTIONS
# ==========================

def train_model():
    """Train ML model from .eml files and Database.xlsx"""
    
    # Read from .eml files
    eml_data = read_eml_files()
    
    # Also read from Excel if exists
    excel_data = []
    if os.path.exists(EXCEL_FILE):
        try:
            df = pd.read_excel(EXCEL_FILE, engine="openpyxl")
            if 'content' in df.columns:
                for _, row in df.iterrows():
                    if pd.notna(row.get('content')):
                        excel_data.append({
                            'content': str(row['content']),
                            'from': str(row.get('from', '')),
                            'subject': str(row.get('subject', '')),
                            'reply_content': str(row.get('reply_content', ''))
                        })
        except Exception as e:
            print(f"Error reading Excel: {e}")
    
    # Combine all emails
    all_emails = eml_data + excel_data
    
    if len(all_emails) < 3:
        return False, "Not enough emails to train. Need at least 3 emails."
    
    # Extract and clean text
    texts = []
    email_metadata = []
    
    for email_data in all_emails:
        content = email_data.get('content', '')
        cleaned = clean_text(content)
        if cleaned:
            texts.append(cleaned)
            email_metadata.append(email_data)
    
    if len(texts) < 3:
        return False, f"Not enough valid email content. Found {len(texts)} emails with content."
    
    # Determine number of clusters (auto-adjust)
    n_clusters = min(6, max(2, len(texts) // 2))
    
    # Vectorize
    vectorizer = TfidfVectorizer(stop_words='english', max_features=5000, min_df=1)
    X = vectorizer.fit_transform(texts)
    
    # Cluster using KMeans
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X)
    
    # Train classifier for prediction
    centroid_clf = NearestCentroid()
    centroid_clf.fit(X.toarray(), labels)
    
    # Save models
    joblib.dump(centroid_clf, MODEL_FILE)
    joblib.dump(vectorizer, VEC_FILE)
    
    # Extract category information
    categories = {}
    reply_patterns = {}
    
    for cat_id in range(n_clusters):
        cat_emails = [email_metadata[i] for i in range(len(email_metadata)) if labels[i] == cat_id]
        
        # Get representative text
        if cat_emails:
            rep_text = cat_emails[0]['content'][:200] if cat_emails[0].get('content') else ""
            
            categories[str(cat_id)] = {
                'id': cat_id,
                'name': f"Category {cat_id + 1}",
                'count': len(cat_emails),
                'example': rep_text
            }
            
            # Learn reply patterns from existing replies
            replies = []
            for email_data in cat_emails:
                reply = email_data.get('reply_content', '')
                if reply and reply.strip():
                    replies.append(reply.strip())
            
            if replies:
                reply_patterns[str(cat_id)] = {
                    'category_name': f"Category {cat_id + 1}",
                    'replies': replies[:5],  # Keep top 5 replies
                    'count': len(replies)
                }
    
    # Save categories and reply patterns
    with open(CATEGORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(categories, f, indent=2, ensure_ascii=False)
    
    save_reply_patterns(reply_patterns)
    
    return True, f"Model trained successfully on {len(texts)} emails into {n_clusters} categories."


def classify_email(email_text):
    """Classify email into category"""
    
    if not os.path.exists(MODEL_FILE) or not os.path.exists(VEC_FILE):
        return None, "MODEL_NOT_TRAINED", 0.0
    
    # Load models
    clf = joblib.load(MODEL_FILE)
    vectorizer = joblib.load(VEC_FILE)
    
    # Clean and vectorize
    cleaned_text = clean_text(email_text)
    vec = vectorizer.transform([cleaned_text])
    
    # Predict
    pred = clf.predict(vec.toarray())[0]
    
    # Calculate similarity
    centroids = clf.centroids_
    sim = cosine_similarity(vec.toarray(), [centroids[pred]])[0][0]
    
    # Load categories
    if os.path.exists(CATEGORY_FILE):
        with open(CATEGORY_FILE, 'r', encoding='utf-8') as f:
            categories = json.load(f)
        category_name = categories.get(str(pred), {}).get('name', f"Category {pred + 1}")
    else:
        category_name = f"Category {pred + 1}"
    
    # Check if similarity is too low (NEW TYPE)
    if sim < SIM_THRESHOLD:
        return "NEW_TYPE", "NEW TYPE - Requires Operator Review", sim
    
    return int(pred), category_name, sim


def send_email(to_email, subject, body):
    """Send email via SMTP"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL, PASSWORD)
        server.send_message(msg)
        server.quit()
        
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)


# ==========================
# FLASK ROUTES
# ==========================

@app.route("/")
def home():
    """Main dashboard"""
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/train", methods=["POST"])
def api_train():
    """Train the model"""
    success, message = train_model()
    if success:
        # Load categories for response
        categories = {}
        if os.path.exists(CATEGORY_FILE):
            with open(CATEGORY_FILE, 'r', encoding='utf-8') as f:
                categories = json.load(f)
        
        return jsonify({
            'status': 'success',
            'message': message,
            'categories': categories
        })
    else:
        return jsonify({
            'status': 'error',
            'message': message
        }), 400


@app.route("/api/classify", methods=["POST"])
def api_classify():
    """Classify email text"""
    data = request.get_json()
    email_text = data.get('text', '')
    
    if not email_text:
        return jsonify({'error': 'No text provided'}), 400
    
    category_id, category_name, similarity = classify_email(email_text)
    
    if category_id == "MODEL_NOT_TRAINED":
        return jsonify({'error': 'Model not trained. Please train first.'}), 400
    
    # Load categories
    categories = {}
    if os.path.exists(CATEGORY_FILE):
        with open(CATEGORY_FILE, 'r', encoding='utf-8') as f:
            categories = json.load(f)
    
    return jsonify({
        'category_id': str(category_id),
        'category_name': category_name,
        'similarity': float(similarity),
        'is_new_type': category_id == "NEW_TYPE",
        'categories': categories
    })


@app.route("/api/auto-reply", methods=["POST"])
def api_auto_reply():
    """Classify and auto-reply to email"""
    data = request.get_json()
    email_text = data.get('text', '')
    to_email = data.get('to', '')
    subject = data.get('subject', 'Re: Your Email')
    
    if not email_text:
        return jsonify({'error': 'No email text provided'}), 400
    
    # Classify
    category_id, category_name, similarity = classify_email(email_text)
    
    if category_id == "MODEL_NOT_TRAINED":
        return jsonify({'error': 'Model not trained. Please train first.'}), 400
    
    # Generate reply
    if category_id == "NEW_TYPE":
        reply_body = f"Thank you for your email. This appears to be a new type of inquiry. Our team will review it and get back to you shortly.\n\nBest regards,\nSupport Team"
    else:
        reply_body = generate_reply(email_text, category_id, category_name)
    
    # Send email if to_email provided
    if to_email:
        success, msg = send_email(to_email, subject, reply_body)
        if not success:
            return jsonify({'error': f'Failed to send email: {msg}'}), 500
    
    return jsonify({
        'category_id': str(category_id),
        'category_name': category_name,
        'similarity': float(similarity),
        'reply_generated': reply_body,
        'email_sent': bool(to_email)
    })


@app.route("/api/categories", methods=["GET"])
def api_categories():
    """Get all categories"""
    categories = {}
    if os.path.exists(CATEGORY_FILE):
        with open(CATEGORY_FILE, 'r', encoding='utf-8') as f:
            categories = json.load(f)
    
    reply_patterns = load_reply_patterns()
    
    return jsonify({
        'categories': categories,
        'reply_patterns': reply_patterns
    })


@app.route("/api/fetch-emails", methods=["POST"])
def api_fetch_emails():
    """Fetch latest emails from Gmail"""
    try:
        from email_fetcher import fetch_last_emails_as_eml
        count = fetch_last_emails_as_eml()
        return jsonify({
            'status': 'success',
            'message': f'Fetched {count} emails',
            'count': count
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route("/api/new-type-emails", methods=["GET"])
def api_new_type_emails():
    """Get emails that were classified as NEW TYPE"""
    # This would typically be stored in a database
    # For now, return empty list
    return jsonify({
        'emails': []
    })


# ==========================
# HTML TEMPLATE
# ==========================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Email Classification & Auto-Reply System</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            color: #333;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            transition: transform 0.3s ease;
        }
        
        .card:hover {
            transform: translateY(-5px);
        }
        
        .card h2 {
            color: #667eea;
            margin-bottom: 15px;
            font-size: 1.5em;
        }
        
        .btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 12px 25px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
            transition: all 0.3s ease;
            margin: 5px;
        }
        
        .btn:hover {
            transform: scale(1.05);
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        
        .btn-success {
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        }
        
        .btn-danger {
            background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
        }
        
        .btn-info {
            background: linear-gradient(135deg, #3494e6 0%, #ec6ead 100%);
        }
        
        textarea {
            width: 100%;
            min-height: 150px;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 14px;
            font-family: inherit;
            resize: vertical;
            transition: border-color 0.3s ease;
        }
        
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        
        input[type="text"], input[type="email"] {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 14px;
            margin-bottom: 10px;
            transition: border-color 0.3s ease;
        }
        
        input:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .result-box {
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 15px;
            margin-top: 15px;
            border-radius: 5px;
            white-space: pre-wrap;
            font-family: 'Courier New', monospace;
        }
        
        .result-box.success {
            border-left-color: #38ef7d;
            background: #e8f5e9;
        }
        
        .result-box.error {
            border-left-color: #f45c43;
            background: #ffebee;
        }
        
        .result-box.warning {
            border-left-color: #ffa726;
            background: #fff3e0;
        }
        
        .category-list {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .category-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            border: 2px solid #e0e0e0;
        }
        
        .category-item h3 {
            color: #667eea;
            margin-bottom: 8px;
        }
        
        .category-item p {
            color: #666;
            font-size: 0.9em;
            margin-top: 5px;
        }
        
        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }
        
        .loading.active {
            display: block;
        }
        
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
        }
        
        .status-badge {
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
            margin-left: 10px;
        }
        
        .status-badge.new-type {
            background: #ffa726;
            color: white;
        }
        
        .status-badge.classified {
            background: #38ef7d;
            color: white;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📧 Email Classification & Auto-Reply System</h1>
            <p>ML-Powered Email Management</p>
        </div>
        
        <!-- Fetch Emails Card -->
        <div class="card">
            <h2>📥 Fetch Latest Emails</h2>
            <p>Fetch the last 6 emails from Gmail and save as .eml files</p>
            <button class="btn btn-info" onclick="fetchEmails()">Fetch Emails</button>
            <div id="fetchResult"></div>
        </div>
        
        <!-- Train Model Card -->
        <div class="card">
            <h2>🤖 Train ML Model</h2>
            <p>Train the classification model using fetched emails</p>
            <button class="btn btn-success" onclick="trainModel()">Train Model</button>
            <div id="trainResult"></div>
        </div>
        
        <!-- Classify Email Card -->
        <div class="card">
            <h2>🔍 Classify Email</h2>
            <textarea id="classifyText" placeholder="Paste email content here..."></textarea>
            <button class="btn" onclick="classifyEmail()">Classify Email</button>
            <div id="classifyResult"></div>
        </div>
        
        <!-- Auto-Reply Card -->
        <div class="card">
            <h2>✉️ Auto-Reply to Email</h2>
            <input type="email" id="replyTo" placeholder="Recipient Email">
            <input type="text" id="replySubject" placeholder="Subject (optional)">
            <textarea id="replyText" placeholder="Email content to reply to..."></textarea>
            <button class="btn btn-success" onclick="autoReply()">Generate & Send Reply</button>
            <div id="replyResult"></div>
        </div>
        
        <!-- Categories Card -->
        <div class="card">
            <h2>📂 Email Categories</h2>
            <button class="btn btn-info" onclick="loadCategories()">Refresh Categories</button>
            <div id="categoriesResult"></div>
        </div>
        
        <!-- Loading Indicator -->
        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p>Processing...</p>
        </div>
    </div>
    
    <script>
        function showLoading(show) {
            document.getElementById('loading').classList.toggle('active', show);
        }
        
        function showResult(elementId, message, type = 'info') {
            const element = document.getElementById(elementId);
            element.innerHTML = `<div class="result-box ${type}">${message}</div>`;
        }
        
        async function fetchEmails() {
            showLoading(true);
            try {
                const response = await fetch('/api/fetch-emails', { method: 'POST' });
                const data = await response.json();
                
                if (data.status === 'success') {
                    showResult('fetchResult', `✅ ${data.message}`, 'success');
                } else {
                    showResult('fetchResult', `❌ Error: ${data.message}`, 'error');
                }
            } catch (error) {
                showResult('fetchResult', `❌ Error: ${error.message}`, 'error');
            }
            showLoading(false);
        }
        
        async function trainModel() {
            showLoading(true);
            try {
                const response = await fetch('/api/train', { method: 'POST' });
                const data = await response.json();
                
                if (data.status === 'success') {
                    let message = `✅ ${data.message}\\n\\n`;
                    message += `Categories Created:\\n`;
                    for (const [id, cat] of Object.entries(data.categories)) {
                        message += `  • ${cat.name} (${cat.count} emails)\\n`;
                    }
                    showResult('trainResult', message, 'success');
                    loadCategories();
                } else {
                    showResult('trainResult', `❌ Error: ${data.message}`, 'error');
                }
            } catch (error) {
                showResult('trainResult', `❌ Error: ${error.message}`, 'error');
            }
            showLoading(false);
        }
        
        async function classifyEmail() {
            const text = document.getElementById('classifyText').value.trim();
            if (!text) {
                showResult('classifyResult', '❌ Please enter email text', 'error');
                return;
            }
            
            showLoading(true);
            try {
                const response = await fetch('/api/classify', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text: text })
                });
                const data = await response.json();
                
                if (data.error) {
                    showResult('classifyResult', `❌ ${data.error}`, 'error');
                } else {
                    const badge = data.is_new_type 
                        ? '<span class="status-badge new-type">NEW TYPE</span>' 
                        : '<span class="status-badge classified">CLASSIFIED</span>';
                    let message = `${badge}\\n`;
                    message += `Category: ${data.category_name}\\n`;
                    message += `Similarity Score: ${(data.similarity * 100).toFixed(1)}%\\n`;
                    if (data.is_new_type) {
                        message += `\\n⚠️ This email requires operator review.`;
                    }
                    showResult('classifyResult', message, data.is_new_type ? 'warning' : 'success');
                }
            } catch (error) {
                showResult('classifyResult', `❌ Error: ${error.message}`, 'error');
            }
            showLoading(false);
        }
        
        async function autoReply() {
            const text = document.getElementById('replyText').value.trim();
            const toEmail = document.getElementById('replyTo').value.trim();
            const subject = document.getElementById('replySubject').value.trim() || 'Re: Your Email';
            
            if (!text) {
                showResult('replyResult', '❌ Please enter email text', 'error');
                return;
            }
            
            if (!toEmail) {
                showResult('replyResult', '⚠️ No recipient email provided. Reply will be generated but not sent.', 'warning');
            }
            
            showLoading(true);
            try {
                const response = await fetch('/api/auto-reply', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ 
                        text: text, 
                        to: toEmail,
                        subject: subject
                    })
                });
                const data = await response.json();
                
                if (data.error) {
                    showResult('replyResult', `❌ ${data.error}`, 'error');
                } else {
                    let message = `Category: ${data.category_name}\\n`;
                    message += `Similarity: ${(data.similarity * 100).toFixed(1)}%\\n\\n`;
                    message += `Generated Reply:\\n`;
                    message += `─────────────────────────\\n`;
                    message += `${data.reply_generated}\\n`;
                    message += `─────────────────────────\\n\\n`;
                    if (data.email_sent) {
                        message += `✅ Email sent successfully!`;
                    } else {
                        message += `ℹ️ Reply generated but not sent (no recipient provided)`;
                    }
                    showResult('replyResult', message, 'success');
                }
            } catch (error) {
                showResult('replyResult', `❌ Error: ${error.message}`, 'error');
            }
            showLoading(false);
        }
        
        async function loadCategories() {
            try {
                const response = await fetch('/api/categories');
                const data = await response.json();
                
                let html = '<div class="category-list">';
                for (const [id, cat] of Object.entries(data.categories)) {
                    html += `
                        <div class="category-item">
                            <h3>${cat.name}</h3>
                            <p><strong>ID:</strong> ${cat.id}</p>
                            <p><strong>Emails:</strong> ${cat.count}</p>
                            <p><strong>Example:</strong> ${cat.example.substring(0, 100)}...</p>
                        </div>
                    `;
                }
                html += '</div>';
                
                document.getElementById('categoriesResult').innerHTML = html;
            } catch (error) {
                showResult('categoriesResult', `❌ Error loading categories: ${error.message}`, 'error');
            }
        }
        
        // Load categories on page load
        window.onload = function() {
            loadCategories();
        };
    </script>
</body>
</html>
"""

if __name__ == "__main__":
    print("🚀 Starting Email Classification & Auto-Reply System...")
    print("📧 Access the web interface at http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

