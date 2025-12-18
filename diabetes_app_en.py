# diabetes_app_en.py - English Diabetes Screening Application

import streamlit as st
import asyncio
from diabetes_protocols import (
    DIABETES_SYMPTOMS,
    get_comprehensive_diabetes_recommendation,
    calculate_diabetes_risk_score
)
from app_helpers import (
    generate_and_play_audio,
    transcribe_audio,
    rewrite_query,
    answer_query_with_rag
)

DIABETES_SYSTEM_PROMPT = """
You are a public health decision support assistant for frontline health workers in rural India, 
specializing in diabetes screening and management. You must respond using medically verified 
information from the diabetes management guidelines. If the user asks a question unrelated to 
diabetes or the patient, provide a brief answer and suggest visiting the nearest health center.
"""

DIABETES_USER_PROMPT = """
You are an AI assistant helping a frontline health worker during a household visit for diabetes 
screening in the Krishnagiri district. Your response must be:

- Evidence-Based: Based strictly on diabetes management guidelines
- Simple and Clear: Avoid medical jargon, use short sentences
- Structured: Use bulleted or numbered lists
- Local Examples: Provide affordable, locally available food recommendations
- Practical: Focus on actionable advice

Your response must include:

1. **Screening Interpretation**: Clear explanation of blood sugar results
2. **Immediate Actions**: What needs to be done now
3. **Lifestyle Modifications**:
   - Diet advice with local, affordable foods (ordered by cost)
   - Exercise recommendations
   - Monitoring schedule
4. **Follow-up Plan**: When and where to visit next
5. **Warning Signs**: Symptoms to watch for that need immediate attention

**IMPORTANT - Dietary Format:**
- Categorize foods as: Vegetables, Fruits, Whole Grains, Proteins, Foods to Limit
- List items from most affordable to least affordable within each category
- DO NOT provide meal plans unless specifically asked
"""

def show_diabetes_initial_form():
    """Display initial patient information form for diabetes screening."""
    st.header("Patient Details", divider='rainbow')
    
    with st.form("diabetes_initial_form"):
        name = st.text_input("Patient's Name:", value=st.session_state.get('name', ''))
        age = st.number_input("Patient's Age:", min_value=1, max_value=100, 
                             value=st.session_state.get('age', 30), step=1)
        
        gender = st.radio("Gender:", ("Male", "Female"), 
                         index=st.session_state.get('gender_index', 0), 
                         horizontal=True, key="gender")
        
        is_pregnant = None
        if gender == "Female":
            is_pregnant = st.radio("Is the patient pregnant?", ("Yes", "No"),
                                  index=st.session_state.get('is_pregnant_index', 1),
                                  horizontal=True, key="is_pregnant")
        
        submitted = st.form_submit_button("Continue")
        
        if submitted:
            if not name:
                st.error("Please fill in all required fields.")
                return
            
            st.session_state['name'] = name
            st.session_state['age'] = age
            st.session_state['gender_index'] = 0 if gender == "Male" else 1
            st.session_state['gender'] = gender
            
            if gender == "Female":
                st.session_state['is_pregnant_index'] = 0 if is_pregnant == "Yes" else 1
                st.session_state['is_pregnant'] = is_pregnant == "Yes"
            else:
                st.session_state['is_pregnant'] = False
            
            st.session_state.step = 'diabetes_assessment'
            st.rerun()

def show_diabetes_assessment_form():
    """Display diabetes screening assessment form."""
    if st.button("⬅️ Back"):
        st.session_state.step = 'initial_info'
        st.rerun()
    
    age = st.session_state.get('age', 30)
    gender = st.session_state.get('gender', 'Male')
    is_pregnant = st.session_state.get('is_pregnant', False)
    
    patient_type = "Pregnant Woman" if is_pregnant else f"{gender}, {age} years"
    st.header(f"Diabetes Screening - {patient_type}", divider='rainbow')
    
    with st.form("diabetes_assessment_form"):
        # Step 1: Check if patient has pre-existing diabetes
        st.subheader("Step 1: Medical History", divider='gray')
        has_diabetes = st.radio("Does the patient have diagnosed diabetes?", 
                               ("Yes", "No"), 
                               index=st.session_state.get('has_diabetes_index', 1),
                               horizontal=True, key="has_diabetes")
        
        has_diabetes_bool = has_diabetes == "Yes"
        
        # For females, ask about GDM history
        has_gdm_history = False
        if gender == "Female" and not is_pregnant:
            has_gdm_history = st.radio("History of Gestational Diabetes?", 
                                       ("Yes", "No"), 
                                       index=0 if st.session_state.get('has_gdm_history', False) else 1,
                                       horizontal=True, key="gdm_history") == "Yes"
        
        # Step 2: Symptoms check
        st.subheader("Step 2: Symptoms Assessment", divider='gray')
        st.markdown("**Select all symptoms the patient is experiencing:**")
        selected_symptoms = []
        for symptom in DIABETES_SYMPTOMS:
            if st.checkbox(symptom, key=f"symptom_{symptom}",
                          value=(symptom in st.session_state.get('selected_symptoms', []))):
                selected_symptoms.append(symptom)
        
        has_symptoms = len(selected_symptoms) > 0
        
        # Step 3: Risk assessment for age < 30 without diabetes
        show_rbs = True
        if age < 30 and not has_diabetes_bool:
            risk_score = calculate_diabetes_risk_score(age, gender, has_gdm_history)
            st.subheader("Step 3: Risk Assessment", divider='gray')
            st.info(f"**Risk Score: {risk_score}**")
            
            if risk_score <= 5 and not has_symptoms:
                st.success("Risk score ≤ 5 and no symptoms: RBS testing not required at this time.")
                st.markdown("**Recommendation:** Maintain healthy lifestyle, annual screening recommended.")
                show_rbs = False
            else:
                st.warning(f"Risk score > 5 or symptoms present: Proceed with RBS testing.")
        
        # Step 4: Blood sugar testing
        rbs_value = None
        gestational_weeks = None
        fasting_status = "random"
        
        if show_rbs:
            st.subheader("Step 4: Blood Sugar Testing", divider='gray')
            
            if is_pregnant:
                gestational_weeks = st.number_input("Gestational Age (weeks):", 
                                                    min_value=1, max_value=42,
                                                    value=st.session_state.get('gestational_weeks', 12),
                                                    step=1)
                fasting_status = st.radio("Blood Sugar Type:", 
                                         ("Random", "Fasting"),
                                         horizontal=True,
                                         key="fasting_status")
                fasting_status = fasting_status.lower()
            
            rbs_value = st.number_input("Blood Sugar Level (mg/dL):", 
                                       min_value=20.0, max_value=600.0,
                                       value=st.session_state.get('rbs_value', 100.0),
                                       step=1.0,
                                       placeholder="Enter value...")
        
        # Step 5: Dietary preference
        st.subheader("Step 5: Dietary Information", divider='gray')
        diet = st.radio("Dietary Preference:", 
                       ("Vegetarian", "Non-Vegetarian"),
                       index=st.session_state.get('diet_index', 0),
                       horizontal=True, key="diet")
        
        # Submit
        assess_button = st.form_submit_button("Get Assessment")
        
        if assess_button:
            if show_rbs and rbs_value is None:
                st.error("Please enter the blood sugar value.")
                return
            
            # Save to session state
            st.session_state['has_diabetes_index'] = 0 if has_diabetes_bool else 1
            st.session_state['has_diabetes'] = has_diabetes_bool
            st.session_state['has_gdm_history'] = has_gdm_history
            st.session_state['selected_symptoms'] = selected_symptoms
            st.session_state['has_symptoms'] = has_symptoms
            st.session_state['rbs_value'] = rbs_value
            st.session_state['diet_index'] = 0 if diet == "Vegetarian" else 1
            st.session_state['diet'] = diet
            
            if is_pregnant:
                st.session_state['gestational_weeks'] = gestational_weeks
                st.session_state['fasting_status'] = fasting_status
            
            # Build patient data
            st.session_state.patient_data = {
                'Name': st.session_state.get('name'),
                'Age': age,
                'Gender': gender,
                'Pregnant': 'Yes' if is_pregnant else 'No',
                'Has Diabetes': 'Yes' if has_diabetes_bool else 'No',
                'Symptoms': selected_symptoms if selected_symptoms else "None",
                'Dietary Preference': diet
            }
            
            if is_pregnant:
                st.session_state.patient_data['Gestational Age (weeks)'] = gestational_weeks
                st.session_state.patient_data['Blood Sugar Type'] = fasting_status.capitalize()
            
            if rbs_value:
                st.session_state.patient_data['Blood Sugar Level (mg/dL)'] = rbs_value
            
            if gender == "Female" and not is_pregnant:
                st.session_state.patient_data['GDM History'] = 'Yes' if has_gdm_history else 'No'
            
            st.session_state.run_api_call = True
            st.rerun()

def trigger_diabetes_api_call(bearer_token, vector_store, hf_embedder):
    """Handle API call for diabetes assessment."""
    if not st.session_state.get('run_api_call'):
        return
    
    st.session_state.run_api_call = False
    
    if vector_store is None:
        st.error("Vector store not loaded. Please check the main application.")
        return
    
    # Get patient data
    age = st.session_state.get('age')
    gender = st.session_state.get('gender')
    is_pregnant = st.session_state.get('is_pregnant', False)
    has_diabetes = st.session_state.get('has_diabetes', False)
    rbs_value = st.session_state.get('rbs_value')
    has_symptoms = st.session_state.get('has_symptoms', False)
    gestational_weeks = st.session_state.get('gestational_weeks')
    fasting_status = st.session_state.get('fasting_status', 'random')
    has_gdm_history = st.session_state.get('has_gdm_history', False)
    
    # Get comprehensive recommendation
    recommendation = get_comprehensive_diabetes_recommendation(
        age=age,
        gender=gender,
        is_pregnant=is_pregnant,
        has_diabetes=has_diabetes,
        rbs_value=rbs_value if rbs_value else 100,
        has_symptoms=has_symptoms,
        gestational_weeks=gestational_weeks,
        fasting_status=fasting_status,
        has_gdm_history=has_gdm_history,
        language="en"
    )
    
    # Build RAG query
    if recommendation.get('screening_needed') == False:
        # Low risk, no screening needed
        st.session_state.messages = [{
            "role": "assistant",
            "content": f"""**Assessment: Low Risk**

Based on the screening criteria:
- Age: {age} years
- Risk Score: {recommendation.get('risk_score', 0)} (≤ 5)
- Symptoms: None

**Recommendation:** {recommendation.get('advice')}

**Lifestyle Advice:**
- Maintain balanced diet with whole grains, vegetables, and fruits
- Regular physical activity (30 minutes daily)
- Annual diabetes screening recommended
- Attend health education sessions at your local health center

If symptoms develop, visit your nearest PHC/CHC immediately.
"""
        }]
        st.session_state.step = 'chat_interface'
        st.rerun()
        return
    
    # Build query for RAG
    query_parts = []
    if has_diabetes:
        query_parts.append(f"Diabetes management for {'pregnant woman' if is_pregnant else 'adult'}")
        query_parts.append(f"Blood sugar level: {rbs_value} mg/dL")
        query_parts.append(f"Control status: {recommendation.get('interpretation', 'unknown')}")
    else:
        query_parts.append(f"Diabetes screening for {'pregnant woman' if is_pregnant else 'adult'}")
        query_parts.append(f"Blood sugar level: {rbs_value} mg/dL")
        query_parts.append(f"Interpretation: {recommendation.get('interpretation', 'unknown')}")
    
    if is_pregnant:
        query_parts.append(f"Gestational age: {gestational_weeks} weeks")
    
    query_parts.append(f"Required action: {recommendation.get('action', 'unknown')}")
    
    rag_query = " ".join(query_parts)
    patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" 
                                 for key, value in st.session_state.patient_data.items()])
    
    final_prompt_template = f"""{DIABETES_SYSTEM_PROMPT}
{DIABETES_USER_PROMPT}

**Patient's Condition:**
{patient_summary}

**User Query:** {{query}}

**Context from Guidelines:**
{{combined_context}}

**Final Answer:**
Provide sources at the end: (Source: {{sources}}).
"""
    
    try:
        with st.spinner("Generating diabetes management recommendations..."):
            rewritten_query = asyncio.run(rewrite_query(rag_query, bearer_token))
            assistant_reply = asyncio.run(answer_query_with_rag(
                rewritten_query, vector_store, hf_embedder, bearer_token, final_prompt_template
            ))
            
            st.session_state.messages = [{"role": "assistant", "content": assistant_reply}]
            st.session_state.step = 'chat_interface'
            st.rerun()
    except Exception as e:
        st.error(f"An unexpected error occurred: {e}")

def show_diabetes_chat_interface(bearer_token, vector_store, hf_embedder):
    """Display chat interface for follow-up questions."""
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⬅️ Back"):
            st.session_state.step = 'diabetes_assessment'
            if 'messages' in st.session_state:
                del st.session_state['messages']
            st.rerun()
    with col2:
        if st.button("New Assessment"):
            # Keep language and health condition
            lang = st.session_state.get('language')
            condition = st.session_state.get('health_condition')
            for key in list(st.session_state.keys()):
                if key not in ['language', 'health_condition']:
                    del st.session_state[key]
            st.session_state.language = lang
            st.session_state.health_condition = condition
            st.session_state.step = 'initial_info'
            st.rerun()
    
    is_pregnant = st.session_state.get('is_pregnant', False)
    patient_type = "Pregnant Woman" if is_pregnant else "Patient"
    st.header(f"Diabetes Assessment - {patient_type}", divider='rainbow')
    st.subheader("💬 AI Assistant Chat", divider='blue')
    
    # Sidebar with patient summary
    st.sidebar.header("Patient Summary")
    if 'patient_data' in st.session_state:
        for key, value in st.session_state.patient_data.items():
            st.sidebar.markdown(f"**{key}:** {', '.join(value) if isinstance(value, list) else value}")
    
    # Display messages
    if 'messages' in st.session_state:
        for i, message in enumerate(st.session_state.messages):
            with st.chat_message(message["role"]):
                if message["role"] == "assistant":
                    col1_chat, col2_chat = st.columns([4, 1])
                    with col1_chat:
                        st.markdown(message["content"])
                    with col2_chat:
                        if st.button("Listen 🔊", key=f"tts_{i}"):
                            generate_and_play_audio(message["content"], bearer_token)
                else:
                    st.markdown(message["content"])
    
    # Audio player
    if st.session_state.get("audio_player"):
        st.audio(st.session_state.audio_player, format='audio/wav')
        st.session_state.audio_player = None
    
    st.divider()
    
    # Voice input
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
    
    # Text input
    with st.form(key='diabetes_chat_form'):
        prompt_from_input = st.text_input(
            "Ask a follow-up question...",
            value=st.session_state.user_query,
            key="diabetes_chat_input",
            placeholder="Your transcribed query will appear here...",
            label_visibility="collapsed"
        )
        send_button = st.form_submit_button("Send")
    
    if send_button and prompt_from_input:
        st.session_state.messages.append({"role": "user", "content": prompt_from_input})
        st.session_state.user_query = ""
        st.session_state.processed_audio_hash = None
        
        with st.spinner("Thinking..."):
            patient_summary = "\n".join([f"- {key}: {', '.join(value) if isinstance(value, list) else str(value)}" 
                                        for key, value in st.session_state.patient_data.items()])
            chat_history = "\n".join([f"{msg['role']}: {msg['content']}" 
                                     for msg in st.session_state.messages[-10:]])
            
            chat_prompt_template = f"""{DIABETES_SYSTEM_PROMPT}

**Chat History:**
{chat_history}

**Patient Summary:**
{patient_summary}

**User Query:** {{query}}

**Context from Guidelines:**
{{combined_context}}

**Final Answer:**
Provide sources: (Source: {{sources}}).
"""
            
            try:
                rewritten_query = asyncio.run(rewrite_query(prompt_from_input, bearer_token))
                response = asyncio.run(answer_query_with_rag(
                    rewritten_query, vector_store, hf_embedder, bearer_token, chat_prompt_template
                ))
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.rerun()
            except Exception as e:
                st.error(f"Failed to get response: {e}")
                st.session_state.messages.pop()
                st.rerun()

def run_diabetes_app_en(bearer_token, vector_store, hf_embedder):
    """Main function to run the English diabetes screening app."""
    st.title("SAHELI 🩺: Diabetes Screening & Management")
    st.markdown("AI-powered diabetes assessment tool for Frontline Health Workers")
    st.divider()
    
    if 'step' not in st.session_state:
        st.session_state.step = 'initial_info'
    
    if st.session_state.step == 'initial_info':
        show_diabetes_initial_form()
    elif st.session_state.step == 'diabetes_assessment':
        if not st.session_state.get('run_api_call'):
            show_diabetes_assessment_form()
        trigger_diabetes_api_call(bearer_token, vector_store, hf_embedder)
    elif st.session_state.step == 'chat_interface':
        show_diabetes_chat_interface(bearer_token, vector_store, hf_embedder)