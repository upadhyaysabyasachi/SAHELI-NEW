# main.py

# __import__('pysqlite3')
# import sys
# sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')

import streamlit as st
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from english_app import run_english_app
from tamil_app import run_tamil_app
from diabetes_app_en import run_diabetes_app_en
from diabetes_app_ta import run_diabetes_app_ta
import os
from dotenv import load_dotenv

load_dotenv()

# --- Global Constants ---
PERSIST_DIRECTORY = "chroma_db_multimodal"
PERSIST_DIRECTORY_ANEMIA = "chroma_db_multimodal"
PERSIST_DIRECTORY_DIABETES = "chroma_db_diabetes"

# --- Page Configuration ---
st.set_page_config(
    page_title="SAHELI AI ActiQuity",
    page_icon="🩺",
    layout="centered"
)

# --- Custom CSS ---
st.markdown("""
<style>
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
    
    .stButton > button:hover, .stFormSubmitButton button:hover {
        opacity: 0.6;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# --- Caching for RAG Components ---
@st.cache_resource
def load_rag_components(condition="anemia"):
    """Loads and caches the embedding model and the vector store.
    This function is called only once at the start of the app.
    """
    try:
        # Use local model path instead of downloading from HuggingFace
        #local_model_path = "laptop-excel/models/biobert_git"
        
        SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
        local_model_path = os.path.join(SCRIPT_DIR, "models", "biobert_git")
        print(f"Using model from: {local_model_path}")

        
        # Check if local model exists
        if not os.path.exists(local_model_path):
            st.error(f"Local model not found at: {local_model_path}")
            st.info("Please ensure the BioBERT model is downloaded to the specified path.")
            return None, None
        
        model_kwargs = {'device': 'cpu'}

        encode_kwargs = {'normalize_embeddings': False}
        
        hf_embedder = HuggingFaceEmbeddings(
            model_name=local_model_path,  # Use local path
            model_kwargs=model_kwargs,
            encode_kwargs=encode_kwargs
        )
        
        # Select appropriate database
        persist_dir = PERSIST_DIRECTORY_ANEMIA if condition == "anemia" else PERSIST_DIRECTORY_DIABETES
        collection_name = "multimodal_rag" if condition == "anemia" else "diabetes_rag"
        # Check if ChromaDB directory exists
        if not os.path.exists(PERSIST_DIRECTORY):
            st.error(f"ChromaDB directory not found at: {PERSIST_DIRECTORY}")
            st.info("Please ensure the 'chroma_db_multimodal' folder exists with your vector database.")
            return None, None
        
        vector_store = Chroma(
            persist_directory=persist_dir,
            embedding_function=hf_embedder,
            collection_name="multimodal_rag"
        )
        
        return vector_store, hf_embedder
        
    except Exception as e:
        st.error(f"Fatal Error: Could not load RAG components. Error: {e}")
        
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



# Get bearer token from Streamlit secrets
bearer_token = st.secrets.get("BEARER_TOKEN")
# bearer_token = os.getenv("BEARER_TOKEN")

# Initialize session state for language selection
if 'language' not in st.session_state:
    st.session_state.language = None

if 'health_condition' not in st.session_state:
    st.session_state.health_condition = None

# Show language selection screen if no language is chosen
if st.session_state.language is None:
    st.title("Welcome / வணக்கம்")
    st.header("Please Select Your Language / உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("English", key="lang_en"):
            st.session_state.language = 'en'
            st.rerun()
    with col2:
        if st.button("தமிழ் (Tamil)", key="lang_ta"):
            st.session_state.language = 'ta'
            st.rerun()
# --- Health Condition Selection Screen ---
elif st.session_state.health_condition is None:
    if st.session_state.language == 'en':
        st.title("SAHELI ActiQuity🩺: AI-Powered Health Assistant")
        st.header("Select Health Condition")
        st.markdown("Please choose the health condition you want to assess:")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🩸 Anemia", key="cond_anemia", use_container_width=True):
                st.session_state.health_condition = 'anemia'
                st.session_state.step = 'initial_info'
                st.session_state.patient_data = {}
                st.session_state.messages = []
                st.session_state.audio_player = None
                st.rerun()
        
        with col2:
            if st.button("🍬 Diabetes", key="cond_diabetes", use_container_width=True):
                st.session_state.health_condition = 'diabetes'
                st.session_state.step = 'initial_info'
                st.session_state.patient_data = {}
                st.session_state.messages = []
                st.session_state.audio_player = None
                st.rerun()
        
        st.divider()
        if st.button("⬅️ Back to Language Selection"):
            st.session_state.language = None
            st.rerun()
    
    else:  # Tamil
        st.title("சஹேலி ActiQuity🩺: AI-இயங்கும் சுகாதார உதவியாளர்")
        st.header("சுகாதார நிலையைத் தேர்ந்தெடுக்கவும்")
        st.markdown("தயவுசெய்து நீங்கள் மதிப்பிட விரும்பும் சுகாதார நிலையைத் தேர்வு செய்யவும்:")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🩸 இரத்த சோகை", key="cond_anemia_ta", use_container_width=True):
                st.session_state.health_condition = 'anemia'
                st.session_state.step = 'initial_info'
                st.session_state.patient_data = {}
                st.session_state.messages = []
                st.session_state.audio_player = None
                st.rerun()
        
        with col2:
            if st.button("🍬 நீரிழிவு", key="cond_diabetes_ta", use_container_width=True):
                st.session_state.health_condition = 'diabetes'
                st.session_state.step = 'initial_info'
                st.session_state.patient_data = {}
                st.session_state.messages = []
                st.session_state.audio_player = None
                st.rerun()
        
        st.divider()
        if st.button("⬅️ மொழி தேர்வுக்குத் திரும்பு"):
            st.session_state.language = None
            st.rerun()

# --- Run Selected Application ---
else:
    # Load appropriate RAG components
    vector_store, hf_embedder = load_rag_components(st.session_state.health_condition)
    
    if not bearer_token:
        st.error("BEARER_TOKEN not found in Streamlit secrets. Please configure it for deployment.")
    elif vector_store is None:
        st.error("Application cannot start because the AI components failed to load.")
    else:
        # Route to appropriate app based on condition and language
        if st.session_state.health_condition == 'anemia':
            if st.session_state.language == 'en':
                run_english_app(bearer_token, vector_store, hf_embedder)
            else:
                run_tamil_app(bearer_token, vector_store, hf_embedder)
        
        elif st.session_state.health_condition == 'diabetes':
            if st.session_state.language == 'en':
                run_diabetes_app_en(bearer_token, vector_store, hf_embedder)
            else:
                run_diabetes_app_ta(bearer_token, vector_store, hf_embedder)

# --- Footer ---
st.markdown("---")
st.write("Powered by OLA Krutrim")
