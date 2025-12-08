# english_app.py

import streamlit as st
import asyncio
from prompts import SYSTEM_PROMPT, USER_PROMPT_RULES, CHAT_SYSTEM_PROMPT
from app_helpers import (
    get_anemia_grade,
    generate_and_play_audio,
    transcribe_audio,
    show_initial_info_form,
    show_assessment_form,
    rewrite_query,
    answer_query_with_rag
)
from anemia_preg import get_treatment_recommendation
from anemia_non_preg import get_treatment_recommendation_nonpregnant
from myth_detector import detect_relevant_myths, detect_myths_from_patient_data, format_myths_for_prompt

# --- Global Constants ---
LLM_API_URL = "https://cloud.olakrutrim.com/v1/chat/completions"

def trigger_api_call(bearer_token, vector_store, hf_embedder):
    """Handles the logic for making the API call to the LLM using the multimodal RAG pipeline."""
    if st.session_state.get('run_api_call'):
        st.session_state.run_api_call = False
        
        if vector_store is None: 
            st.error("Vector store not loaded. Please check the main application.")
            return
        
        #is_pregnant = st.session_state.get('is_pregnant') == 'Yes'
        is_pregnant = st.session_state.patient_data.get('Pregnant') == 'Yes'
        hb_value = st.session_state.get('hb_value')
        ifa_compliance = st.session_state.get('ifa_compliance', 'No')
        dietary_preference = st.session_state.patient_data.get('Dietary Preference', 'Vegetarian')
        
        # Get comprehensive protocol recommendation
        if is_pregnant:
            gestational_age = st.session_state.get('gestational_age')
            protocol_data = get_treatment_recommendation(
                hb_value=hb_value,
                ifa_compliance=ifa_compliance,
                dietary_preference=dietary_preference,
                gestation_weeks=gestational_age
            )
        else:
            protocol_data = get_treatment_recommendation_nonpregnant(
                hb_value=hb_value,
                dietary_preference=dietary_preference
            )
        
        # Replace simple grade with comprehensive protocol data
        st.session_state.patient_data['Anemia Grade'] = protocol_data.get('grade', 'Unknown')
        st.session_state.patient_data['Hemoglobin Range'] = protocol_data.get('hb_display', 'N/A')
        st.session_state.patient_data['Treatment Category'] = protocol_data.get('category', 'Unknown')
        
        # Build augmented RAG query in natural language
        grade = protocol_data.get('grade', 'Unknown')
        hb_display = protocol_data.get('hb_display', 'N/A')
        treatment = protocol_data.get('treatment', {})
        follow_up = protocol_data.get('follow_up', 'As per routine')
        
        # Construct natural language query
        query_parts = []
        query_parts.append(f"Management plan for a {'pregnant' if is_pregnant else 'non-pregnant'} patient with {grade} anemia.")
        query_parts.append(f"The hemoglobin level is {hb_display}.")
        
        # Add treatment details
        if 'ifa_dosage' in treatment:
            query_parts.append(f"Treatment includes {treatment['ifa_dosage']}.")
        if 'duration' in treatment:
            query_parts.append(f"Treatment duration is {treatment['duration']}.")
        if 'action' in treatment:
            query_parts.append(f"Required action: {treatment['action']}.")
        if 'type' in treatment:
            query_parts.append(f"Treatment type: {treatment['type']}.")
        
        # Add follow-up
        query_parts.append(f"Follow-up schedule: {follow_up}.")
        
        # Add special conditions
        if protocol_data.get('urgent_note'):
            query_parts.append(f"Important: {protocol_data['urgent_note']}.")
        
        if 'additional_actions' in protocol_data and protocol_data['additional_actions']:
            actions = protocol_data['additional_actions']
            if 'after_followup' in actions:
                query_parts.append("Special conditions apply for follow-up based on hemoglobin improvement.")
            if 'special_cases' in actions:
                query_parts.append("Special case protocols may apply based on gestational age.")
            if 'emergency' in actions:
                query_parts.append("Emergency protocols are required for this severity level.")
        
        rag_query = " ".join(query_parts)
        
        patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" for key, value in st.session_state.patient_data.items()])
        
        # Detect relevant myths based on patient data and query
        detected_myths = detect_myths_from_patient_data(st.session_state.patient_data, language='en')
        # Also check query for additional myths
        query_myths = detect_relevant_myths(rag_query, language='en', max_myths=3)
        # Combine and deduplicate
        all_myths = detected_myths + [m for m in query_myths if m not in detected_myths]
        myths_context = format_myths_for_prompt(all_myths[:5], language='en') if all_myths else ""
        
        final_prompt_template = f"""{SYSTEM_PROMPT}
{USER_PROMPT_RULES}

**Patient's Condition:**
{patient_summary}

**User Query:** {{query}}

**Context from Document Pages:**
{{combined_context}}

{myths_context if myths_context else ""}

**Final Answer:**
You MUST provide the sources you used in the format in the end of the your response: (Source: {{sources}}).
"""

        try:
            with st.spinner("Generating recommendations... This might take a moment."):
                rewritten_query = asyncio.run(rewrite_query(rag_query, bearer_token))
                assistant_reply = asyncio.run(answer_query_with_rag(rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template, myths_context=myths_context))
                
                st.session_state.messages = [{"role": "assistant", "content": assistant_reply}]
                st.session_state.step = 'chat_interface'
                st.rerun()
        except Exception as e:
            st.error(f"An unexpected error occurred: {e}")

def trigger_api_call_old(bearer_token, vector_store, hf_embedder):
    """Handles the logic for making the API call to the LLM using the multimodal RAG pipeline."""
    if st.session_state.get('run_api_call'):
        st.session_state.run_api_call = False
        
        if vector_store is None: 
            st.error("Vector store not loaded. Please check the main application.")
            return
        
        is_pregnant = st.session_state.get('is_pregnant') == 'Yes'
        hb_value = st.session_state.get('hb_value')
        grade = get_anemia_grade(hb_value, is_pregnant)
        st.session_state.patient_data['Anemia Grade'] = grade
        
        rag_query = f"Management plan for a {'pregnant' if is_pregnant else 'non-pregnant'} patient with {grade} anemia."
        
        patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" for key, value in st.session_state.patient_data.items()])
        
        final_prompt_template = f"""{SYSTEM_PROMPT}
{USER_PROMPT_RULES}

**Patient's Condition:**
{patient_summary}

**User Query:** {{query}}

**Context from Document Pages:**
{{combined_context}}

**Final Answer:**
You MUST provide the sources you used in the format in the end of the your response: (Source: {{sources}}).
"""

        try:
            with st.spinner("Generating recommendations... This might take a moment."):
                rewritten_query = asyncio.run(rewrite_query(rag_query, bearer_token))
                assistant_reply = asyncio.run(answer_query_with_rag(rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template))
                
                st.session_state.messages = [{"role": "assistant", "content": assistant_reply}]
                st.session_state.step = 'chat_interface'
                st.rerun()
        except Exception as e:
            st.error(f"An unexpected error occurred: {e}")


def show_chat_interface(bearer_token, vector_store, hf_embedder):
    """Displays the main chat interface for follow-up questions."""
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⬅️ Back"):
            st.session_state.step = 'assessment'
            if 'messages' in st.session_state:
                del st.session_state['messages']
            st.rerun()
    with col2:
        if st.button("Start New Assessment"):
            for key in list(st.session_state.keys()):
                if key != 'language':
                    del st.session_state[key]
            st.session_state.step = 'initial_info'
            st.rerun()

    status = st.session_state.patient_data.get('Pregnant', '')
    patient_status_text = "pregnant" if status == 'Yes' else "non-pregnant"
    st.header(f"Assessment for {patient_status_text} Patient", divider='rainbow')
    st.subheader("💬 AI Assistant Chat", divider='blue')

    st.sidebar.header("Patient Summary")
    if 'patient_data' in st.session_state:
        for key, value in st.session_state.patient_data.items():
            st.sidebar.markdown(f"**{key}:** {', '.join(value) if isinstance(value, list) else value}")

    if 'messages' in st.session_state:
        for i, message in enumerate(st.session_state.messages):
            with st.chat_message(message["role"]):
                if message["role"] == "assistant":
                    col1_chat, col2_chat = st.columns([4, 1])
                    with col1_chat: st.markdown(message["content"])
                    with col2_chat:
                        if st.button("Listen 🔊", key=f"tts_{i}"):
                            generate_and_play_audio(message["content"], bearer_token)
                else:
                    st.markdown(message["content"])

    if st.session_state.get("audio_player"):
        st.audio(st.session_state.audio_player, format='audio/wav')
        st.session_state.audio_player = None

    st.divider()

    if "user_query" not in st.session_state:
        st.session_state.user_query = ""
    if "processed_audio_hash" not in st.session_state:
        st.session_state.processed_audio_hash = None

    audio_input = st.audio_input("Record or upload a voice query:")
    if audio_input is not None:
        audio_bytes = audio_input.read()
        current_audio_hash = hash(audio_bytes)

        if current_audio_hash != st.session_state.get('processed_audio_hash'):
            st.session_state.processed_audio_hash = current_audio_hash
            with st.spinner("Transcribing your audio..."):
                transcribed_text = transcribe_audio(audio_bytes, bearer_token)
                st.session_state.user_query = transcribed_text
                st.rerun()

    with st.form(key='chat_form'):
        prompt_from_input = st.text_input(
            "Ask a follow-up question...",
            value=st.session_state.user_query,
            key="chat_text_input",
            placeholder="Your transcribed query will appear here for editing...",
            label_visibility="collapsed"
        )
        send_button = st.form_submit_button("Send")

    if send_button and prompt_from_input:
        prompt = prompt_from_input
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        st.session_state.user_query = ""
        st.session_state.processed_audio_hash = None

        with st.spinner("Thinking..."):
            patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" for key, value in st.session_state.patient_data.items()])
            
            chat_history_for_prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in st.session_state.messages[-10:]])
            
            # Detect relevant myths from user query and conversation history
            conversation_history = st.session_state.messages[-10:] if 'messages' in st.session_state else []
            detected_myths = detect_relevant_myths(prompt, conversation_history=conversation_history, language='en', max_myths=5)
            myths_context = format_myths_for_prompt(detected_myths, language='en') if detected_myths else ""
            
            final_prompt_template = f"""{CHAT_SYSTEM_PROMPT}
**Chat History:**
{chat_history_for_prompt}

**Patient Summary:**
{patient_summary}

**User Query:** {{query}}

**Context from Document Pages:**
{{combined_context}}

{myths_context if myths_context else ""}

**Final Answer:**
You MUST provide the sources you used in the format in the end of the your response: (Source: {{sources}}).
"""

            try:
                rewritten_query = asyncio.run(rewrite_query(prompt, bearer_token))
                response = asyncio.run(answer_query_with_rag(rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template, myths_context=myths_context))
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.rerun()

            except Exception as e:
                st.error(f"Failed to get response: {e}")
                st.session_state.messages.pop()
                st.rerun()


# --- English App Main Workflow ---
def run_english_app(bearer_token, vector_store, hf_embedder):
    """Main function to run the English version of the Streamlit app."""
    st.title("SAHELI 🩺: AI-Powered ActiQuity - Action Assistant")
    st.markdown("A RAG-enabled tool for Frontline Health Workers to manage Anemia.")
    st.divider()
    
    if 'step' not in st.session_state:
        st.session_state.step = 'initial_info'

    if st.session_state.step == 'initial_info':
        show_initial_info_form()
    elif st.session_state.step == 'assessment':
        if not st.session_state.get('run_api_call'):
            is_pregnant = st.session_state.get('is_pregnant') == 'Yes'
            show_assessment_form(is_pregnant)
        trigger_api_call(bearer_token, vector_store, hf_embedder)
    elif st.session_state.step == 'chat_interface':
        show_chat_interface(bearer_token=bearer_token, vector_store=vector_store, hf_embedder=hf_embedder)
