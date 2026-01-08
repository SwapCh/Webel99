import pandas as pd
from imap_tools import MailBox, AND
from datetime import datetime
from email.utils import parseaddr
import os
from email.message import EmailMessage

# --------- CONFIGURATION ----------
EMAIL = "testingforwebel@gmail.com"
PASSWORD = "wobyqjnhivhretat"
IMAP_SERVER = "imap.gmail.com"
EXCEL_FILE = "Database.xlsx"
EML_DIR = "emails"  # Directory to save .eml files
NUM_EMAILS = 6  # Fetch last 6 emails
# ----------------------------------


def normalize_email(addr):
    name, email = parseaddr(addr or "")
    return (email or addr or "").lower().strip()


def fetch_last_emails_as_eml():
    """Fetch last N emails and save as .eml files"""
    
    # Create emails directory if it doesn't exist
    if not os.path.exists(EML_DIR):
        os.makedirs(EML_DIR)
        print(f"📁 Created directory: {EML_DIR}")
    
    print("📬 Connecting to Gmail...")
    
    with MailBox(IMAP_SERVER).login(EMAIL, PASSWORD) as mailbox:
        mailbox.folder.set("INBOX")
        
        # Fetch all emails and sort by date (newest first)
        mails = list(mailbox.fetch(AND(all=True), bulk=True))
        mails.sort(key=lambda x: x.date or datetime.min, reverse=True)
        
        # Take only last N emails
        mails = mails[:NUM_EMAILS]
    
    print(f"📨 Fetching last {len(mails)} emails...")
    
    rows = []
    
    for idx, m in enumerate(mails):
        # Save as .eml file
        safe_uid = str(m.uid).replace('/', '_').replace('\\', '_')
        eml_filename = os.path.join(EML_DIR, f"email_{idx+1}_{safe_uid}.eml")
        
        # Create EmailMessage object
        msg = EmailMessage()
        msg['From'] = m.from_ or ""
        msg['To'] = getattr(m, 'to', '') or ""
        msg['Subject'] = m.subject or ""
        if m.date:
            try:
                msg['Date'] = m.date.strftime('%a, %d %b %Y %H:%M:%S %z')
            except:
                msg['Date'] = m.date.strftime('%a, %d %b %Y %H:%M:%S')
        
        # Set body content
        if m.text:
            msg.set_content(m.text)
        elif m.html:
            msg.set_content(m.html, subtype='html')
        else:
            msg.set_content("")
        
        # Save as .eml file
        try:
            with open(eml_filename, 'wb') as f:
                f.write(msg.as_bytes())
        except Exception as e:
            print(f"Warning: Could not save {eml_filename}: {e}")
            # Try saving as text if binary fails
            try:
                with open(eml_filename, 'w', encoding='utf-8') as f:
                    f.write(f"From: {m.from_ or ''}\n")
                    f.write(f"To: {getattr(m, 'to', '') or ''}\n")
                    f.write(f"Subject: {m.subject or ''}\n")
                    if m.date:
                        f.write(f"Date: {m.date}\n")
                    f.write(f"\n{m.text or m.html or ''}")
            except Exception as e2:
                print(f"Error saving {eml_filename}: {e2}")
        
        sender = normalize_email(m.from_)
        date = m.date or datetime.min
        date_str = date.strftime("%Y-%m-%d")
        time_str = date.strftime("%H:%M:%S")
        
        body = (m.text or m.html or "").strip()
        
        rows.append({
            "from": sender,
            "date": date_str,
            "time": time_str,
            "content": body,
            "subject": m.subject or "",
            "eml_file": eml_filename,
            "reply_date": "",
            "reply_time": "",
            "reply_content": ""
        })
        
        print(f"✅ Saved: {eml_filename}")
    
    # Update Excel database
    df_new = pd.DataFrame(rows)
    
    if os.path.exists(EXCEL_FILE):
        df_old = pd.read_excel(EXCEL_FILE, engine="openpyxl")
        df_final = pd.concat([df_old, df_new], ignore_index=True)
        
        df_final.drop_duplicates(
            subset=["from", "date", "time", "content"],
            keep="first",
            inplace=True
        )
        
        df_final.to_excel(EXCEL_FILE, index=False)
        print(f"✅ Updated {EXCEL_FILE} | Total rows: {len(df_final)}")
    else:
        df_new.to_excel(EXCEL_FILE, index=False)
        print(f"🆕 Created {EXCEL_FILE} with {len(df_new)} rows")
    
    return len(mails)


def fetch_gmail_to_excel():
    """Original function for backward compatibility"""
    fetch_last_emails_as_eml()


if __name__ == "__main__":
    fetch_last_emails_as_eml()
