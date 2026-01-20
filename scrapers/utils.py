import os
import smtplib
import requests
from datetime import datetime
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import ssl
import urllib3
import time
from urllib3.util import create_urllib3_context
import pypdf
import google.generativeai as genai

class CustomSSLAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        context = create_urllib3_context()
        # Allow legacy renegotiation and lower security level for old servers
        context.options |= 0x4  # OP_LEGACY_SERVER_CONNECT (value 4)
        context.set_ciphers('DEFAULT@SECLEVEL=1')
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        kwargs['ssl_context'] = context
        return super(CustomSSLAdapter, self).init_poolmanager(*args, **kwargs)

def get_session():
    session = requests.Session()
    # Reduce retries to fail fast
    retry = Retry(connect=1, backoff_factor=1, status_forcelist=[502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    secure_adapter = CustomSSLAdapter(max_retries=retry)
    
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    # Mount custom adapter specifically for NRLDC (or all if safe, but safer to be specific or use generally for failing ones)
    session.mount('https://nrldc.in', secure_adapter)
    
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })
    return session

def parse_date(date_str):
    """
    Parses a date string into a datetime object. Returns None if parsing fails.
    Supports DD/MM/YYYY, DD-MM-YYYY, YYYY-MM-DD, etc.
    """
    if not date_str or date_str == "N/A":
        return None
        
    formats = [
        "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", 
        "%d.%m.%Y", "%d %B %Y", "%d %b %Y"
    ]
    
    cleaned = date_str.strip()
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None

def clean_text(text):
    if text:
        return " ".join(text.split())
    return ""

def send_email(new_items, recipient_email):
    # Kept for backward compatibility or summary usage if needed
    smtp_host = os.environ.get('SMTP_HOST')
    smtp_port = os.environ.get('SMTP_PORT', 587)
    smtp_user = os.environ.get('SMTP_USER')
    smtp_pass = os.environ.get('SMTP_PASS')

    # Prepare content first
    subject = f"OctoFetch Alert: {len(new_items)} new items found"
    
    body = f"OctoFetch Run Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    body += "The following new items were found:\n\n"
    for item in new_items:
        body += f"Source: {item.get('Source', 'N/A')}\n"
        body += f"Date: {item.get('Date', 'N/A')}\n"
        body += f"Title: {item.get('Title', 'N/A')}\n"
        body += f"Link: {item.get('Link', 'N/A')}\n"
        body += "-" * 20 + "\n"

    if not all([smtp_host, smtp_user, smtp_pass]):
        print("Skipping email: SMTP configuration missing.")
        save_email_to_file(subject, body)
        return

    msg = MIMEMultipart()
    msg['From'] = smtp_user
    msg['To'] = recipient_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP(smtp_host, int(smtp_port), timeout=30)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, recipient_email, msg.as_string())
        server.quit()
        print(f"Email sent to {recipient_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")
        save_email_to_file(subject, body)

def send_single_email(item, recipient_email):
    smtp_host = os.environ.get('SMTP_HOST')
    smtp_port = os.environ.get('SMTP_PORT', 587)
    smtp_user = os.environ.get('SMTP_USER')
    smtp_pass = os.environ.get('SMTP_PASS')

    source = item.get('Source', 'Unknown Source')
    title = item.get('Title', 'New Item')
    # Truncate title for subject if too long
    safe_title = (title[:50] + '..') if len(title) > 50 else title
    
    subject = f"Alert: {source} - {safe_title}"
    
    
    
    # Load Template
    template_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates', 'email_alert.html')
    html_content = ""
    summary_dict = {
        "subject_line": "Regulatory Update",
        "context": "A new regulatory order has been issued.",
        "key_relaxations": ["No details available."],
        "applicable_entities": "N/A"
    }
    
    if os.path.exists(template_path):
        with open(template_path, 'r', encoding='utf-8') as f:
            template_str = f.read()
    else:
        template_str = None
    
    # Processing PDF
    if item.get('LocalPDF'):
         pdf_path = item.get('LocalPDF')
         
         # Generate Summary
         try:
             print(f"Generating summary for {safe_title}...")
             pdf_text = extract_text_from_pdf(pdf_path)
             
             if pdf_text and len(pdf_text.strip()) > 50:
                 print(f"Extracted {len(pdf_text)} characters from PDF")
                 # Get the structured analysis
                 raw_analysis = summarize_text(pdf_text)
                 
                 if raw_analysis:
                     summary_dict = parse_summary_text(raw_analysis)
                 else:
                     # Gemini API failed (quota exceeded or other error)
                     summary_dict["context"] = "Unable to generate AI summary (API quota may be exceeded). Please review the attached document."
                     summary_dict["key_relaxations"] = ["AI summary unavailable - please refer to the original document"]
                     print("Gemini API returned None - using fallback message")
             else:
                 summary_dict["context"] = "Unable to extract text from PDF. Please review the attached document directly."
                 summary_dict["key_relaxations"] = ["PDF text extraction failed"]
                 print(f"PDF text extraction yielded insufficient content: {len(pdf_text) if pdf_text else 0} chars")
                 
         except Exception as e:
             print(f"Failed to generate summary: {e}")
             summary_dict["context"] = f"Error generating summary: {e}"

    if template_str:
        # Build bullet list HTML
        relaxations = summary_dict.get('key_relaxations', ['No details available.'])
        if isinstance(relaxations, list):
            bullet_html = ''.join([f'<li>{item}</li>' for item in relaxations])
        else:
            bullet_html = f'<li>{relaxations}</li>'
        
        # Simple replacement
        html_content = template_str.replace('{SOURCE}', source)\
                                   .replace('{TITLE}', title)\
                                   .replace('{DATE}', str(item.get('Date', 'N/A')))\
                                   .replace('{LINK}', item.get('Link') or '#')\
                                   .replace('{TIMESTAMP}', datetime.now().strftime('%Y-%m-%d %H:%M'))\
                                   .replace('{VAL_CONTEXT}', summary_dict['context'])\
                                   .replace('{VAL_RELAXATIONS}', bullet_html)\
                                   .replace('{VAL_ENTITIES}', summary_dict['applicable_entities'])
    else:
        # Fallback to plain text if template missing
        html_content = f"<h1>{source}: {title}</h1><p>Link: <a href='{item.get('Link')}'>Download</a></p><pre>{summary_dict['context']}</pre>"
    
    if not all([smtp_host, smtp_user, smtp_pass]):
        print(f"Skipping email for {source}: SMTP configuration missing.")
        # Save HTML for debug
        save_email_to_file(subject, html_content, is_html=True)
        return

    msg = MIMEMultipart('alternative')
    msg['From'] = smtp_user
    msg['To'] = recipient_email
    msg['Subject'] = subject
    
    # Attach plain text version
    relaxations_text = '\n'.join([f'• {r}' for r in summary_dict.get('key_relaxations', ['No details available.'])])
    text_content = f"New item from {source}: {title}\nLink: {item.get('Link')}\n\n" \
                   f"Context: {summary_dict['context']}\n\n" \
                   f"Key Relaxations:\n{relaxations_text}\n\n" \
                   f"Applicable to: {summary_dict['applicable_entities']}"
    text_part = MIMEText(text_content, 'plain')
    msg.attach(text_part)
    
    # Attach HTML version
    html_part = MIMEText(html_content, 'html')
    msg.attach(html_part)

    try:
        server = smtplib.SMTP(smtp_host, int(smtp_port), timeout=30)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, recipient_email, msg.as_string())
        server.quit()
        print(f"Individual HTML email sent to {recipient_email} for item: {safe_title}")
    except Exception as e:
        print(f"Failed to send email for {safe_title}: {e}")
        save_email_to_file(subject, html_content, is_html=True)

def summarize_text(text):
    """
    Summarizes text using Gemini API with JSON output.
    """
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        return None

    if not text:
        return None

    try:
        genai.configure(api_key=api_key)
        model_name = 'gemini-2.0-flash'
        
        # Configure model to output JSON
        generation_config = {"response_mime_type": "application/json"}
        model = genai.GenerativeModel(model_name, generation_config=generation_config)
        
        prompt = f"""
Analyze the following legal/government notice or regulatory order and provide a concise email summary in JSON format.
The JSON object must have exactly these keys: "subject_line", "context", "key_relaxations", "applicable_entities".

1. "subject_line": A short, clear subject line for the email (max 10 words).
2. "context": One sentence explaining why this order was issued (e.g., "In response to COVID-19 lockdown...").
3. "key_relaxations": An array of 3-5 bullet points summarizing the main provisions. Each bullet should be concise (one line). Focus on:
   - LPSC/Late Payment Surcharge changes
   - Moratorium on loans/payments
   - Extended deadlines (tariff petitions, license fees, REC validity)
   - Consumer relief (billing, payment extensions, no disconnections)
   - Digital payment incentives
4. "applicable_entities": Who these relaxations apply to (e.g., "GENCOs, TRANSCOs, DISCOMs, and consumers").

Be concise. Use clear, professional language suitable for an email.

Text to analyze:
{text[:12000]}
"""
        
        # Added timeout via request_options (supported in newer google-generativeai)
        # If this fails, we catch the exception.
        response = model.generate_content(prompt, request_options={'timeout': 60})
        return response.text
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return None

def parse_summary_text(text):
    """
    Parses the JSON text from LLM into a dictionary.
    """
    import json
    
    defaults = {
        "subject_line": "Regulatory Update",
        "context": "A new regulatory order has been issued.",
        "key_relaxations": ["No details available."],
        "applicable_entities": "N/A"
    }

    if not text:
        return defaults

    try:
        # Clean up potential markdown formatting if the model adds it despite JSON mode
        clean_text = text.replace('```json', '').replace('```', '').strip()
        data = json.loads(clean_text)
        
        # Merge with defaults to ensure all keys exist
        return {**defaults, **data}
    except json.JSONDecodeError as e:
        print(f"JSON Parse Error: {e}")
        # Fallback: treat the whole text as summary
        defaults["summary"] = text[:500]
        return defaults

def save_email_to_file(subject, content, is_html=False):
    """
    Saves the email content to a file as a fallback.
    """
    try:
        # Save in the data directory if possible, else current dir
        data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
            
        ext = ".html" if is_html else ".txt"
        filename = os.path.join(data_dir, f'latest_email_alert{ext}')
        
        with open(filename, 'w', encoding='utf-8') as f:
            if not is_html:
                f.write(f"Subject: {subject}\n")
                f.write("-" * 50 + "\n")
            f.write(content)
            
        print(f"Alert saved to file: {filename}")
    except Exception as e:
        print(f"Failed to save email to file: {e}")

def extract_text_from_pdf(pdf_path):
    """
    Extracts text from a local PDF file.
    """
    try:
        text = ""
        with open(pdf_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            # Limit to first few pages to avoid huge texts
            for page in reader.pages[:5]:
                text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        print(f"Error extracting text from PDF {pdf_path}: {e}")
        return ""

def download_pdf(session, url, save_dir, filename_prefix="Doc"):
    """
    Downloads a PDF file from the given URL.
    """
    if not url or url == "N/A":
        return None
        
    try:
        # Create directory if not exists
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            
        # Clean up filename
        # Extract extension or default to .pdf
        if url.lower().endswith('.pdf'):
            ext = ".pdf"
        else:
            # Try to guess or default
            ext = ".pdf"
            
        # Create a safe filename from prefix
        safe_prefix = "".join([c for c in filename_prefix if c.isalnum() or c in (' ', '-', '_')]).strip()
        filename = f"{safe_prefix}{ext}"
        filepath = os.path.join(save_dir, filename)
        
        # Check if already exists to avoid overwriting or redownloading
        if os.path.exists(filepath):
            # Maybe append timestamp or counter? For now, skip if exists is safer?
            # Or overwrite. Let's overwrite to ensure latest version if it's an update.
            pass

        print(f"Downloading PDF: {url}")
        response = session.get(url, stream=True, verify=False, timeout=30)
        response.raise_for_status()
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                
        print(f"Saved PDF to: {filepath}")
        return filepath

    except Exception as e:
        print(f"Failed to download PDF {url}: {e}")
        return None
