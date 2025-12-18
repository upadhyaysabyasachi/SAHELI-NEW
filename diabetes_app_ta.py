# diabetes_app_ta.py - Tamil Diabetes Screening Application

import streamlit as st
import asyncio
from diabetes_protocols import (
    DIABETES_SYMPTOMS_TA,
    get_comprehensive_diabetes_recommendation,
    calculate_diabetes_risk_score
)
from app_helpers import (
    generate_and_play_audio_ta,
    transcribe_audio_ta,
    rewrite_query,
    answer_query_with_rag
)

DIABETES_SYSTEM_PROMPT_TA = """
நீங்கள் கிராமப்புற இந்தியாவில் உள்ள முன்னணி சுகாதாரப் பணியாளர்களுக்கான பொது சுகாதார முடிவு-ஆதரவு உதவியாளர், 
நீரிழிவு பரிசோதனை மற்றும் மேலாண்மையில் நிபுணத்துவம் பெற்றவர். நீரிழிவு மேலாண்மை வழிகாட்டுதல்களிலிருந்து மருத்துவ ரீதியாக 
சரிபார்க்கப்பட்ட தகவலைப் பயன்படுத்தி நீங்கள் பதிலளிக்க வேண்டும். 
**உங்கள் பதில் எப்போதும் தமிழில் இருக்க வேண்டும்.**
"""

DIABETES_USER_PROMPT_TA = """
நீங்கள் கிருஷ்ணகிரி மாவட்டத்தில் நீரிழிவு பரிசோதனைக்கான வீட்டு வருகையின் போது ஒரு ஆஷா பணியாளருக்கு உதவும் AI உதவியாளர். 
உங்கள் பதில்:

- சான்றுகள் அடிப்படையிலானது: நீரிழிவு மேலாண்மை வழிகாட்டுதல்களை கண்டிப்பாக அடிப்படையாகக் கொண்டது
- எளிய மற்றும் தெளிவானது: மருத்துவச் சொற்களைத் தவிர்க்கவும், குறுகிய வாக்கியங்களைப் பயன்படுத்தவும்
- கட்டமைக்கப்பட்டது: புல்லட் அல்லது எண்ணிடப்பட்ட பட்டியல்களைப் பயன்படுத்தவும்
- உள்ளூர் எடுத்துக்காட்டுகள்: மலிவு, உள்நாட்டில் கிடைக்கும் உணவு பரிந்துரைகளை வழங்கவும்

உங்கள் பதிலில் இவை இருக்க வேண்டும்:

1. **பரிசோதனை விளக்கம்**: இரத்த சர்க்கரை முடிவுகளின் தெளிவான விளக்கம்
2. **உடனடி நடவடிக்கைகள்**: இப்போது என்ன செய்ய வேண்டும்
3. **வாழ்க்கை முறை மாற்றங்கள்**:
   - உள்ளூர், மலிவு உணவுகளுடன் உணவு ஆலோசனை
   - உடற்பயிற்சி பரிந்துரைகள்
   - கண்காணிப்பு அட்டவணை
4. **பின்தொடர்தல் திட்டம்**: எப்போது, எங்கு அடுத்து செல்ல வேண்டும்
5. **எச்சரிக்கை அறிகுறிகள்**: உடனடி கவனம் தேவைப்படும் அறிகுறிகள்

**முக்கியம்: உங்கள் பதில் எப்போதும் தமிழில் இருக்க வேண்டும்.**
"""

def show_diabetes_initial_form_ta():
    """நீரிழிவு பரிசோதனைக்கான ஆரம்ப நோயாளி தகவல் படிவம்."""
    st.header("நோயாளி விவரங்கள்", divider='rainbow')
    
    with st.form("diabetes_initial_form_ta"):
        name = st.text_input("நோயாளியின் பெயர்:", value=st.session_state.get('name', ''))
        age = st.number_input("நோயாளியின் வயது:", min_value=1, max_value=100, 
                             value=st.session_state.get('age', 30), step=1)
        
        gender = st.radio("பாலினம்:", ("ஆண்", "பெண்"), 
                         index=st.session_state.get('gender_index', 0), 
                         horizontal=True, key="gender_ta")
        
        is_pregnant = None
        if gender == "பெண்":
            is_pregnant = st.radio("நோயாளி கர்ப்பமாக இருக்கிறாரா?", ("ஆம்", "இல்லை"),
                                  index=st.session_state.get('is_pregnant_index', 1),
                                  horizontal=True, key="is_pregnant_ta")
        
        submitted = st.form_submit_button("தொடரவும்")
        
        if submitted:
            if not name:
                st.error("அனைத்து தேவையான புலங்களையும் நிரப்பவும்.")
                return
            
            st.session_state['name'] = name
            st.session_state['age'] = age
            st.session_state['gender_index'] = 0 if gender == "ஆண்" else 1
            st.session_state['gender'] = "Male" if gender == "ஆண்" else "Female"
            
            if gender == "பெண்":
                st.session_state['is_pregnant_index'] = 0 if is_pregnant == "ஆம்" else 1
                st.session_state['is_pregnant'] = is_pregnant == "ஆம்"
            else:
                st.session_state['is_pregnant'] = False
            
            st.session_state.step = 'diabetes_assessment'
            st.rerun()

def show_diabetes_assessment_form_ta():
    """நீரிழிவு பரிசோதனை மதிப்பீட்டு படிவம்."""
    if st.button("⬅️ பின்செல்க"):
        st.session_state.step = 'initial_info'
        st.rerun()
    
    age = st.session_state.get('age', 30)
    gender = st.session_state.get('gender', 'Male')
    is_pregnant = st.session_state.get('is_pregnant', False)
    
    gender_ta = "ஆண்" if gender == "Male" else "பெண்"
    patient_type = "கர்ப்பிணி பெண்" if is_pregnant else f"{gender_ta}, {age} வயது"
    st.header(f"நீரிழிவு பரிசோதனை - {patient_type}", divider='rainbow')
    
    with st.form("diabetes_assessment_form_ta"):
        # படி 1: நீரிழிவு வரலாறு
        st.subheader("படி 1: மருத்துவ வரலாறு", divider='gray')
        has_diabetes = st.radio("நோயாளிக்கு கண்டறியப்பட்ட நீரிழிவு உள்ளதா?", 
                               ("ஆம்", "இல்லை"), 
                               index=st.session_state.get('has_diabetes_index', 1),
                               horizontal=True, key="has_diabetes_ta")
        
        has_diabetes_bool = has_diabetes == "ஆம்"
        
        # பெண்களுக்கு GDM வரலாறு
        has_gdm_history = False
        if gender == "Female" and not is_pregnant:
            has_gdm_history = st.radio("கர்ப்பகால நீரிழிவு வரலாறு?", 
                                       ("ஆம்", "இல்லை"), 
                                       index=0 if st.session_state.get('has_gdm_history', False) else 1,
                                       horizontal=True, key="gdm_history_ta") == "ஆம்"
        
        # படி 2: அறிகுறிகள்
        st.subheader("படி 2: அறிகுறிகள் மதிப்பீடு", divider='gray')
        st.markdown("**நோயாளி அனுபவிக்கும் அனைத்து அறிகுறிகளையும் தேர்ந்தெடுக்கவும்:**")
        selected_symptoms = []
        for symptom in DIABETES_SYMPTOMS_TA:
            if st.checkbox(symptom, key=f"symptom_ta_{symptom}",
                          value=(symptom in st.session_state.get('selected_symptoms', []))):
                selected_symptoms.append(symptom)
        
        has_symptoms = len(selected_symptoms) > 0
        
        # படி 3: இளம் வயதினருக்கான ஆபத்து மதிப்பீடு
        show_rbs = True
        if age < 30 and not has_diabetes_bool:
            risk_score = calculate_diabetes_risk_score(age, gender, has_gdm_history)
            st.subheader("படி 3: ஆபத்து மதிப்பீடு", divider='gray')
            st.info(f"**ஆபத்து மதிப்பெண்: {risk_score}**")
            
            if risk_score <= 5 and not has_symptoms:
                st.success("ஆபத்து மதிப்பெண் ≤ 5 மற்றும் அறிகுறிகள் இல்லை: இந்த நேரத்தில் RBS சோதனை தேவையில்லை.")
                st.markdown("**பரிந்துரை:** ஆரோக்கியமான வாழ்க்கை முறையை பராமரிக்கவும், வருடாந்திர பரிசோதனை பரிந்துரைக்கப்படுகிறது.")
                show_rbs = False
            else:
                st.warning(f"ஆபத்து மதிப்பெண் > 5 அல்லது அறிகுறிகள் உள்ளன: RBS சோதனையுடன் தொடரவும்.")
        
        # படி 4: இரத்த சர்க்கரை சோதனை
        rbs_value = None
        gestational_weeks = None
        fasting_status = "random"
        
        if show_rbs:
            st.subheader("படி 4: இரத்த சர்க்கரை சோதனை", divider='gray')
            
            if is_pregnant:
                gestational_weeks = st.number_input("கர்ப்பகால வயது (வாரங்கள்):", 
                                                    min_value=1, max_value=42,
                                                    value=st.session_state.get('gestational_weeks', 12),
                                                    step=1)
                fasting_status_ta = st.radio("இரத்த சர்க்கரை வகை:", 
                                            ("சாதாரண", "உண்ணாவிரதம்"),
                                            horizontal=True,
                                            key="fasting_status_ta")
                fasting_status = "random" if fasting_status_ta == "சாதாரண" else "fasting"
            
            rbs_value = st.number_input("இரத்த சர்க்கரை அளவு (mg/dL):", 
                                       min_value=20.0, max_value=600.0,
                                       value=st.session_state.get('rbs_value', 100.0),
                                       step=1.0,
                                       placeholder="மதிப்பை உள்ளிடவும்...")
        
        # படி 5: உணவு விருப்பம்
        st.subheader("படி 5: உணவு தகவல்", divider='gray')
        diet_ta = st.radio("உணவு விருப்பம்:", 
                          ("சைவம்", "அசைவம்"),
                          index=st.session_state.get('diet_index', 0),
                          horizontal=True, key="diet_ta")
        diet = "Vegetarian" if diet_ta == "சைவம்" else "Non-Vegetarian"
        
        # சமர்ப்பிக்கவும்
        assess_button = st.form_submit_button("மதிப்பீட்டைப் பெறவும்")
        
        if assess_button:
            if show_rbs and rbs_value is None:
                st.error("தயவுசெய்து இரத்த சர்க்கரை மதிப்பை உள்ளிடவும்.")
                return
            
            # Save all data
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
                'பெயர்': st.session_state.get('name'),
                'வயது': age,
                'பாலினம்': gender_ta,
                'கர்ப்பிணி': 'ஆம்' if is_pregnant else 'இல்லை',
                'நீரிழிவு உள்ளது': 'ஆம்' if has_diabetes_bool else 'இல்லை',
                'அறிகுறிகள்': selected_symptoms if selected_symptoms else "ஏதுமில்லை",
                'உணவு விருப்பம்': diet_ta
            }
            
            if is_pregnant:
                st.session_state.patient_data['கர்ப்பகால வயது (வாரங்கள்)'] = gestational_weeks
                st.session_state.patient_data['இரத்த சர்க்கரை வகை'] = fasting_status_ta
            
            if rbs_value:
                st.session_state.patient_data['இரத்த சர்க்கரை அளவு (mg/dL)'] = rbs_value
            
            if gender == "Female" and not is_pregnant:
                st.session_state.patient_data['GDM வரலாறு'] = 'ஆம்' if has_gdm_history else 'இல்லை'
            
            st.session_state.run_api_call = True
            st.rerun()

# Tamil versions of the remaining functions follow similar pattern
# For brevity, key functions are implemented, others can follow same structure

def trigger_diabetes_api_call_ta(bearer_token, vector_store, hf_embedder):
    """நீரிழிவு மதிப்பீட்டுக்கான API அழைப்பை கையாளுங்கள்."""
    if not st.session_state.get('run_api_call'):
        return
    
    st.session_state.run_api_call = False
    
    # Use same logic as English version but with Tamil prompts
    # Implementation similar to diabetes_app_en.py
    # Call get_comprehensive_diabetes_recommendation with language="ta"
    
    age = st.session_state.get('age')
    gender = st.session_state.get('gender')
    is_pregnant = st.session_state.get('is_pregnant', False)
    has_diabetes = st.session_state.get('has_diabetes', False)
    rbs_value = st.session_state.get('rbs_value')
    has_symptoms = st.session_state.get('has_symptoms', False)
    
    recommendation = get_comprehensive_diabetes_recommendation(
        age=age,
        gender=gender,
        is_pregnant=is_pregnant,
        has_diabetes=has_diabetes,
        rbs_value=rbs_value if rbs_value else 100,
        has_symptoms=has_symptoms,
        gestational_weeks=st.session_state.get('gestational_weeks'),
        fasting_status=st.session_state.get('fasting_status', 'random'),
        has_gdm_history=st.session_state.get('has_gdm_history', False),
        language="ta"
    )
    
    # Build RAG query and call LLM (similar to English version)
    # For now, simplified version
    st.session_state.messages = [{
        "role": "assistant",
        "content": f"நீரிழிவு மதிப்பீடு: {recommendation.get('interpretation', 'செயலாக்கப்படுகிறது...')}"
    }]
    st.session_state.step = 'chat_interface'
    st.rerun()

def run_diabetes_app_ta(bearer_token, vector_store, hf_embedder):
    """தமிழ் நீரிழிவு பரிசோதனை பயன்பாட்டை இயக்கவும்."""
    st.title("சஹேலி 🩺: நீரிழிவு பரிசோதனை மற்றும் மேலாண்மை")
    st.markdown("முன்னணி சுகாதாரப் பணியாளர்களுக்கான AI-இயங்கும் நீரிழிவு மதிப்பீட்டு கருவி")
    st.divider()
    
    if 'step' not in st.session_state:
        st.session_state.step = 'initial_info'
    
    if st.session_state.step == 'initial_info':
        show_diabetes_initial_form_ta()
    elif st.session_state.step == 'diabetes_assessment':
        if not st.session_state.get('run_api_call'):
            show_diabetes_assessment_form_ta()
        trigger_diabetes_api_call_ta(bearer_token, vector_store, hf_embedder)
    elif st.session_state.step == 'chat_interface':
        # Simplified chat interface for Tamil
        st.header("💬 AI உதவியாளர் அரட்டை", divider='blue')
        if 'messages' in st.session_state:
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])