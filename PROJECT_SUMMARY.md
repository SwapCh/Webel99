# Project Summary: Email Classification & Auto-Reply System

## What I Built

I created a complete **Machine Learning-powered Email Management System** that:
1. **Fetches emails** from Gmail (last 6 emails)
2. **Trains an ML model** to classify emails into categories
3. **Automatically classifies** new incoming emails
4. **Generates auto-replies** based on learned patterns from previous emails
5. **Flags new email types** for operator review when they don't match existing categories
6. **Provides a beautiful web interface** for easy management

## Technologies & Libraries Used

### Backend
- **Flask** (v3.0.0) - Web framework for the API and frontend
- **scikit-learn** (v1.3.2) - Machine learning library
  - `TfidfVectorizer` - Converts email text to numerical features
  - `KMeans` - Clustering algorithm to group similar emails
  - `NearestCentroid` - Classifier for fast email categorization
  - `cosine_similarity` - Measures similarity between emails
- **pandas** (v2.1.3) - Data manipulation and Excel handling
- **openpyxl** (v3.1.2) - Excel file reading/writing
- **joblib** (v1.3.2) - Model serialization (save/load trained models)
- **imap-tools** (v1.4.0) - Gmail IMAP email fetching
- **smtplib** (built-in) - Sending emails via SMTP
- **email** (built-in) - Email parsing and .eml file handling

### Frontend
- **HTML5** - Structure
- **CSS3** - Modern styling with gradients, animations, responsive design
- **Vanilla JavaScript** - API calls and dynamic UI updates

### Data Storage
- **JSON files** - Categories and reply patterns
- **Pickle files** (.pkl) - Trained ML models
- **Excel files** (.xlsx) - Email database
- **.eml files** - Raw email files

## How It Works

### 1. Email Fetching (`email_fetcher.py`)
```
Gmail IMAP → Fetch Last 6 Emails → Save as .eml files → Update Database.xlsx
```
- Connects to Gmail using IMAP
- Retrieves the 6 most recent emails
- Saves each email as a `.eml` file in the `emails/` directory
- Updates the Excel database with email metadata

### 2. Model Training
```
Read .eml files + Excel → Clean Text → TF-IDF Vectorization → K-Means Clustering → Save Model
```
- Reads all emails from `.eml` files and Excel database
- Cleans and normalizes text (removes URLs, special chars, etc.)
- Converts emails to numerical vectors using TF-IDF
- Groups similar emails into clusters using K-Means
- Automatically determines optimal number of categories (2-6)
- Learns reply patterns from existing email-reply pairs
- Saves trained model and vectorizer for future use

### 3. Email Classification
```
New Email → Clean → Vectorize → Find Nearest Category → Calculate Similarity → Classify
```
- Takes email text as input
- Cleans and vectorizes using the trained vectorizer
- Finds the nearest category using Nearest Centroid classifier
- Calculates similarity score
- If similarity < 35% → Classifies as "NEW TYPE" (requires operator review)
- Otherwise → Assigns to the matched category

### 4. Auto-Reply Generation
```
Classify Email → Find Category → Lookup Reply Patterns → Generate Reply → Send Email
```
- Classifies the incoming email
- Looks up learned reply patterns for that category
- Uses the most common reply template from that category
- Generates a contextually appropriate response
- Sends the reply via SMTP
- For "NEW TYPE" emails, sends a generic response and flags for review

## File Structure

```
webel99/
├── main.py                    # Main Flask application (all functionality)
├── email_fetcher.py           # Email fetching script
├── requirements.txt           # Python dependencies
├── README.md                  # Detailed documentation
├── PROJECT_SUMMARY.md         # This file
│
├── emails/                    # Directory for .eml files (auto-created)
│   ├── email_1_12345.eml
│   ├── email_2_12346.eml
│   └── ...
│
├── Database.xlsx              # Email database (auto-updated)
├── email_model.pkl           # Trained ML model (created after training)
├── vectorizer.pkl            # TF-IDF vectorizer (created after training)
├── categories.json            # Category definitions (created after training)
└── reply_patterns.json       # Learned reply patterns (created after training)
```

## How to Run

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Start the Application
```bash
python main.py
```

### Step 3: Access Web Interface
Open your browser and navigate to:
```
http://localhost:5000
```

### Step 4: Use the System

1. **Fetch Emails**
   - Click "Fetch Emails" button
   - System downloads last 6 emails from Gmail
   - Emails saved as `.eml` files in `emails/` directory

2. **Train Model**
   - Click "Train Model" button
   - System reads all `.eml` files and Excel database
   - Trains ML model and creates categories
   - Shows number of categories created

3. **Classify Email**
   - Paste email text in the textarea
   - Click "Classify Email"
   - See category assignment and similarity score
   - "NEW TYPE" emails are flagged for review

4. **Auto-Reply**
   - Enter recipient email (optional)
   - Paste email content
   - Click "Generate & Send Reply"
   - System classifies, generates reply, and sends email

5. **View Categories**
   - Categories are automatically displayed
   - Shows category ID, name, email count, and examples

## Key Features

✅ **Automatic Category Detection** - No manual category definition needed
✅ **Learning from History** - Learns reply patterns from previous emails
✅ **New Type Detection** - Identifies emails that don't fit existing categories
✅ **Beautiful UI** - Modern, responsive web interface
✅ **Real-time Processing** - Fast classification and reply generation
✅ **Email Integration** - Direct Gmail fetching and SMTP sending

## Configuration

**Email Settings** (in `email_fetcher.py` and `main.py`):
- Email: `testingforwebel@gmail.com`
- IMAP Server: `imap.gmail.com`
- SMTP Server: `smtp.gmail.com`
- SMTP Port: `587`

**ML Settings** (in `main.py`):
- `SIM_THRESHOLD = 0.35` - Similarity threshold for "NEW TYPE" detection
- `NUM_EMAILS = 6` - Number of emails to fetch

## What Makes It Special

1. **Intelligent Learning**: The system learns from your actual email-reply patterns, not just generic templates
2. **Adaptive Categories**: Automatically creates categories based on email content
3. **New Type Handling**: Smart detection of emails that need human attention
4. **Seamless Integration**: Works directly with Gmail via IMAP/SMTP
5. **User-Friendly**: Beautiful web interface makes it easy to use

## Future Enhancements (Optional)

- Add email monitoring scheduler (check for new emails periodically)
- Store "NEW TYPE" emails in a database for operator review
- Add category editing/merging functionality
- Implement reply template editing
- Add email threading support
- Export classification reports

## Summary

I built a complete **end-to-end email management system** that uses **machine learning** to automatically classify emails and generate intelligent replies. The system learns from your email history, creates categories automatically, and handles new email types gracefully. Everything is accessible through a **modern web interface** that makes email management simple and efficient.

**The entire system is ready to use** - just install dependencies, run `python main.py`, and start managing your emails intelligently!

