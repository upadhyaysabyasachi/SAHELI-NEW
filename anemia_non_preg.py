"""
Anemia Treatment Protocol for Non-Pregnant Women (Reproductive Age Group)
Standard Treatment Protocol for detection and Management of Anemia in women of reproductive age group
"""

ANEMIA_PROTOCOLS_NONPREGNANT = {
    "normal": {
        "hb_range": (12.0, float('inf')),
        "hb_display": "> 12 gm/dl",
        "grade": "Normal",
        "treatment": {
            "deworming": "Bi-annual deworming (Albendazole 400mg)",
            "ifa_dosage": "Weekly IFA (60mg elemental iron + 500 mcg Folic acid)",
            "type": "Prophylaxis"
        },
        "follow_up": "As per routine check-up schedule",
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
        "hb_range": (11.0, 11.9),
        "hb_display": "11 to 11.9 gm/dl",
        "grade": "Mild",
        "treatment": {
            "ifa_dosage": "Two IFA tablets daily (Each tablet: 60 mg elemental iron + 500 mcg Folic acid)",
            "duration": "Three months",
            "type": "Treatment"
        },
        "follow_up": "After three months",
        "additional_actions": {
            "after_followup": [
                {
                    "condition": "Hb improves to normal level",
                    "action": "Provide prophylactic dose of one IFA tablet weekly"
                },
                {
                    "condition": "No improvement (continues in mild/moderate category)",
                    "action": "Refer to First Referral Unit (FRU)/District Hospital (DH) for further investigations"
                }
            ]
        },
        "dietary_advice": {
            "timing": [
                "Take IFA tablets preferably about one hour after major meals to prevent side effects like nausea",
                "If side effects occur, take IFA supplements after dinner and before sleeping"
            ],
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
        "hb_range": (8.0, 10.9),
        "hb_display": "8 to 10.9 gm/dl",
        "grade": "Moderate",
        "treatment": {
            "ifa_dosage": "Two IFA tablets daily (Each tablet: 60 mg elemental iron + 500 mcg Folic acid)",
            "duration": "Three months",
            "type": "Treatment"
        },
        "follow_up": "After three months",
        "additional_actions": {
            "after_followup": [
                {
                    "condition": "Hb improves to normal level",
                    "action": "Provide prophylactic dose of one IFA tablet weekly"
                },
                {
                    "condition": "No improvement (continues in mild/moderate category)",
                    "action": "Refer to First Referral Unit (FRU)/District Hospital (DH) for further investigations"
                }
            ]
        },
        "dietary_advice": {
            "timing": [
                "Take IFA tablets preferably about one hour after major meals to prevent side effects like nausea",
                "If side effects occur, take IFA supplements after dinner and before sleeping"
            ],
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
    
    "severe": {
        "hb_range": (0, 7.9),
        "hb_display": "Less than 8 gm/dl",
        "grade": "Severe",
        "treatment": {
            "action": "REFER TO HEALTH FACILITY",
            "therapy": "IV Iron sucrose / Blood transfusion",
            "type": "Hospital Treatment Required"
        },
        "follow_up": "As per the advice of the treating doctor",
        "additional_actions": {
            "emergency": [
                "Immediate referral to hospital",
                "Parenteral iron therapy (IV Iron sucrose) or blood transfusion required",
                "Hospital-based management necessary"
            ]
        },
        "dietary_advice": {
            "consumption_tips": [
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
            },
            "note": "Medical intervention is primary - dietary advice is supportive"
        }
    }
}


def get_anemia_category_nonpregnant(hb_value):
    """
    Get anemia category for non-pregnant women based on hemoglobin value
    
    Args:
        hb_value (float): Hemoglobin value in g/dL
        
    Returns:
        tuple: (category_name, protocol_dict) or (None, None) if invalid
    """
    if hb_value is None or hb_value < 0:
        return None, None
    
    for category, protocol in ANEMIA_PROTOCOLS_NONPREGNANT.items():
        min_hb, max_hb = protocol["hb_range"]
        if min_hb <= hb_value <= max_hb:
            return category, protocol
    
    return None, None


def get_treatment_recommendation_nonpregnant(hb_value, dietary_preference):
    """
    Get complete treatment recommendation for non-pregnant women based on patient data
    
    Args:
        hb_value (float): Hemoglobin value in g/dL
        dietary_preference (str): "Vegetarian" or "Non-Vegetarian"
        
    Returns:
        dict: Complete treatment recommendation
    """
    category, protocol = get_anemia_category_nonpregnant(hb_value)
    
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
    
    # Add urgent note for severe cases
    if category == "severe":
        recommendation["urgent_note"] = "IMMEDIATE HOSPITAL REFERRAL REQUIRED"
    
    return recommendation