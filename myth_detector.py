# myth_detector.py
# Functions for detecting relevant myths and misconceptions

from myths_data import get_all_myths_list, get_myths_by_category, get_all_myths
import re

# Keyword mapping for myth detection
MYTH_KEYWORDS = {
    "Pregnancy": [
        "pregnancy", "pregnant", "gestation", "miscarriage", "fetus", "baby",
        "papaya", "pineapple", "moringa", "drumstick", "guava", "blackberry",
        "custard apple", "jack fruit", "eat for two", "spicy food", "cold food",
        "cold drinks", "cold bath", "skin color", "iron tablets", "supplements",
        "prenatal vitamins", "cravings", "non-vegetarian", "eggs", "meat", "fish"
    ],
    "Anemia": [
        "anemia", "anaemia", "iron", "hemoglobin", "hb", "iron tablets",
        "dark skin", "skin color", "folic acid", "ifa"
    ],
    "Diabetes": [
        "diabetes", "diabetic", "blood sugar", "glucose", "obese", "obesity",
        "young", "old", "age"
    ],
    "Fortified Food": [
        "fortified", "fortified rice", "fortified food", "plastic", "synthetic"
    ],
    "Others": [
        "postnatal", "breastfeed", "breastfeeding", "head bath", "cold", "fever",
        "anganwadi", "warm", "soodu", "urinal infection", "green chilies"
    ]
}

# Tamil keywords (can be expanded)
MYTH_KEYWORDS_TA = {
    "கர்ப்பம்": [
        "கர்ப்பம்", "கர்ப்பிணி", "கர்ப்பகாலம்", "கருச்சிதைவு", "பப்பாளி", "அன்னாசி",
        "முருங்கை", "கொய்யா", "நாவல்", "சீதாப்பழம்", "பலாப்பழம்", "இரும்பு மாத்திரை"
    ],
    "இரத்த சோகை": [
        "இரத்த சோகை", "இரும்பு", "ஹீமோகுளோபின்", "இரும்பு மாத்திரை", "கருப்பு தோல்"
    ],
    "நீரிழிவு": [
        "நீரிழிவு", "சர்க்கரை", "வயது", "பருமன்"
    ],
    "பலப்படுத்தப்பட்ட உணவு": [
        "பலப்படுத்தப்பட்ட", "பலப்படுத்தப்பட்ட அரிசி", "பிளாஸ்டிக்"
    ],
    "மற்றவை": [
        "பிரசவத்திற்குப் பிறகு", "தாய்ப்பால்", "தலை குளிப்பு", "குளிர்", "காய்ச்சல்"
    ]
}

def detect_relevant_myths(query, conversation_history=None, language='en', max_myths=5):
    """
    Detect relevant myths based on query and conversation history.
    Uses keyword matching first, then returns relevant myths.
    
    Args:
        query: User query string
        conversation_history: List of previous messages (optional)
        language: 'en' or 'ta'
        max_myths: Maximum number of myths to return
    
    Returns:
        List of relevant myth dictionaries
    """
    if not query:
        return []
    
    # Combine query with conversation history for better context
    full_text = query.lower()
    if conversation_history:
        history_text = " ".join([
            msg.get('content', '') for msg in conversation_history[-5:] 
            if isinstance(msg, dict) and msg.get('role') in ['user', 'assistant']
        ]).lower()
        full_text = f"{full_text} {history_text}"
    
    # Get appropriate keywords and myths data
    keywords_map = MYTH_KEYWORDS if language == 'en' else MYTH_KEYWORDS_TA
    all_myths = get_all_myths_list(language)
    
    # Score myths based on keyword matches
    myth_scores = []
    for myth in all_myths:
        score = 0
        category = myth.get('category', '')
        myth_text = myth.get('myth', '').lower()
        
        # Check if category keywords match
        category_keywords = keywords_map.get(category, [])
        for keyword in category_keywords:
            if keyword.lower() in full_text:
                score += 2  # Category keyword match
        
        # Check if myth text keywords match
        myth_words = re.findall(r'\b\w+\b', myth_text)
        for word in myth_words:
            if len(word) > 3 and word in full_text:  # Only check words longer than 3 chars
                score += 1
        
        # Direct phrase match in query
        if any(word in query.lower() for word in myth_text.split()[:5]):  # First 5 words
            score += 3
        
        if score > 0:
            myth_scores.append((myth, score))
    
    # Sort by score and return top myths
    myth_scores.sort(key=lambda x: x[1], reverse=True)
    relevant_myths = [myth for myth, score in myth_scores[:max_myths]]
    
    return relevant_myths

def get_myths_by_category_keywords(category, language='en'):
    """Get myths for a category using category name or keywords."""
    myths_data = get_all_myths(language)
    
    # Try direct category match
    if category in myths_data:
        return myths_data[category]
    
    # Try category mapping for Tamil
    if language == 'ta':
        category_map = {
            "Pregnancy": "கர்ப்பம்",
            "Anemia": "இரத்த சோகை",
            "Diabetes": "நீரிழிவு",
            "Hypertension": "உயர் இரத்த அழுத்தம்",
            "Diet": "உணவு",
            "Fortified Food": "பலப்படுத்தப்பட்ட உணவு",
            "Healthcare System": "சுகாதார அமைப்பு",
            "Others": "மற்றவை"
        }
        tamil_category = category_map.get(category, category)
        if tamil_category in myths_data:
            return myths_data[tamil_category]
    
    return []

def format_myths_for_prompt(myths_list, language='en'):
    """
    Format myths for inclusion in prompts.
    
    Args:
        myths_list: List of myth dictionaries
        language: 'en' or 'ta'
    
    Returns:
        Formatted string of myths
    """
    if not myths_list:
        return ""
    
    if language == 'en':
        formatted = "**Relevant Myths and Misconceptions:**\n\n"
        for i, myth in enumerate(myths_list, 1):
            myth_text = myth.get('myth', '')
            category = myth.get('category', 'Unknown')
            formatted += f"{i}. **Category: {category}**\n"
            formatted += f"   Myth: {myth_text}\n\n"
    else:
        formatted = "**தொடர்புடைய புரிதல்கள் மற்றும் தவறான நம்பிக்கைகள்:**\n\n"
        for i, myth in enumerate(myths_list, 1):
            myth_text = myth.get('myth', '')
            category = myth.get('category', 'தெரியாதது')
            formatted += f"{i}. **வகை: {category}**\n"
            formatted += f"   புரிதல்: {myth_text}\n\n"
    
    return formatted

def detect_myths_from_patient_data(patient_data, language='en'):
    """
    Detect relevant myths based on patient data (pregnancy status, conditions, etc.).
    
    Args:
        patient_data: Dictionary with patient information
        language: 'en' or 'ta'
    
    Returns:
        List of relevant myth dictionaries
    """
    detected_myths = []
    
    # Check if patient is pregnant
    is_pregnant = False
    if language == 'en':
        is_pregnant = patient_data.get('Pregnant', '').lower() in ['yes', 'true']
    else:
        is_pregnant = patient_data.get('கர்ப்பிணி', '') == 'ஆம்'
    
    if is_pregnant:
        pregnancy_myths = get_myths_by_category('Pregnancy', language)
        detected_myths.extend(pregnancy_myths[:3])  # Top 3 pregnancy myths
    
    # Check for anemia-related myths
    hb_value = patient_data.get('Haemoglobin Value (g/dL)', None) or patient_data.get('ஹீமோகுளோபின் மதிப்பு (g/dL)', None)
    if hb_value:
        anemia_myths = get_myths_by_category('Anemia', language)
        detected_myths.extend(anemia_myths)
    
    # Check dietary preferences for relevant myths
    dietary_pref = patient_data.get('Dietary Preference', '') or patient_data.get('உணவு விருப்பம்', '')
    if dietary_pref:
        # Some myths relate to non-vegetarian food during pregnancy
        if is_pregnant and 'non' in str(dietary_pref).lower() or 'அசைவ' in str(dietary_pref):
            pregnancy_myths = get_myths_by_category('Pregnancy', language)
            non_veg_myths = [m for m in pregnancy_myths if 'non-vegetarian' in m.get('myth', '').lower() or 'meat' in m.get('myth', '').lower() or 'egg' in m.get('myth', '').lower()]
            detected_myths.extend(non_veg_myths)
    
    return detected_myths[:5]  # Return top 5 most relevant

