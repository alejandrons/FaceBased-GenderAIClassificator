import streamlit as st
import requests
import time
from PIL import Image
import io
import base64

# Configure page
st.set_page_config(
    page_title="Gender Detection AI",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# API Gateway URL
API_BASE_URL = "http://api-gateway:8000"

def main():
    # Header with branding
    st.markdown("""
    <div style='text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                border-radius: 10px; margin-bottom: 30px; color: white;'>
        <h1 style='margin: 0; font-size: 2.5em; font-weight: bold;'>🤖 Gender Detection AI</h1>
        <p style='margin: 10px 0 0 0; font-size: 1.1em; opacity: 0.9;'>Powered by Advanced CNN Technology</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Initialize session state
    if 'task_id' not in st.session_state:
        st.session_state.task_id = None
    if 'processing' not in st.session_state:
        st.session_state.processing = False
    if 'result' not in st.session_state:
        st.session_state.result = None
    
    # File uploader
    st.markdown("### 📤 Upload Image")
    st.markdown("Upload a clear face image for gender classification")
    
    uploaded_file = st.file_uploader(
        "Choose an image file",
        type=['jpg', 'jpeg', 'png', 'bmp'],
        help="Supported formats: JPG, JPEG, PNG, BMP"
    )
    
    # Display uploaded image
    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption="Uploaded Image", use_column_width=True)
        
        # Predict button
        if st.button("🔮 Predict Gender", type="primary", disabled=st.session_state.processing):
            predict_gender(uploaded_file)
    
    # Processing state
    if st.session_state.processing:
        st.markdown("### ⏳ Processing...")
        st.info("Your image is being analyzed. Please wait...")
        
        # Check status
        if st.session_state.task_id:
            check_prediction_status()
    
    # Display results
    if st.session_state.result:
        display_results()
    
    # Reset button
    if st.session_state.result and st.button("🔄 Try Another Image"):
        reset_session()
    
    # Footer with branding
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; padding: 15px; color: #666; font-size: 0.9em;'>
        <p>🚀 Powered by Gemini AI | Built with ❤️ using Streamlit & FastAPI</p>
    </div>
    """, unsafe_allow_html=True)

def predict_gender(uploaded_file):
    """Upload image and start prediction task."""
    try:
        # Reset state
        st.session_state.processing = True
        st.session_state.result = None
        
        # Prepare file for upload
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        
        # Upload to API Gateway
        response = requests.post(f"{API_BASE_URL}/predict", files=files, timeout=30)
        response.raise_for_status()
        
        # Get task ID
        data = response.json()
        st.session_state.task_id = data["task_id"]
        
        st.success("Image uploaded successfully! Processing started...")
        st.rerun()
        
    except requests.exceptions.RequestException as e:
        st.session_state.processing = False
        st.error(f"Failed to upload image: {str(e)}")
    except Exception as e:
        st.session_state.processing = False
        st.error(f"An error occurred: {str(e)}")

def check_prediction_status():
    """Check prediction status and update UI."""
    try:
        if not st.session_state.task_id:
            return
        
        # Get status from API
        response = requests.get(f"{API_BASE_URL}/status/{st.session_state.task_id}", timeout=10)
        response.raise_for_status()
        
        data = response.json()
        status = data["status"]
        
        if status == "COMPLETED":
            st.session_state.processing = False
            st.session_state.result = data["result"]
            st.rerun()
        elif status == "FAILED":
            st.session_state.processing = False
            st.error(f"Processing failed: {data.get('message', 'Unknown error')}")
        elif status == "PROCESSING":
            # Still processing, show progress
            progress_placeholder = st.empty()
            with progress_placeholder.container():
                st.info("Analyzing facial features...")
                time.sleep(2)  # Poll every 2 seconds
        else:
            # Still pending
            time.sleep(1)  # Poll every 1 second
            
    except requests.exceptions.RequestException as e:
        st.session_state.processing = False
        st.error(f"Failed to check status: {str(e)}")
    except Exception as e:
        st.session_state.processing = False
        st.error(f"An error occurred: {str(e)}")

def display_results():
    """Display prediction results."""
    if not st.session_state.result:
        return
    
    result = st.session_state.result
    
    st.markdown("### 🎯 Prediction Results")
    
    # Create columns for result display
    col1, col2 = st.columns([1, 1])
    
    with col1:
        # Predicted gender
        predicted_gender = result.get("predicted_gender", "Unknown")
        confidence = result.get("confidence", 0.0)
        
        st.markdown(f"""
        <div style='text-align: center; padding: 20px; background: #f0f2f6; border-radius: 10px;'>
            <h3 style='margin: 0; color: #333;'>Predicted Gender</h3>
            <h2 style='margin: 10px 0; color: #667eea; font-size: 2em;'>{predicted_gender}</h2>
            <p style='margin: 0; color: #666;'>Confidence: {confidence:.1%}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        # Probabilities
        probabilities = result.get("probabilities", {})
        if probabilities:
            st.markdown("**Probabilities:**")
            
            female_prob = probabilities.get("female", 0.0)
            male_prob = probabilities.get("male", 0.0)
            
            # Progress bars
            st.markdown(f"👩 Female: {female_prob:.1%}")
            st.progress(female_prob)
            
            st.markdown(f"👨 Male: {male_prob:.1%}")
            st.progress(male_prob)
    
    # Additional info
    with st.expander("📊 Detailed Information"):
        st.json(result)

def reset_session():
    """Reset session state for new prediction."""
    st.session_state.task_id = None
    st.session_state.processing = False
    st.session_state.result = None
    st.rerun()

def check_api_health():
    """Check if API Gateway is available."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False

# Health check warning
if not check_api_health():
    st.warning("⚠️ API Gateway is not available. Please ensure all services are running.")
    st.info("Run `docker-compose up -d` to start all services.")

if __name__ == "__main__":
    main()