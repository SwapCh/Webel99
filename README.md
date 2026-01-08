# Email Classification & Auto-Reply System

A machine learning-powered email management system that automatically classifies emails and generates intelligent auto-replies based on learned patterns.

## Features

- 📥 **Email Fetching**: Automatically fetches the last 6 emails from Gmail
- 🤖 **ML Classification**: Trains a model to categorize emails into different types
- ✉️ **Auto-Reply**: Generates and sends replies based on learned patterns
- 🆕 **New Type Detection**: Identifies new email types requiring operator review
- 🎨 **Modern Web Interface**: Beautiful HTML/CSS frontend for easy management

## Installation

1. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure Email Settings:**
   - The IMAP/SMTP credentials are already configured in `email_fetcher.py` and `main.py`
   - Email: `testingforwebel@gmail.com`
   - Make sure you have an app-specific password if 2FA is enabled

## How to Run

1. **Start the Flask application:**
```bash
python main.py
```

2. **Access the web interface:**
   - Open your browser and go to: `http://localhost:5000`

3. **Workflow:**
   - **Step 1**: Click "Fetch Emails" to download the last 6 emails from Gmail
   - **Step 2**: Click "Train Model" to train the ML classification model
   - **Step 3**: Use "Classify Email" to classify new emails
   - **Step 4**: Use "Auto-Reply" to generate and send automated replies

## How It Works

### 1. Email Fetching (`email_fetcher.py`)
- Connects to Gmail via IMAP
- Fetches the last 6 emails
- Saves them as `.eml` files in the `emails/` directory
- Updates the `Database.xlsx` file with email metadata

### 2. Model Training
- Reads `.eml` files and Excel database
- Uses TF-IDF vectorization to convert emails to numerical features
- Applies K-Means clustering to group similar emails
- Automatically determines optimal number of categories
- Learns reply patterns from existing email-reply pairs

### 3. Email Classification
- Uses Nearest Centroid classifier for fast prediction
- Calculates similarity scores to detect "NEW TYPE" emails
- Threshold: 35% similarity (configurable)

### 4. Auto-Reply Generation
- Analyzes previous replies in the same category
- Generates contextually appropriate responses
- Sends emails via SMTP
- "NEW TYPE" emails get a generic response and are flagged for operator review

## File Structure

```
webel99/
├── main.py                 # Main Flask application
├── email_fetcher.py        # Email fetching script
├── requirements.txt        # Python dependencies
├── emails/                 # Directory for .eml files (created automatically)
├── Database.xlsx          # Email database
├── email_model.pkl        # Trained ML model (created after training)
├── vectorizer.pkl         # TF-IDF vectorizer (created after training)
├── categories.json         # Category definitions (created after training)
└── reply_patterns.json     # Learned reply patterns (created after training)
```

## Technologies Used

- **Backend**: Flask (Python web framework)
- **ML Library**: scikit-learn (K-Means clustering, TF-IDF vectorization)
- **Email**: imap-tools (IMAP), smtplib (SMTP)
- **Data Processing**: pandas, openpyxl
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)

## API Endpoints

- `GET /` - Web interface
- `POST /api/fetch-emails` - Fetch latest emails from Gmail
- `POST /api/train` - Train the ML model
- `POST /api/classify` - Classify email text
- `POST /api/auto-reply` - Generate and send auto-reply
- `GET /api/categories` - Get all categories
- `GET /api/new-type-emails` - Get emails requiring review

## Configuration

Key settings in `main.py`:
- `SIM_THRESHOLD = 0.35` - Similarity threshold for "NEW TYPE" detection
- `NUM_EMAILS = 6` - Number of emails to fetch (in `email_fetcher.py`)

## Notes

- The system learns from existing email-reply pairs in the database
- New email types are automatically detected and flagged for review
- Categories are automatically determined based on email content
- The model improves as more emails are added to the training data

## Troubleshooting

- **"Model not trained"**: Click "Train Model" first
- **Email sending fails**: Check SMTP credentials and firewall settings
- **No emails fetched**: Verify IMAP credentials in `email_fetcher.py`
- **Low classification accuracy**: Train with more diverse emails

