"""
Diabetes Screening and Management Protocols
Based on MTM Guidelines Tamil Nadu for General Population and Pregnant Women
"""

# Risk Score Calculation for Age < 30
def calculate_diabetes_risk_score(age, gender, has_gestational_diabetes_history=False):
    """
    Calculate diabetes risk score for individuals under 30 years.
    
    Args:
        age (int): Age in years
        gender (str): "Male" or "Female"
        has_gestational_diabetes_history (bool): For females, history of GDM
    
    Returns:
        int: Risk score
    """
    score = 0
    
    # Age scoring
    if age < 35:
        score += 0
    elif 35 <= age < 50:
        score += 3
    else:  # age >= 50
        score += 5
    
    # Gender and GDM history
    if gender.lower() == "female" and has_gestational_diabetes_history:
        score += 3
    
    return score

def get_rbs_interpretation_general(rbs_value, has_symptoms, has_diabetes=False):
    """
    Interpret RBS results for general population.
    
    Args:
        rbs_value (float): Random Blood Sugar in mg/dL
        has_symptoms (bool): Whether patient has diabetes symptoms
        has_diabetes (bool): Whether patient has pre-existing diabetes
    
    Returns:
        dict: Interpretation and recommendations
    """
    if has_diabetes:
        # For known diabetics - checking control
        if rbs_value < 70:
            return {
                "interpretation": "Hypoglycemia (Low Blood Sugar)",
                "category": "hypoglycemia",
                "severity": "urgent",
                "action": "IMMEDIATE ACTION REQUIRED",
                "advice": "Administer glucose immediately and refer to PHC/CHC"
            }
        elif 70 <= rbs_value <= 140:
            return {
                "interpretation": "Adequately Controlled Diabetes",
                "category": "controlled",
                "severity": "stable",
                "action": "Continue current management",
                "advice": "Lifestyle modification and regular medication"
            }
        else:  # > 140
            return {
                "interpretation": "Poorly Controlled Diabetes",
                "category": "poorly_controlled",
                "severity": "needs_attention",
                "action": "Refer to PHC/CHC for treatment adjustment",
                "advice": "Review medication and lifestyle modifications"
            }
    else:
        # For screening (no known diabetes)
        if rbs_value < 140:
            return {
                "interpretation": "Normal Blood Sugar",
                "category": "normal",
                "severity": "normal",
                "action": "Continue healthy lifestyle",
                "advice": "Annual screening recommended"
            }
        elif 140 <= rbs_value < 200:
            return {
                "interpretation": "Impaired Glucose Level (Pre-diabetes)",
                "category": "prediabetes",
                "severity": "warning",
                "action": "Refer to PHC/CHC for confirmatory tests",
                "advice": "Intensive lifestyle modifications required"
            }
        else:  # >= 200
            if has_symptoms:
                return {
                    "interpretation": "Suggestive of Diabetes",
                    "category": "diabetes_suspected",
                    "severity": "urgent",
                    "action": "REFER to PHC/CHC immediately for diagnosis",
                    "advice": "Confirmatory tests required"
                }
            else:
                return {
                    "interpretation": "Elevated Blood Sugar (repeat test needed)",
                    "category": "elevated",
                    "severity": "warning",
                    "action": "Refer to PHC/CHC for repeat testing",
                    "advice": "Confirmatory tests required"
                }

def get_rbs_interpretation_pregnant(rbs_value, fasting_status, gestational_weeks, has_diabetes=False):
    """
    Interpret blood sugar results for pregnant women.
    
    Args:
        rbs_value (float): Blood sugar value in mg/dL
        fasting_status (str): "fasting" or "random"
        gestational_weeks (int): Weeks of gestation
        has_diabetes (bool): Pre-existing diabetes
    
    Returns:
        dict: Interpretation and recommendations
    """
    if has_diabetes:
        # Pre-existing diabetes in pregnancy
        if fasting_status == "fasting":
            if rbs_value > 95:
                return {
                    "interpretation": "Uncontrolled Diabetes in Pregnancy",
                    "category": "uncontrolled",
                    "severity": "high_risk",
                    "action": "IMMEDIATE referral to FRU/Medical College",
                    "advice": "High-risk pregnancy - needs specialist care"
                }
            else:
                return {
                    "interpretation": "Controlled Diabetes in Pregnancy",
                    "category": "controlled",
                    "severity": "moderate_risk",
                    "action": "Continue monitoring at FRU",
                    "advice": "Regular antenatal checkups required"
                }
        else:  # random
            if rbs_value > 120:
                return {
                    "interpretation": "Uncontrolled Diabetes in Pregnancy",
                    "category": "uncontrolled",
                    "severity": "high_risk",
                    "action": "IMMEDIATE referral to FRU/Medical College",
                    "advice": "High-risk pregnancy - needs specialist care"
                }
            else:
                return {
                    "interpretation": "Controlled Diabetes in Pregnancy",
                    "category": "controlled",
                    "severity": "moderate_risk",
                    "action": "Continue monitoring at FRU",
                    "advice": "Regular antenatal checkups required"
                }
    else:
        # Screening for GDM
        if gestational_weeks < 12:
            # First trimester
            if rbs_value >= 92:
                return {
                    "interpretation": "Possible Gestational Diabetes",
                    "category": "gdm_suspected",
                    "severity": "needs_testing",
                    "action": "Refer to FRU for confirmatory tests (FBS/OGTT)",
                    "advice": "GDM screening required"
                }
            else:
                return {
                    "interpretation": "Normal - Continue monitoring",
                    "category": "normal",
                    "severity": "normal",
                    "action": "Screen again at 24-28 weeks",
                    "advice": "Regular antenatal care"
                }
        else:
            # Second/Third trimester
            if rbs_value >= 140:
                return {
                    "interpretation": "Possible Gestational Diabetes",
                    "category": "gdm_suspected",
                    "severity": "needs_testing",
                    "action": "Refer to FRU for confirmatory tests (OGTT)",
                    "advice": "GDM screening required"
                }
            else:
                return {
                    "interpretation": "Normal Blood Sugar",
                    "category": "normal",
                    "severity": "normal",
                    "action": "Continue regular antenatal care",
                    "advice": "Healthy lifestyle"
                }

DIABETES_SYMPTOMS = [
    "Increased thirst",
    "Frequent urination",
    "Increased hunger",
    "Unexplained weight loss",
    "Fatigue",
    "Blurred vision",
    "Slow-healing sores",
    "Frequent infections"
]

DIABETES_SYMPTOMS_TA = [
    "அதிக தாகம்",
    "அடிக்கடி சிறுநீர் கழித்தல்",
    "அதிக பசி",
    "விளக்கமில்லாத எடை இழப்பு",
    "களைப்பு",
    "மங்கலான பார்வை",
    "மெதுவாக குணமாகும் புண்கள்",
    "அடிக்கடி தொற்றுகள்"
]

LIFESTYLE_MODIFICATIONS = {
    "diet": {
        "en": [
            "Have 3 major meals a day (breakfast, lunch, dinner) and 2-3 snacks",
            "Increase fiber-rich foods: seasonal fruits, vegetables, whole grains, whole pulses",
            "Reduce refined carbohydrates (white rice, maida, sugar)",
            "Include protein in every meal",
            "Limit oil consumption to 3-4 teaspoons per person per day",
            "Avoid sugar-sweetened beverages",
            "Drink adequate water (8-10 glasses daily)"
        ],
        "ta": [
            "நாளொன்றுக்கு 3 முக்கிய உணவுகள் (காலை, மதியம், இரவு) மற்றும் 2-3 சிற்றுண்டிகள்",
            "நார்ச்சத்து நிறைந்த உணவுகளை அதிகரிக்கவும்: பழங்கள், காய்கறிகள், முழு தானியங்கள்",
            "சுத்திகரிக்கப்பட்ட கார்போஹைட்ரேட்டுகளை குறைக்கவும்",
            "ஒவ்வொரு உணவிலும் புரதத்தை சேர்க்கவும்",
            "எண்ணெய் நுகர்வை ஒரு நபருக்கு நாளொன்றுக்கு 3-4 தேக்கரண்டிகளாக வரம்பிடவும்",
            "சர்க்கரை சேர்க்கப்பட்ட பானங்களை தவிர்க்கவும்"
        ]
    },
    "exercise": {
        "en": [
            "At least 150 minutes of moderate physical activity per week",
            "30 minutes of brisk walking daily (5 days a week)",
            "Include strength training exercises twice a week",
            "Reduce sedentary time - take breaks every hour"
        ],
        "ta": [
            "வாரத்திற்கு குறைந்தது 150 நிமிட மிதமான உடல் செயல்பாடு",
            "தினமும் 30 நிமிட வேக நடைப்பயிற்சி",
            "வாரத்திற்கு இரண்டு முறை பலப் பயிற்சிகளை சேர்க்கவும்",
            "உட்கார்ந்திருக்கும் நேரத்தை குறைக்கவும்"
        ]
    },
    "monitoring": {
        "en": [
            "Regular blood sugar monitoring as advised",
            "Maintain a health diary",
            "Regular follow-up visits to PHC/CHC",
            "Attend patient support group meetings monthly"
        ],
        "ta": [
            "ஆலோசிக்கப்பட்டபடி வழக்கமான இரத்த சர்க்கரை கண்காணிப்பு",
            "சுகாதார நாட்குறிப்பை பராமரிக்கவும்",
            "PHC/CHC க்கு வழக்கமான பின்தொடர்தல் வருகைகள்"
        ]
    }
}

def get_comprehensive_diabetes_recommendation(
    age,
    gender,
    is_pregnant,
    has_diabetes,
    rbs_value,
    has_symptoms,
    gestational_weeks=None,
    fasting_status="random",
    has_gdm_history=False,
    language="en"
):
    """
    Get comprehensive diabetes management recommendation.
    
    Returns:
        dict: Complete recommendation with interpretation, actions, and lifestyle advice
    """
    recommendation = {
        "age": age,
        "gender": gender,
        "is_pregnant": is_pregnant,
        "has_diabetes": has_diabetes
    }
    
    # Calculate risk score for under 30 without symptoms
    if age < 30 and not has_diabetes:
        risk_score = calculate_diabetes_risk_score(age, gender, has_gdm_history)
        recommendation["risk_score"] = risk_score
        
        if risk_score <= 5 and not has_symptoms:
            recommendation["screening_needed"] = False
            recommendation["advice"] = "Low risk - maintain healthy lifestyle, screen annually"
            return recommendation
        else:
            recommendation["screening_needed"] = True
    
    # Get interpretation based on patient type
    if is_pregnant:
        interpretation = get_rbs_interpretation_pregnant(
            rbs_value, fasting_status, gestational_weeks or 12, has_diabetes
        )
    else:
        interpretation = get_rbs_interpretation_general(
            rbs_value, has_symptoms, has_diabetes
        )
    
    recommendation.update(interpretation)
    recommendation["lifestyle_modifications"] = LIFESTYLE_MODIFICATIONS
    recommendation["symptoms_checked"] = DIABETES_SYMPTOMS if language == "en" else DIABETES_SYMPTOMS_TA
    
    return recommendation