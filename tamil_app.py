# tamil_app.py

import streamlit as st
import asyncio
from prompts import SYSTEM_PROMPT_TA, USER_PROMPT_RULES_TA, CHAT_SYSTEM_PROMPT_TA
from app_helpers import (
    get_anemia_grade_ta,
    generate_and_play_audio_ta,
    transcribe_audio_ta,
    show_initial_info_form_ta,
    show_assessment_form_ta,
    rewrite_query,
    answer_query_with_rag
)
from anemia_preg import get_treatment_recommendation
from anemia_non_preg import get_treatment_recommendation_nonpregnant
from myth_detector import detect_relevant_myths, detect_myths_from_patient_data, format_myths_for_prompt

# --- Global Constants ---
LLM_API_URL = "https://cloud.olakrutrim.com/v1/chat/completions"
MODEL_ID = "gpt-oss-20b"


def trigger_api_call_ta(bearer_token, vector_store, hf_embedder):
    """Handles the logic for making the API call to the LLM using the multimodal RAG pipeline."""
    if st.session_state.get('run_api_call'):
        st.session_state.run_api_call = False
        
        if vector_store is None: 
            st.error("திசையன் ஸ்டோர் ஏற்றப்படவில்லை. பிரதான பயன்பாட்டைச் சரிபார்க்கவும்.")
            return
        
        #is_pregnant = st.session_state.get('is_pregnant') == 'ஆம்'
        is_pregnant = st.session_state.patient_data.get('கர்ப்பிணி') == 'ஆம்'
        hb_value = st.session_state.get('hb_value')
        ifa_compliance_ta = st.session_state.get('ifa_compliance', 'இல்லை')
        # Convert Tamil to English for protocol function
        ifa_compliance = 'Yes' if ifa_compliance_ta == 'ஆம்' else 'No'
        
        dietary_preference_ta = st.session_state.patient_data.get('உணவு விருப்பம்', 'சைவம்')
        # Convert Tamil to English for protocol function
        dietary_preference = 'Vegetarian' if dietary_preference_ta == 'சைவம்' else 'Non-Vegetarian'
        
        # Get comprehensive protocol recommendation (in English)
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
        
        # Replace simple grade with comprehensive protocol data (keep in English)
        st.session_state.patient_data['இரத்த சோகை தரம்'] = protocol_data.get('grade', 'Unknown')
        st.session_state.patient_data['ஹீமோகுளோபின் வரம்பு'] = protocol_data.get('hb_display', 'N/A')
        st.session_state.patient_data['சிகிச்சை வகை'] = protocol_data.get('category', 'Unknown')
        
        # Build augmented RAG query in natural language (in English)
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
        
        # Detect relevant myths based on patient data and query (Tamil)
        detected_myths = detect_myths_from_patient_data(st.session_state.patient_data, language='ta')
        # Also check query for additional myths
        query_myths = detect_relevant_myths(rag_query, language='ta', max_myths=3)
        # Combine and deduplicate
        all_myths = detected_myths + [m for m in query_myths if m not in detected_myths]
        myths_context = format_myths_for_prompt(all_myths[:5], language='ta') if all_myths else ""
        
        final_prompt_template = f"""{SYSTEM_PROMPT_TA}
{USER_PROMPT_RULES_TA}

**நோயாளியின் நிலை:**
{patient_summary}

**பயனர் கேள்வி:** {{query}}

**ஆவணப் பக்கங்களிலிருந்து சூழல்:**
{{combined_context}}

{myths_context if myths_context else ""}

**இறுதி பதில்:**
உங்கள் பதிலின் முடிவில் நீங்கள் பயன்படுத்திய மூலங்களை இந்த வடிவமைப்பில் வழங்க வேண்டும்: (ஆதாரம்: {{sources}}).
"""

        try:
            with st.spinner("பரிந்துரைகளை உருவாக்குகிறேன்... இதற்கு சிறிது நேரம் ஆகலாம்."):
                rewritten_query = asyncio.run(rewrite_query(rag_query, bearer_token))
                assistant_reply = asyncio.run(answer_query_with_rag(rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template, myths_context=myths_context))
                
                st.session_state.messages = [{"role": "assistant", "content": assistant_reply}]
                st.session_state.step = 'chat_interface'
                st.rerun()
        except Exception as e:
            st.error(f"ஓர் எதிர்பாராத பிழை ஏற்பட்டது: {e}")

def trigger_api_call_ta_old(bearer_token, vector_store, hf_embedder):
    """Handles the logic for making the API call to the LLM using the multimodal RAG pipeline."""
    if st.session_state.get('run_api_call'):
        st.session_state.run_api_call = False
        
        if vector_store is None: 
            st.error("திசையன் ஸ்டோர் ஏற்றப்படவில்லை. பிரதான பயன்பாட்டைச் சரிபார்க்கவும்.")
            return
        
        is_pregnant = st.session_state.get('is_pregnant') == 'ஆம்'
        hb_value = st.session_state.get('hb_value')
        grade = get_anemia_grade_ta(hb_value, is_pregnant)
        st.session_state.patient_data['இரத்த சோகை தரம்'] = grade
        
        rag_query = f"{'கர்ப்பிணி' if is_pregnant else 'கர்ப்பிணி அல்லாத'} மற்றும் {grade} இரத்த சோகை உள்ள நோயாளிக்கான மேலாண்மை திட்டம்."
        
        patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" for key, value in st.session_state.patient_data.items()])
        
        final_prompt_template = f"""{SYSTEM_PROMPT_TA}
{USER_PROMPT_RULES_TA}

**நோயாளியின் நிலை:**
{patient_summary}

**பயனர் கேள்வி:** {{query}}

**ஆவணப் பக்கங்களிலிருந்து சூழல்:**
{{combined_context}}

**இறுதி பதில்:**
உங்கள் பதிலின் முடிவில் நீங்கள் பயன்படுத்திய மூலங்களை இந்த வடிவமைப்பில் வழங்க வேண்டும்: (ஆதாரம்: {{sources}}).
"""

        try:
            with st.spinner("பரிந்துரைகளை உருவாக்குகிறேன்... இதற்கு சிறிது நேரம் ஆகலாம்."):
                rewritten_query = asyncio.run(rewrite_query(rag_query, bearer_token))
                assistant_reply = asyncio.run(answer_query_with_rag(rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template))
                
                st.session_state.messages = [{"role": "assistant", "content": assistant_reply}]
                st.session_state.step = 'chat_interface'
                st.rerun()
        except Exception as e:
            st.error(f"ஓர் எதிர்பாராத பிழை ஏற்பட்டது: {e}")

def show_chat_interface_ta(bearer_token, vector_store, hf_embedder):
    """பின்தொடர்தல் கேள்விகளுக்கான முக்கிய அரட்டை இடைமுகத்தைக் காட்டுகிறது."""
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⬅️ பின்செல்க"):
            st.session_state.step = 'assessment'
            if 'messages' in st.session_state:
                del st.session_state['messages']
            st.rerun()
    with col2:
        if st.button("புதிய மதிப்பீட்டைத் தொடங்கவும்"):
            for key in list(st.session_state.keys()):
                if key != 'language':
                    del st.session_state[key]
            st.session_state.step = 'initial_info'
            st.rerun()

    status = st.session_state.patient_data.get('கர்ப்பிணி', '')
    patient_status_text = "கர்ப்பிணி" if status == 'ஆம்' else "கர்ப்பிணி அல்லாத"
    st.header(f"{patient_status_text} நோயாளிக்கான மதிப்பீடு", divider='rainbow')
    st.subheader("💬 AI உதவியாளர் அரட்டை", divider='blue')

    st.sidebar.header("நோயாளி சுருக்கம்")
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
                        if st.button("கேட்க 🔊", key=f"tts_{i}"):
                            generate_and_play_audio_ta(message["content"], bearer_token)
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

    audio_input = st.audio_input("குரல் வினவலைப் பதிவுசெய்யவும் அல்லது பதிவேற்றவும்:")
    if audio_input is not None:
        audio_bytes = audio_input.read()
        current_audio_hash = hash(audio_bytes)

        if current_audio_hash != st.session_state.get('processed_audio_hash'):
            st.session_state.processed_audio_hash = current_audio_hash
            with st.spinner("உங்கள் ஆடியோ படியெடுக்கப்படுகிறது..."):
                transcribed_text = transcribe_audio_ta(audio_bytes, bearer_token)
                st.session_state.user_query = transcribed_text
                st.rerun()

    with st.form(key='chat_form_ta'):
        prompt_from_input = st.text_input(
            "ஒரு பின்தொடர் கேள்வியைக் கேட்கவும்...",
            value=st.session_state.user_query,
            key="chat_text_input_ta",
            placeholder="உங்கள் படியெடுத்த வினவல் திருத்துவதற்காக இங்கே தோன்றும்...",
            label_visibility="collapsed"
        )
        send_button = st.form_submit_button("அனுப்பு")

    if send_button and prompt_from_input:
        prompt = prompt_from_input
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        st.session_state.user_query = ""
        st.session_state.processed_audio_hash = None

        with st.spinner("சிந்திக்கிறேன்..."):
            patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" for key, value in st.session_state.patient_data.items()])
            
            chat_history_for_prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in st.session_state.messages[-10:]])
            
            # Detect relevant myths from user query and conversation history (Tamil)
            conversation_history = st.session_state.messages[-10:] if 'messages' in st.session_state else []
            detected_myths = detect_relevant_myths(prompt, conversation_history=conversation_history, language='ta', max_myths=5)
            myths_context = format_myths_for_prompt(detected_myths, language='ta') if detected_myths else ""
            
            final_prompt_template = f"""{CHAT_SYSTEM_PROMPT_TA}
**அரட்டை வரலாறு:**
{chat_history_for_prompt}

**நோயாளி சுருக்கம்:**
{patient_summary}

**பயனர் கேள்வி:** {{query}}

**ஆவணப் பக்கங்களிலிருந்து சூழல்:**
{{combined_context}}

{myths_context if myths_context else ""}

**இறுதி பதில்:**
உங்கள் பதிலின் முடிவில் நீங்கள் பயன்படுத்திய மூலங்களை இந்த வடிவமைப்பில் வழங்க வேண்டும்: (ஆதாரம்: {{sources}}).
"""

            try:
                rewritten_query = asyncio.run(rewrite_query(prompt, bearer_token))
                response = asyncio.run(answer_query_with_rag(rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template, myths_context=myths_context))
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.rerun()

            except Exception as e:
                st.error(f"பதிலைப் பெற முடியவில்லை: {e}")
                st.session_state.messages.pop()
                st.rerun()

# --- Tamil App Main Workflow ---
def run_tamil_app(bearer_token, vector_store, hf_embedder):
    """தமிழ் பதிப்பு பயன்பாட்டை இயக்க முக்கிய செயல்பாடு."""
    st.title("சஹேலி 🩺: AI-இயங்கும் முடிவு ஆதரவு")
    st.markdown("இரத்த சோகையை நிர்வகிக்க முன்னணி சுகாதாரப் பணியாளர்களுக்கான RAG-இயக்கப்பட்ட கருவி.")
    st.divider()
    
    if 'step' not in st.session_state:
        st.session_state.step = 'initial_info'

    if st.session_state.step == 'initial_info':
        show_initial_info_form_ta()
    elif st.session_state.step == 'assessment':
        if not st.session_state.get('run_api_call'):
            is_pregnant = st.session_state.get('is_pregnant') == 'ஆம்'
            show_assessment_form_ta(is_pregnant)
        trigger_api_call_ta(bearer_token, vector_store, hf_embedder)
    elif st.session_state.step == 'chat_interface':
        show_chat_interface_ta(bearer_token=bearer_token, vector_store=vector_store, hf_embedder=hf_embedder)
