# app_helpers.py

import streamlit as st
import requests
import base64
import io
import asyncio
import aiohttp
from prompts import (
    SIGNS_TO_LOOK_FOR, SYMPTOMS_TO_ASK_FOR,
    SIGNS_TO_LOOK_FOR_TA, SYMPTOMS_TO_ASK_FOR_TA
)

# --- Global Constants ---
LLM_API_URL = "https://cloud.olakrutrim.com/v1/chat/completions"
TTS_API_URL = "https://cloud.olakrutrim.com/v1/audio/generations/krutrim-tts"
STT_API_URL = "https://cloud.olakrutrim.com/api/v1/languagelabs/transcribe/upload"
MULTIMODAL_MODEL_ID = "Gemma-3-27B-IT"

# --- English Helper Functions ---

def get_anemia_grade(hb_value, is_pregnant):
    """Determines the anemia grade based on hemoglobin value and pregnancy status."""
    if is_pregnant:
        if hb_value >= 11.0: return "Normal"
        elif 10.0 <= hb_value <= 10.9: return "Mild"
        elif 7.0 <= hb_value < 10.0: return "Moderate"
        else: return "Severe"
    else:
        if hb_value >= 12.0: return "Normal"
        elif 11.0 <= hb_value <= 11.9: return "Mild"
        elif 8.0 <= hb_value <= 10.9: return "Moderate"
        else: return "Severe"

def generate_and_play_audio(english_text, bearer_token):
    """Translates English text to Tamil and generates audio."""
    headers = {"Authorization": bearer_token, "Content-Type": "application/json"}
    try:
        with st.spinner("Translating to Tamil..."):
            translation_prompt = f"Translate the following English text to Tamil, using Tamil script. Provide only the translated text and nothing else:\n\n{english_text}"
            translation_payload = {"model": MULTIMODAL_MODEL_ID, "messages": [{"role": "user", "content": translation_prompt}], "temperature": 0.1}
            trans_response = requests.post(LLM_API_URL, headers=headers, json=translation_payload, timeout=60)
            trans_response.raise_for_status()
            tamil_text = trans_response.json()["choices"][0]["message"]["content"].strip()

        with st.spinner("Generating audio..."):
            tts_payload = {"modelName": "tts", "input_text": tamil_text, "input_language": "en", "input_speaker": "female"}
            audio_response = requests.post(TTS_API_URL, json=tts_payload, headers=headers)
            audio_response.raise_for_status()
            audio_output = audio_response.json().get("output")
            if audio_output:
                st.session_state.audio_player = base64.b64decode(audio_output)
            else:
                st.error("Audio output not found in the API response.")
    except Exception as e:
        st.error(f"Failed to generate audio: {e}")

def transcribe_audio(audio_data, bearer_token):
    """Sends audio data to the Krutrim API for transcription."""
    payload = {'lang_code': 'eng'}
    files = {'file': ('audio.wav', io.BytesIO(audio_data), 'audio/wav')}
    headers = {'Authorization': bearer_token}

    try:
        response = requests.post(STT_API_URL, headers=headers, data=payload, files=files, timeout=60)
        response.raise_for_status()
        result = response.json()
        if result.get("status") == "success":
            text_list = result.get("data", {}).get("text", [])
            if text_list:
                return text_list[0]
            else:
                st.warning("Transcription returned no text.")
                return ""
        else:
            st.error(f"API Error: {result.get('message', 'Unknown error')}")
            return ""
    except requests.exceptions.RequestException as e:
        st.error(f"Transcription request failed: {e}")
        return ""
    except Exception as e:
        st.error(f"An unexpected error occurred during transcription: {e}")
        return ""

def show_initial_info_form():
    """Displays the first form for basic patient details."""
    st.header("Patient Details", divider='rainbow')
    with st.form("initial_info_form"):
        name = st.text_input("Patient's Name:", value=st.session_state.get('name', ''))
        age = st.number_input("Patient's Age:", min_value=1, max_value=100, value=st.session_state.get('age', 25), step=1)
        st.radio("**Is the patient pregnant?**", ("Yes", "No"), index=st.session_state.get('is_pregnant_index'), horizontal=True, key="is_pregnant")
        
        submitted = st.form_submit_button("Continue")
        if submitted:
            if not name or not st.session_state.is_pregnant:
                st.error("Please fill in all fields.")
                return

            st.session_state['name'] = name
            st.session_state['age'] = age
            st.session_state['is_pregnant_index'] = 0 if st.session_state.is_pregnant == "Yes" else 1
            st.session_state.step = 'assessment'
            st.rerun()

def show_assessment_form(is_pregnant):
    """Displays the second, more detailed assessment form."""
    patient_status_text = "Pregnant" if is_pregnant else "Non-Pregnant"
    
    if st.button("⬅️ Back"):
        st.session_state.step = 'initial_info'
        st.rerun()

    st.header(f"Assessment for {patient_status_text} Patient", divider='rainbow')

    previously_selected_signs = st.session_state.get('selected_signs_list', [])
    previously_selected_symptoms = st.session_state.get('selected_symptoms_list', [])

    with st.form("assessment_form"):
        st.subheader("Step 1 & 2: Initial Observation", divider='gray')
        st.markdown("**Step 1: Select all observed physical signs**")
        selected_signs = [sign for sign in SIGNS_TO_LOOK_FOR if st.checkbox(sign, key=f"sign_{sign}", value=(sign in previously_selected_signs))]
        
        st.markdown("**Step 2: Select all reported symptoms**")
        selected_symptoms = [symptom for symptom in SYMPTOMS_TO_ASK_FOR if st.checkbox(symptom, key=f"symptom_{symptom}", value=(symptom in previously_selected_symptoms))]

        st.subheader("Step 3 & 4: Testing and Compliance", divider='gray')
        hb_value = st.number_input("Enter Hemoglobin (Hb) value (g/dL):", min_value=2.0, max_value=20.0, value=st.session_state.get('hb_value'), step=0.1, placeholder="Enter value...")
        ifa_compliance_radio = st.radio("Is the patient consuming Iron-Folic Acid(IFA) tablets?", ("Yes", "No"), key="ifa_compliance", horizontal=True, index=st.session_state.get('ifa_compliance_index'))
        st.info("IFA (Iron-Folic Acid) tablets are standard supplements for preventing and treating anemia.", icon="ℹ️")
        
        gestational_age = None
        if is_pregnant:
            gestational_age = st.number_input("What is the Gestational Age (in weeks) of the patient?:", min_value=1, max_value=45, value=st.session_state.get('gestational_age', 12), step=1)
            st.info("This is the number of weeks the patient has been pregnant.", icon="ℹ️")

        diet_radio = st.radio("Dietary Preference:", ("Vegetarian", "Non-Vegetarian"), key="diet", index=st.session_state.get('diet_index'), horizontal=True)

        ask_saheli_submitted = st.form_submit_button("Ask Saheli")

        if ask_saheli_submitted:
            if not all([diet_radio, ifa_compliance_radio]) or hb_value is None:
                st.error("Please fill in all remaining fields.")
                return

            st.session_state['hb_value'] = hb_value
            st.session_state['ifa_compliance_index'] = 0 if ifa_compliance_radio == "Yes" else 1
            st.session_state['diet_index'] = 0 if diet_radio == "Vegetarian" else 1
            if is_pregnant:
                st.session_state['gestational_age'] = gestational_age
            st.session_state['selected_signs_list'] = selected_signs
            st.session_state['selected_symptoms_list'] = selected_symptoms

            st.session_state.patient_data = {
                'Name': st.session_state.get('name'),
                'Age': st.session_state.get('age'),
                #'Pregnant': st.session_state.get('is_pregnant'),
                'Pregnant': 'Yes' if st.session_state.get('is_pregnant_index', 1) == 0 else 'No',
                'Observed Signs': selected_signs if selected_signs else "None",
                'Reported Symptoms': selected_symptoms if selected_symptoms else "None",
                'Haemoglobin Value (g/dL)': hb_value,
                'IFA Compliance': ifa_compliance_radio,
                'Dietary Preference': diet_radio
            }
            if is_pregnant:
                st.session_state.patient_data['Gestational Age (weeks)'] = gestational_age
            
            st.session_state.run_api_call = True
            st.rerun()

# --- Multimodal RAG Functions ---
async def rewrite_query(user_query, bearer_token):
    """Rewrites the user's query to be more semantically meaningful."""
    headers = {"Authorization": bearer_token, "Content-Type": "application/json"}
    prompt = f"""A user has provided the following query for a document search. The documents are related to healthcare.
    Your task is to rewrite the query to be more semantically meaningful and expand any abbreviations. 
    For example, if the user asks about 'managing high sugar', rewrite it to 'management of hyperglycemia or high blood sugar levels' 
    or if the user writes 'IFA' in the input, expand it as 'Iron and Folic acid (IFA)' i.e keep the abbreviation as well in brackets.
    Original Query: "{user_query}"
    Rewrite the query to be more specific and clear for a vector database search. Return ONLY the rewritten query."""
    payload = {"model": MULTIMODAL_MODEL_ID, "messages": [{"role": "user", "content": prompt}]}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(LLM_API_URL, headers=headers, json=payload, timeout=60) as response:
                if response.status == 200:
                    result = await response.json()
                    rewritten = result.get('choices', [{}])[0].get('message', {}).get('content', '').strip()
                    return rewritten
                else:
                    return user_query
    except Exception:
        return user_query

async def get_answer_from_context(session, payload, source_name, bearer_token):
    """Helper function to get an answer from the LLM for a single context (image or text)."""
    headers = {"Authorization": bearer_token, "Content-Type": "application/json"}
    try:
        async with session.post(LLM_API_URL, headers=headers, json=payload, timeout=300) as response:
            if response.status == 200:
                result = await response.json()
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                return f"Insight from {source_name}:\n{content.strip()}"
            else:
                error_text = await response.text()
                return f"Insight from {source_name}: Could not get a specific answer (HTTP {response.status} - {error_text})."
    except Exception as e:
        return f"Insight from {source_name}: An error occurred ({e})."


async def answer_query_with_rag(query, vector_store, embedder, bearer_token, final_prompt_template, k=5, myths_context=""):
    """Performs RAG to answer a user query, handling both PDF and CSV sources.
    
    Args:
        query: User query string
        vector_store: Chroma vector store
        embedder: Embedding function
        bearer_token: API bearer token
        final_prompt_template: Template string for final prompt with {query}, {combined_context}, {sources}, and optionally {myths_context}
        k: Number of results to retrieve
        myths_context: Optional formatted string of relevant myths and misconceptions
    """
    query_embedding = embedder.embed_query(query)
    
    # Chroma in Langchain uses a different method signature
    results = vector_store.similarity_search_by_vector_with_relevance_scores(query_embedding, k=k)

    if not results:
        return "I could not find any relevant information in the document to answer your question."

    headers = {"Authorization": bearer_token, "Content-Type": "application/json"}

    async with aiohttp.ClientSession() as session:
        tasks = []
        for doc, _ in results:
            meta = doc.metadata
            filename = meta.get('file_name', 'Unknown File')
            
            if 'page_num' in meta:
                page_num = meta['page_num']
                source_name = f"{filename}_page_{page_num}"
                base64_image = meta['image_base64']
                prompt = f"""Based on the content of this image (from {source_name}), assess its relevancy to the following question: '{query}'
                If the question is answerable from the given context, formulate a proper and detailed answer.
                If the context is irrelevant, state that it does not provide sufficient information."""
                payload = {"model": MULTIMODAL_MODEL_ID, "messages": [{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                ]}]}
            else:
                source_name = filename
                csv_content = doc.page_content
                prompt = f"""Based on the content of this CSV file ({source_name}), assess its relevancy to the following question: '{query}'
                The following is the content of the CSV file:\n\n{csv_content}\n\n
                If the question is answerable from the given context, formulate a proper and detailed answer.
                If the context is irrelevant, state that it does not provide sufficient information."""
                payload = {"model": MULTIMODAL_MODEL_ID, "messages": [{"role": "user", "content": prompt}]}
            
            tasks.append(get_answer_from_context(session, payload, source_name, bearer_token))

        contextual_answers = await asyncio.gather(*tasks)

    combined_context = "\n\n---\n\n".join(contextual_answers)
    
    source_names = [f"{res[0].metadata.get('file_name', 'N/A')}_page_{res[0].metadata.get('page_num', 'N/A')}" if 'page_num' in res[0].metadata else res[0].metadata.get('file_name', 'N/A') for res in results]
    
    # Format final prompt with myths context if provided
    if myths_context:
        final_prompt = final_prompt_template.format(
            query=query,
            combined_context=combined_context,
            sources=", ".join(source_names),
            myths_context=myths_context
        )
    else:
        # Handle templates that don't have myths_context placeholder
        try:
            final_prompt = final_prompt_template.format(
                query=query,
                combined_context=combined_context,
                sources=", ".join(source_names),
                myths_context=""
            )
        except KeyError:
            # Template doesn't have myths_context, use original format
            final_prompt = final_prompt_template.format(
                query=query,
                combined_context=combined_context,
                sources=", ".join(source_names)
            )
    
    final_payload = {"model": MULTIMODAL_MODEL_ID, "messages": [{"role": "user", "content": final_prompt}]}
    response = requests.post(LLM_API_URL, headers=headers, json=final_payload)
    if response.status_code == 200:
        return response.json()['choices'][0]['message']['content']
    else:
        return "Sorry, I was unable to synthesize a final answer."


# --- Tamil Helper Functions ---

def get_anemia_grade_ta(hb_value, is_pregnant):
    """ஹீமோகுளோபின் மதிப்பு மற்றும் கர்ப்ப நிலையின் அடிப்படையில் இரத்த சோகை தரத்தை தீர்மானிக்கிறது."""
    if is_pregnant:
        if hb_value >= 11.0: return "சாதாரணமானது"
        elif 10.0 <= hb_value <= 10.9: return "லேசானது"
        elif 7.0 <= hb_value < 10.0: return "மிதமானது"
        else: return "கடுமையானது"
    else:
        if hb_value >= 12.0: return "சாதாரணமானது"
        elif 11.0 <= hb_value <= 11.9: return "லேசானது"
        elif 8.0 <= hb_value <= 10.9: return "மிதமானது"
        else: return "கடுமையானது"

def generate_and_play_audio_ta(tamil_text, bearer_token):
    """தமிழ் உரைக்கு ஆடியோவை உருவாக்குகிறது."""
    headers = {"Authorization": bearer_token, "Content-Type": "application/json"}
    try:
        with st.spinner("ஒலியை உருவாக்குகிறது..."):
            tts_payload = {"modelName": "tts", "input_text": tamil_text, "input_language": "en", "input_speaker": "female"}
            audio_response = requests.post(TTS_API_URL, json=tts_payload, headers=headers)
            audio_response.raise_for_status()
            audio_output = audio_response.json().get("output")
            if audio_output:
                st.session_state.audio_player = base64.b64decode(audio_output)
            else:
                st.error("ஆடியோ வெளியீடு காணப்படவில்லை.")
    except Exception as e:
        st.error(f"ஆடியோவை உருவாக்க முடியவில்லை: {e}")

def transcribe_audio_ta(audio_data, bearer_token):
    """Sends audio data to the Krutrim API for Tamil transcription."""
    payload = {'lang_code': 'tam'}
    files = {'file': ('audio.wav', io.BytesIO(audio_data), 'audio/wav')}
    headers = {'Authorization': bearer_token}

    try:
        response = requests.post(STT_API_URL, headers=headers, data=payload, files=files, timeout=60)
        response.raise_for_status()
        result = response.json()
        if result.get("status") == "success":
            text_list = result.get("data", {}).get("text", [])
            if text_list:
                return text_list[0]
            else:
                st.warning("படியெடுத்தல் எந்த உரையையும் அளிக்கவில்லை.")
                return ""
        else:
            st.error(f"API பிழை: {result.get('message', 'அறியப்படாத பிழை')}")
            return ""
    except requests.exceptions.RequestException as e:
        st.error(f"படியெடுத்தல் கோரிக்கை தோல்வியடைந்தது: {e}")
        return ""
    except Exception as e:
        st.error(f"படியெடுத்தலின் போது எதிர்பாராத பிழை ஏற்பட்டது: {e}")
        return ""

def show_initial_info_form_ta():
    """ஆரம்ப நோயாளி விவரங்களுக்கான படிவத்தைக் காட்டுகிறது."""
    st.header("நோயாளி விவரங்கள்", divider='rainbow')
    with st.form("initial_info_form_ta"):
        name = st.text_input("நோயாளியின் பெயர்:", value=st.session_state.get('name', ''))
        age = st.number_input("நோயாளியின் வயது:", min_value=1, max_value=100, value=st.session_state.get('age', 25), step=1)
        st.radio("**நோயாளி கர்ப்பமாக இருக்கிறாரா?**", ("ஆம்", "இல்லை"), index=st.session_state.get('is_pregnant_index'), horizontal=True, key="is_pregnant")
        
        submitted = st.form_submit_button("தொடரவும்")
        if submitted:
            if not name or not st.session_state.is_pregnant:
                st.error("அனைத்து புலங்களையும் நிரப்பவும்.")
                return

            st.session_state['name'] = name
            st.session_state['age'] = age
            st.session_state['is_pregnant_index'] = 0 if st.session_state.is_pregnant == "ஆம்" else 1
            st.session_state.step = 'assessment'
            st.rerun()

def show_assessment_form_ta(is_pregnant):
    """விரிவான மதிப்பீட்டு படிவத்தைக் காட்டுகிறது."""
    patient_status_text = "கர்ப்பிணி" if is_pregnant else "கர்ப்பிணி அல்லாத"
    
    if st.button("⬅️ பின்செல்க"):
        st.session_state.step = 'initial_info'
        st.rerun()

    st.header(f"{patient_status_text} நோயாளிக்கான மதிப்பீடு", divider='rainbow')

    previously_selected_signs = st.session_state.get('selected_signs_list', [])
    previously_selected_symptoms = st.session_state.get('selected_symptoms_list', [])

    with st.form("assessment_form_ta"):
        st.subheader("படி 1 & 2: ஆரம்ப கண்காணிப்பு", divider='gray')
        st.markdown("**படி 1: காணப்பட்ட அனைத்து உடல் அறிகுறிகளையும் தேர்ந்தெடுக்கவும்**")
        selected_signs = [sign for sign in SIGNS_TO_LOOK_FOR_TA if st.checkbox(sign, key=f"sign_{sign}", value=(sign in previously_selected_signs))]
        
        st.markdown("**படி 2: தெரிவிக்கப்பட்ட அனைத்து அறிகுறிகளையும் தேர்ந்தெடுக்கவும்**")
        selected_symptoms = [symptom for symptom in SYMPTOMS_TO_ASK_FOR_TA if st.checkbox(symptom, key=f"symptom_{symptom}", value=(symptom in previously_selected_symptoms))]

        st.subheader("படி 3 & 4: சோதனை மற்றும் இணக்கம்", divider='gray')
        hb_value = st.number_input("ஹீமோகுளோபின் (Hb) மதிப்பை உள்ளிடவும் (g/dL):", min_value=2.0, max_value=20.0, value=st.session_state.get('hb_value'), step=0.1, placeholder="மதிப்பை உள்ளிடவும்...")
        ifa_compliance_radio = st.radio("நோயாளி இரும்பு-ஃபோலிக் அமிலம் (IFA) மாத்திரைகளை உட்கொள்கிறாரா?", ("ஆம்", "இல்லை"), key="ifa_compliance", horizontal=True, index=st.session_state.get('ifa_compliance_index'))
        st.info("IFA (இரும்பு-ஃபோலிக் அமிலம்) மாத்திரைகள் இரத்த சோகையைத் தடுக்கவும் சிகிச்சையளிக்கவும் நிலையான துணைப் பொருட்கள் ஆகும்.", icon="ℹ️")
        
        gestational_age = None
        if is_pregnant:
            gestational_age = st.number_input("நோயாளியின் கர்ப்பகால வயது (வாரங்களில்) என்ன?:", min_value=1, max_value=45, value=st.session_state.get('gestational_age', 12), step=1)
            st.info("இது நோயாளி கர்ப்பமாக இருக்கும் வாரங்களின் எண்ணிக்கை.", icon="ℹ️")

        diet_radio = st.radio("உணவு விருப்பம்:", ("சைவம்", "அசைவம்"), key="diet", index=st.session_state.get('diet_index'), horizontal=True)

        ask_saheli_submitted = st.form_submit_button("சஹேலியிடம் கேட்கவும்")

        if ask_saheli_submitted:
            if not all([diet_radio, ifa_compliance_radio]) or hb_value is None:
                st.error("மீதமுள்ள அனைத்து புலங்களையும் நிரப்பவும்.")
                return

            st.session_state['hb_value'] = hb_value
            st.session_state['ifa_compliance_index'] = 0 if ifa_compliance_radio == "ஆம்" else 1
            st.session_state['diet_index'] = 0 if diet_radio == "சைவம்" else 1
            if is_pregnant:
                st.session_state['gestational_age'] = gestational_age
            st.session_state['selected_signs_list'] = selected_signs
            st.session_state['selected_symptoms_list'] = selected_symptoms

            st.session_state.patient_data = {
                'பெயர்': st.session_state.get('name'),
                'வயது': st.session_state.get('age'),
                #'கர்ப்பிணி': st.session_state.get('is_pregnant'),
                'கர்ப்பிணி': 'ஆம்' if st.session_state.get('is_pregnant_index', 1) == 0 else 'இல்லை',
                'காணப்பட்ட அறிகுறிகள்': selected_signs if selected_signs else "ஏதுமில்லை",
                'தெரிவிக்கப்பட்ட அறிகுறிகள்': selected_symptoms if selected_symptoms else "ஏதுமில்லை",
                'ஹீமோகுளோபின் மதிப்பு (g/dL)': hb_value,
                'IFA இணக்கம்': ifa_compliance_radio,
                'உணவு விருப்பம்': diet_radio
            }
            if is_pregnant:
                st.session_state.patient_data['கர்ப்பகால வயது (வாரங்கள்)'] = gestational_age
            
            st.session_state.run_api_call = True
            st.rerun()
