# main.py

# __import__('pysqlite3')
# import sys
# sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')

import streamlit as st
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from english_app import run_english_app
from tamil_app import run_tamil_app
import os
from dotenv import load_dotenv

load_dotenv()

# --- Global Constants ---
PERSIST_DIRECTORY = "chroma_db_multimodal"

# --- Page Configuration ---
st.set_page_config(
    page_title="SAHELI AI ActiQuity",
    page_icon="🩺",
    layout="centered"
)

# --- Caching for RAG Components ---
@st.cache_resource
def load_rag_components():
    """Loads and caches the embedding model and the vector store.
    This function is called only once at the start of the app.
    """
    try:
        # Use local model path instead of downloading from HuggingFace
        #local_model_path = "laptop-excel/models/biobert_git"
        import os
        SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
        local_model_path = os.path.join(SCRIPT_DIR, "models", "biobert_git")
        print(f"Using model from: {local_model_path}")

        
        # Check if local model exists
        if not os.path.exists(local_model_path):
            st.error(f"Local model not found at: {local_model_path}")
            st.info("Please ensure the BioBERT model is downloaded to the specified path.")
            return None, None
        
        model_kwargs = {'device': 'cpu',
        'trust_remote_code': True,
        'use_safetensors': True
        }

        encode_kwargs = {'normalize_embeddings': False}
        
        hf_embedder = HuggingFaceEmbeddings(
            model_name=local_model_path,  # Use local path
            model_kwargs=model_kwargs,
            encode_kwargs=encode_kwargs
        )
        
        # Check if ChromaDB directory exists
        if not os.path.exists(PERSIST_DIRECTORY):
            st.error(f"ChromaDB directory not found at: {PERSIST_DIRECTORY}")
            st.info("Please ensure the 'chroma_db_multimodal' folder exists with your vector database.")
            return None, None
        
        vector_store = Chroma(
            persist_directory=PERSIST_DIRECTORY,
            embedding_function=hf_embedder,
            collection_name="multimodal_rag"
        )
        
        return vector_store, hf_embedder
        
    except Exception as e:
        st.error(f"Fatal Error: Could not load RAG components. Error: {e}")
        st.info("Troubleshooting steps:\n"
                "1. Verify BioBERT model exists at the local path\n"
                "2. Verify 'chroma_db_multimodal' folder exists\n"
                "3. Check if all required model files are present")
        return None, None
# @st.cache_resource
# def load_rag_components():
#     """Loads and caches the embedding model and the vector store.
#     This function is called only once at the start of the app.
#     """
#     try:
#         model_name = 'pritamdeka/BioBERT-mnli-snli-scinli-scitail-mednli-stsb'
#         model_kwargs = {'device': 'cpu'}
#         encode_kwargs = {'normalize_embeddings': False}
#         hf_embedder = HuggingFaceEmbeddings(
#             model_name=model_name,
#             model_kwargs=model_kwargs,
#             encode_kwargs=encode_kwargs
#         )
#         vector_store = Chroma(
#             persist_directory=PERSIST_DIRECTORY,
#             embedding_function=hf_embedder,
#             collection_name="multimodal_rag"
#         )
#         return vector_store, hf_embedder
#     except Exception as e:
#         st.error(f"Fatal Error: Could not load RAG components. Please ensure the '{PERSIST_DIRECTORY}' folder with ChromaDB data exists. Error: {e}")
#         return None, None

# --- Main App Router ---
# Inject custom CSS for colorful buttons
st.markdown("""
<style>
    /* Target all buttons, including form submit buttons */
    .stButton > button, .stFormSubmitButton button {
        color: white;
        background: linear-gradient(90deg, #6a11cb, #2575fc);
        border: none;
        padding: 10px 24px;
        text-align: center;
        text-decoration: none;
        display: inline-block;
        font-size: 16px;
        margin: 4px 2px;
        cursor: pointer;
        border-radius: 12px;
        box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2);
        transition: 0.3s;
    }
    
    /* Apply hover effect to both regular and form submit buttons */
    .stButton > button:hover, .stFormSubmitButton button:hover {
        opacity: 0.6;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# Get bearer token from Streamlit secrets
bearer_token = st.secrets.get("BEARER_TOKEN")
# bearer_token = os.getenv("BEARER_TOKEN")

# Initialize session state for language selection
if 'language' not in st.session_state:
    st.session_state.language = None

# Show language selection screen if no language is chosen
if st.session_state.language is None:
    st.title("Welcome / வணக்கம்")
    st.header("Please Select Your Language / உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("English"):
            st.session_state.language = 'en'
            st.session_state.step = 'initial_info'
            st.session_state.patient_data = {}
            st.session_state.messages = []
            st.session_state.audio_player = None
            st.rerun()
    with col2:
        if st.button("தமிழ் (Tamil)"):
            st.session_state.language = 'ta'
            st.session_state.step = 'initial_info'
            st.session_state.patient_data = {}
            st.session_state.messages = []
            st.session_state.audio_player = None
            st.rerun()
else:
    # Load RAG components once and pass them to the app
    vector_store, hf_embedder = load_rag_components()
    
    # Run the selected app logic
    if not bearer_token:
        st.error("BEARER_TOKEN not found in Streamlit secrets. Please configure it for deployment.")
    elif vector_store is None:
        st.error("Application cannot start because the AI components failed to load.")
    else:
        if st.session_state.language == 'en':
            run_english_app(bearer_token, vector_store, hf_embedder)
        elif st.session_state.language == 'ta':
            run_tamil_app(bearer_token, vector_store, hf_embedder)


# --- Footer ---
st.markdown("---")
st.write("Powered by OLA Krutrim")
