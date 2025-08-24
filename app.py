import streamlit as st
import boto3
import os
import qrcode
import io
from PIL import Image
from dotenv import load_dotenv
from datetime import datetime
import pyperclip

# Load environment variables
load_dotenv()

# AWS S3 Setup
s3 = boto3.client(
    's3',
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION")
)
BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")

# Page config with custom styling
st.set_page_config(
    page_title="Secure File Share", 
    page_icon="🔐", 
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border-radius: 15px;
        margin-bottom: 2rem;
        color: white;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
    }
    
    .feature-card {
        background: #f8f9ff;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    
    .upload-section {
        background: white;
        padding: 2rem;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        border: 1px solid #e1e5e9;
        margin: 2rem 0;
    }
    
    .success-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin: 2rem 0;
        color: white;
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.3);
    }
    
    .qr-container {
        display: flex;
        justify-content: center;
        align-items: center;
        padding: 1rem;
        background: white;
        border-radius: 10px;
        margin: 1rem 0;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    
    .link-container {
        background: rgba(255,255,255,0.1);
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    
    .copy-btn {
        background: #4CAF50;
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        cursor: pointer;
        transition: all 0.3s;
    }
    
    .copy-success {
        background: #d4edda;
        color: #155724;
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border: 1px solid #c3e6cb;
        margin: 0.5rem 0;
        text-align: center;
        animation: fadeIn 0.3s ease-in;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .warning-box {
        background: #fff3cd;
        color: #856404;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #ffeaa7;
        margin: 1rem 0;
        text-align: center;
    }
    
    .info-section {
        background: #f8f9fa;
        padding: 2rem;
        border-radius: 15px;
        margin: 2rem 0;
    }
    
    .step-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border-left: 3px solid #667eea;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="main-header">
    <h1>🔐 Secure File Share</h1>
    <p style="margin: 0; opacity: 0.9;">Upload, Share, Expire - Simple & Secure</p>
</div>
""", unsafe_allow_html=True)

# Feature highlights
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("""
    <div class="feature-card">
        <h4>🚀 Quick Upload</h4>
        <p>Drag & drop any file type</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <h4>🔗 Instant Links</h4>
        <p>Get shareable URLs instantly</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <h4>⏰ Auto-Expire</h4>
        <p>Links expire automatically</p>
    </div>
    """, unsafe_allow_html=True)

# Upload section
st.markdown('<div class="upload-section">', unsafe_allow_html=True)
st.markdown("### 📁 Upload Your File")

uploaded_file = st.file_uploader(
    "Choose a file", 
    type=None,
    help="Select any file you want to share securely"
)

col1, col2 = st.columns(2)
with col1:
    expiry_time = st.slider(
        "⏱️ Link expiry time (minutes)", 
        min_value=1, 
        max_value=120, 
        value=15,
        help="Set how long the download link should remain active"
    )

with col2:
    st.markdown("### Current Settings")
    st.info(f"⏱️ Expires in: **{expiry_time} minutes**")

st.markdown('</div>', unsafe_allow_html=True)

# Initialize session state
if 'file_uploaded' not in st.session_state:
    st.session_state.file_uploaded = False
if 'file_url' not in st.session_state:
    st.session_state.file_url = None
if 'file_name' not in st.session_state:
    st.session_state.file_name = None
if 'upload_time' not in st.session_state:
    st.session_state.upload_time = None
if 'file_size' not in st.session_state:
    st.session_state.file_size = None
if 'file_type' not in st.session_state:
    st.session_state.file_type = None

# File processing
if uploaded_file and not st.session_state.file_uploaded:
    with st.spinner('🔄 Uploading file to secure cloud storage...'):
        # Upload file to S3
        file_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uploaded_file.name}"
        s3.upload_fileobj(uploaded_file, BUCKET_NAME, file_name)
        
        # Generate pre-signed URL
        url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET_NAME, 'Key': file_name},
            ExpiresIn=expiry_time * 60
        )
        
        # Store in session state
        st.session_state.file_uploaded = True
        st.session_state.file_url = url
        st.session_state.file_name = uploaded_file.name
        st.session_state.upload_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        st.session_state.file_size = uploaded_file.size
        st.session_state.file_type = uploaded_file.type if uploaded_file.type else 'Unknown'

# Display results if file is uploaded
if st.session_state.file_uploaded and st.session_state.file_url:
    
    # Success section
    st.markdown("""
    <div class="success-card">
        <h3>✅ File Uploaded Successfully!</h3>
        <p>Your file is now securely stored and ready to share.</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Create two columns for link and QR code
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 🔗 Shareable Link")
        
        # Link display for manual copying
        st.markdown("**📋 Copy this link to share your file:**")
        st.markdown("*Click in the text area below, select all (Ctrl+A), then copy (Ctrl+C)*")
        
        # Display the link in a text area for easy selection
        st.text_area(
            "",
            st.session_state.file_url,
            height=80,
            key="share_link",
            label_visibility="collapsed",
            help="Click here, select all text (Ctrl+A), then copy (Ctrl+C)"
        )
        
        # File details
        st.markdown("#### 📋 File Details")
        file_details = f"""
        **Filename:** {st.session_state.file_name}  
        **Size:** {st.session_state.file_size:,} bytes  
        **Type:** {st.session_state.file_type}  
        **Uploaded:** {st.session_state.upload_time}
        """
        st.info("💡 **How to copy the link:** Click in the text area above → Select all (Ctrl+A) → Copy (Ctrl+C)", icon="ℹ️")
    
    with col2:
        st.markdown("### 📱 QR Code")
        
        # Generate smaller QR Code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=8,  # Reduced from default 10
            border=2,    # Reduced border
        )
        qr.add_data(st.session_state.file_url)
        qr.make(fit=True)
        
        # Create QR code image
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes for display
        buf = io.BytesIO()
        qr_img.save(buf, format='PNG')
        
        # Display QR code with fixed width
        st.image(
            buf.getvalue(), 
            caption="📱 Scan to download",
            width=200  # Fixed smaller width
        )
    
    # Expiry warning
    st.markdown(f"""
    <div class="warning-box">
        <strong>⚠️ Important:</strong> This link will expire in <strong>{expiry_time} minutes</strong>
        <br>After expiry, the file will no longer be accessible via this link.
    </div>
    """, unsafe_allow_html=True)

# Reset button to allow new upload
if st.session_state.file_uploaded:
    if st.button("🔄 Upload New File", type="secondary"):
        # Clear session state
        st.session_state.file_uploaded = False
        st.session_state.file_url = None
        st.session_state.file_name = None
        st.session_state.upload_time = None
        st.session_state.file_size = None
        st.session_state.file_type = None
        st.rerun()

# Information section
st.markdown("---")
st.markdown("""
<div class="info-section">
    <h3>ℹ️ How It Works</h3>
</div>
""", unsafe_allow_html=True)

steps = [
    ("1️⃣ **Upload**", "Your file is securely uploaded to AWS S3 cloud storage"),
    ("2️⃣ **Generate**", "A temporary pre-signed URL is created with your chosen expiry time"),
    ("3️⃣ **Share**", "Share the link or QR code with anyone - no login required"),
    ("4️⃣ **Auto-Expire**", "The link automatically becomes invalid after the set duration")
]

for step, description in steps:
    st.markdown(f"""
    <div class="step-card">
        <strong>{step}</strong><br>
        {description}
    </div>
    """, unsafe_allow_html=True)

# Security note
st.markdown("""
<div class="feature-card">
    <h4>🔒 Security Features</h4>
    <ul>
        <li><strong>Encrypted Storage:</strong> Files stored securely in AWS S3</li>
        <li><strong>Temporary Access:</strong> Links expire automatically</li>
        <li><strong>No Registration:</strong> Recipients don't need accounts</li>
        <li><strong>Unique URLs:</strong> Each upload gets a unique, unpredictable link</li>
    </ul>
</div>
""", unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 2rem 0;">
    <p>Made with ❤️ using Streamlit • Secure • Simple • Fast</p>
</div>
""", unsafe_allow_html=True)