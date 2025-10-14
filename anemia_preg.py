"""
Anemia Treatment Protocol for Pregnant Women
Standard Treatment Protocol for detection and Management of Anemia in Pregnant Women
"""

ANEMIA_PROTOCOLS = {
    "normal": {
        "hb_range": (11.0, float('inf')),
        "hb_display": "> 11 gm/dl",
        "grade": "Normal",
        "gestation": "After completion of First Trimester",
        "ifa_compliance": "Yes/Good",
        "treatment": {
            "deworming": "One tablet of 400mg Albendazole (before starting IFA)",
            "ifa_dosage": "One tablet of IFA daily (60 mg elemental iron + 500 mcg Folic acid)",
            "duration": "180 days",
            "type": "Prophylaxis (preventive)"
        },
        "follow_up": "Every month",
        "additional_actions": None,
        "dietary_advice": {
            "timing": [
                "Take IFA tablets preferably about one hour after major meals to prevent side effects like nausea",
                "If side effects occur, take IFA supplements after dinner and before sleeping"
            ],
            "consumption_tips": [
                "Consume IFA with foods rich in vitamin C like nimbu-paani, amla (Indian gooseberry) for better iron absorption",
                "Do not drink tea or coffee within an hour of consuming IFA as it reduces iron absorption",
                "Do not consume iron and calcium tablets together - maintain at least 2 hours interval"
            ],
            "iron_rich_foods": {
                "non_veg": ["Meat", "Fish", "Egg", "Poultry"],
                "veg": [
                    "Green leafy vegetables (mustard, fenugreek/methi, bathua, amaranth leaves, radish leaves)",
                    "Whole pulses (Bengal gram whole, horse gram whole)",
                    "Cereals (whole wheat flour, bajra, ragi, jowar)"
                ]
            },
            "vitamin_c_foods": {
                "fruits": ["Gooseberry", "Guava", "Lemon", "Orange", "Raw mango"],
                "vegetables": ["Drumstick leaves", "Amaranth leaves", "Capsicum"],
                "other": ["Sprouts"]
            }
        }
    },
    
    "mild": {
        "hb_range": (10.0, 10.9),
        "hb_display": "10 to 10.9 gm/dl",
        "grade": "Mild",
        "gestation": "< 34 weeks of gestation",
        "ifa_compliance": "Yes/Good",
        "treatment": {
            "ifa_dosage": "Two tablets of IFA daily (Each tablet: 60 mg elemental iron + 500 mcg Folic acid)",
            "type": "Treatment"
        },
        "follow_up": "After one month",
        "additional_actions": {
            "after_followup": [
                {
                    "condition": "Hb levels return to normal (≥11 g/dl)",
                    "action": "Resume prophylaxis with one IFA tablet daily"
                },
                {
                    "condition": "Hb levels improving (>1 gm/dl increase)",
                    "action": "Continue IFA tablets and check Hb after two months"
                },
                {
                    "condition": "No improvement or <1 gm/dl improvement",
                    "action": "Refer to First Referral Unit/District Hospital for further investigations"
                }
            ]
        },
        "dietary_advice": {
            "consumption_tips": [
                "Consume IFA with foods rich in vitamin C like nimbu-paani, amla for better iron absorption",
                "Do not drink tea or coffee within an hour of consuming IFA",
                "Do not consume iron and calcium tablets together - maintain at least 2 hours interval"
            ],
            "iron_rich_foods": {
                "non_veg": ["Meat", "Fish", "Egg", "Poultry"],
                "veg": [
                    "Green leafy vegetables (mustard, fenugreek/methi, bathua, amaranth leaves, radish leaves)",
                    "Whole pulses (Bengal gram whole, horse gram whole)",
                    "Cereals (whole wheat flour, bajra, ragi, jowar)"
                ]
            },
            "vitamin_c_foods": {
                "fruits": ["Gooseberry", "Guava", "Lemon", "Orange", "Raw mango"],
                "vegetables": ["Drumstick leaves", "Amaranth leaves", "Capsicum"],
                "other": ["Sprouts"]
            }
        }
    },
    
    "moderate": {
        "hb_range": (7.0, 9.9),
        "hb_display": "7.0 to 9.9 gm/dl",
        "grade": "Moderate",
        "gestation": "< 34 weeks of gestation",
        "ifa_compliance": ["Yes/Good", "No/Poor"],
        "treatment": {
            "ifa_dosage": "Two tablets of IFA daily (Each tablet: 60 mg elemental iron + 500 mcg Folic acid)",
            "type": "Intensive Treatment"
        },
        "follow_up": "After one month",
        "additional_actions": {
            "after_followup": [
                {
                    "condition": "Hb levels improving (>2 gm/dl increase) and compliance good",
                    "action": "Continue treatment and check Hb after one more month"
                },
                {
                    "condition": "Hb levels improving but <2 gm/dl increase OR poor compliance",
                    "action": "Refer to First Referral Unit/District Hospital for further investigations and parenteral iron therapy"
                },
                {
                    "condition": "No improvement in Hb levels",
                    "action": "Immediate referral for further investigations and parenteral therapy"
                }
            ],
            "special_cases": [
                {
                    "condition": "≥34 weeks gestation with Hb 7-9.9 g/dl",
                    "action": "Immediate referral to District Hospital regardless of IFA compliance"
                }
            ]
        },
        "dietary_advice": {
            "consumption_tips": [
                "Consume IFA with foods rich in vitamin C for better absorption",
                "Avoid tea/coffee within an hour of IFA",
                "Maintain 2-hour gap between iron and calcium supplements"
            ],
            "iron_rich_foods": {
                "non_veg": ["Meat", "Fish", "Egg", "Poultry"],
                "veg": [
                    "Green leafy vegetables",
                    "Whole pulses",
                    "Cereals (whole wheat flour, bajra, ragi, jowar)"
                ]
            },
            "vitamin_c_foods": {
                "fruits": ["Gooseberry", "Guava", "Lemon", "Orange"],
                "vegetables": ["Drumstick leaves", "Amaranth leaves", "Capsicum"],
                "other": ["Sprouts"]
            }
        }
    },
    
    "severe": {
        "hb_range": (5.0, 6.9),
        "hb_display": "5 to 6.9 gm/dl",
        "grade": "Severe",
        "gestation": "Any",
        "ifa_compliance": "Any",
        "treatment": {
            "action": "IMMEDIATE REFERRAL",
            "location": "District Hospital/Medical College",
            "note": "Requires parenteral iron therapy or blood transfusion"
        },
        "follow_up": "As per hospital protocol",
        "additional_actions": {
            "emergency": [
                "Stabilize patient",
                "Arrange immediate transport to tertiary care",
                "Blood transfusion may be required",
                "Injectable iron therapy"
            ]
        },
        "dietary_advice": {
            "note": "Dietary advice alone insufficient - medical intervention required",
            "supportive": "Continue iron-rich diet alongside medical treatment"
        }
    },
    
    "very_severe": {
        "hb_range": (0, 4.9),
        "hb_display": "Less than 5 gm/dl",
        "grade": "Very Severe",
        "gestation": "Any",
        "ifa_compliance": "Any",
        "treatment": {
            "action": "EMERGENCY REFERRAL",
            "location": "District Hospital/Medical College (Tertiary Care)",
            "priority": "CRITICAL - Immediate action required",
            "note": "Life-threatening condition requiring blood transfusion"
        },
        "follow_up": "Critical care monitoring",
        "additional_actions": {
            "emergency": [
                "Immediate stabilization required",
                "Emergency blood transfusion",
                "Intensive monitoring",
                "Investigate underlying cause",
                "May require ICU care"
            ]
        },
        "dietary_advice": {
            "note": "Emergency medical intervention required - diet is secondary"
        }
    }
}


def get_anemia_category(hb_value):
    """
    Get anemia category based on hemoglobin value
    
    Args:
        hb_value (float): Hemoglobin value in g/dL
        
    Returns:
        tuple: (category_name, protocol_dict) or (None, None) if invalid
    """
    if hb_value is None or hb_value < 0:
        return None, None
    
    for category, protocol in ANEMIA_PROTOCOLS.items():
        min_hb, max_hb = protocol["hb_range"]
        if min_hb <= hb_value <= max_hb:
            return category, protocol
    
    return None, None


def get_treatment_recommendation(hb_value, ifa_compliance, dietary_preference, gestation_weeks=None):
    """
    Get complete treatment recommendation based on patient data
    
    Args:
        hb_value (float): Hemoglobin value in g/dL
        ifa_compliance (str): "Yes/Good" or "No/Poor"
        dietary_preference (str): "Vegetarian" or "Non-Vegetarian"
        gestation_weeks (int, optional): Weeks of gestation
        
    Returns:
        dict: Complete treatment recommendation
    """
    category, protocol = get_anemia_category(hb_value)
    
    if not protocol:
        return {
            "error": "Invalid hemoglobin value",
            "recommendation": "Please check the Hb value and try again"
        }
    
    recommendation = {
        "category": category,
        "grade": protocol["grade"],
        "hb_display": protocol["hb_display"],
        "severity": category,
        "treatment": protocol["treatment"],
        "follow_up": protocol["follow_up"]
    }
    
    # Add dietary advice based on preference
    if "dietary_advice" in protocol and protocol["dietary_advice"]:
        dietary = protocol["dietary_advice"].copy()
        
        # Customize based on dietary preference
        if "iron_rich_foods" in dietary:
            if dietary_preference.lower() == "vegetarian":
                dietary["recommended_foods"] = dietary["iron_rich_foods"]["veg"]
            else:
                dietary["recommended_foods"] = (
                    dietary["iron_rich_foods"]["non_veg"] + 
                    dietary["iron_rich_foods"]["veg"]
                )
        
        recommendation["dietary_advice"] = dietary
    
    # Add additional actions if present
    if protocol.get("additional_actions"):
        recommendation["additional_actions"] = protocol["additional_actions"]
    
    # Check for special conditions
    if category == "moderate" and gestation_weeks and gestation_weeks >= 34:
        recommendation["urgent_note"] = "IMMEDIATE REFERRAL REQUIRED - Gestation ≥34 weeks with moderate anemia"
    
    if category in ["severe", "very_severe"]:
        recommendation["urgent_note"] = "EMERGENCY REFERRAL REQUIRED"
    
    return recommendation


def format_recommendation_text(recommendation):
    """
    Format recommendation as readable text for display
    
    Args:
        recommendation (dict): Recommendation from get_treatment_recommendation()
        
    Returns:
        str: Formatted text
    """
    if "error" in recommendation:
        return recommendation["recommendation"]
    
    text = f"## Anemia Grade: {recommendation['grade']}\n"
    text += f"**Hemoglobin Level:** {recommendation['hb_display']}\n\n"
    
    # Treatment
    text += "### Treatment:\n"
    treatment = recommendation['treatment']
    for key, value in treatment.items():
        if value:
            text += f"- **{key.replace('_', ' ').title()}:** {value}\n"
    text += f"\n**Follow-up:** {recommendation['follow_up']}\n\n"
    
    # Urgent notes
    if "urgent_note" in recommendation:
        text += f"⚠️ **{recommendation['urgent_note']}**\n\n"
    
    # Additional actions
    if "additional_actions" in recommendation:
        text += "### Additional Actions:\n"
        actions = recommendation['additional_actions']
        if isinstance(actions, dict):
            for key, value in actions.items():
                if isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            text += f"- If {item.get('condition', '')}: {item.get('action', '')}\n"
                        else:
                            text += f"- {item}\n"
        text += "\n"
    
    # Dietary advice
    if "dietary_advice" in recommendation:
        dietary = recommendation['dietary_advice']
        if "note" in dietary:
            text += f"**Note:** {dietary['note']}\n\n"
        elif "recommended_foods" in dietary:
            text += "### Dietary Recommendations:\n"
            text += "**Iron-rich foods to include:**\n"
            for food in dietary['recommended_foods']:
                text += f"- {food}\n"
            
            if "vitamin_c_foods" in dietary:
                text += "\n**Vitamin C-rich foods (helps iron absorption):**\n"
                for category, foods in dietary['vitamin_c_foods'].items():
                    text += f"- {category.title()}: {', '.join(foods)}\n"
            
            if "consumption_tips" in dietary:
                text += "\n**Important Tips:**\n"
                for tip in dietary['consumption_tips']:
                    text += f"- {tip}\n"
    
    return text


# Example usage
if __name__ == "__main__":
    # Test cases
    test_cases = [
        (12.5, "Yes", "Non-Vegetarian"),
        (10.5, "Yes", "Vegetarian"),
        (8.0, "No", "Non-Vegetarian"),
        (6.0, "Yes", "Vegetarian"),
        (4.5, "No", "Non-Vegetarian")
    ]
    
    print("=" * 60)
    print("ANEMIA TREATMENT PROTOCOL - TEST CASES")
    print("=" * 60)
    
    for hb, compliance, diet in test_cases:
        print(f"\n{'='*60}")
        print(f"Hb: {hb} g/dL | Compliance: {compliance} | Diet: {diet}")
        print('='*60)
        
        recommendation = get_treatment_recommendation(hb, compliance, diet)
        print(format_recommendation_text(recommendation))