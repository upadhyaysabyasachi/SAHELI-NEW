import streamlit as st

def calculate_bmi(weight, height):
    if height > 0:
        height_m = height / 100
        return round(weight / (height_m ** 2), 2)
    return 0

def calculate_risk_score(gender, waist, bmi, family_hist, exercise_less, gdm_hist=False):
    score = 0
    # Gender
    if gender == "Male": score += 1
    
    # Family History
    if family_hist: score += 2
    
    # GDM (Females only)
    if gdm_hist: score += 1
    
    # Exercise (Less than 150 mins is risk)
    if exercise_less: score += 1
    
    # Waist
    if gender == "Male":
        if 90 < waist <= 100: score += 1
        elif waist > 100: score += 2
    else: # Female
        if 85 < waist <= 95: score += 1
        elif waist > 95: score += 2
        
    # BMI
    if 25 <= bmi < 30: score += 1
    elif bmi >= 30: score += 2
    
    return score

def render_diabetes_form():
    st.header("Diabetes Assessment")

    # --- Step 1: Demographics ---
    with st.container():
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Patient Name")
            age = st.number_input("Age", min_value=18, max_value=100, value=30)
        with col2:
            gender = st.radio("Gender", ["Female", "Male"], horizontal=True)
            
    is_pregnant = False
    if gender == "Female" and age < 50: # Reproductive age assumption
        is_pregnant = st.radio("Is the patient pregnant?", ["No", "Yes"], horizontal=True) == "Yes"

    # Store basic info in session state for the prompt later
    st.session_state['patient_info'] = {
        "name": name, "age": age, "gender": gender, "pregnant": is_pregnant
    }

    # --- Step 2: Branching Logic based on CSVs ---
    
    # === BRANCH A: PREGNANT (Source 1) ===
    if is_pregnant:
        st.subheader("Gestational Diabetes Protocol")
        trimester = st.selectbox("Gestational Period", ["1st Trimester (<12 wks)", "2nd Trimester (12-28 wks)", "3rd Trimester (>28 wks)"])
        existing_dm = st.radio("Known Pre-existing Diabetes?", ["No", "Yes"], horizontal=True)
        
        obs_values = {}
        if existing_dm == "Yes":
            st.warning("Check Compliance to Medicines")
            obs_values['fbs'] = st.number_input("Fasting Blood Sugar (mg/dl)", value=0.0)
            obs_values['ppbs'] = st.number_input("PPBS (2 hrs after food)", value=0.0)
            obs_values['compliance'] = st.radio("Taking medicines regularly?", ["Yes", "No"])
        else:
            st.info("Check OGTT (Oral Glucose Tolerance Test)")
            obs_values['ogtt_value'] = st.number_input("OGTT Value (mg/dl)", value=0.0)
            
        if st.button("Analyze Pregnancy Case"):
            return "pregnant", obs_values

    # === BRANCH B: GENERAL POPULATION (Source 2) ===
    else:
        # --- Scenario 3: Age 18-29 (Risk Scoring) ---
        if 18 <= age <= 29:
            st.subheader("Step 2: Risk Assessment Scoring (Age < 30)")
            
            c1, c2 = st.columns(2)
            with c1:
                weight = st.number_input("Weight (kg)", value=60.0)
                height = st.number_input("Height (cm)", value=160.0)
                bmi = calculate_bmi(weight, height)
                st.info(f"Calculated BMI: {bmi}")
                
                waist = st.number_input("Waist Circumference (cm)", value=80.0)
                
            with c2:
                fam_hist = st.radio("Family History of Diabetes?", ["No", "Yes"]) == "Yes"
                exercise = st.radio("Exercise < 150 mins/week?", ["No (I exercise enough)", "Yes (I exercise less)"]) == "Yes (I exercise less)"
                gdm_hist = False
                if gender == "Female":
                    gdm_hist = st.radio("History of GDM in previous pregnancy?", ["No", "Yes"]) == "Yes"

            risk_score = calculate_risk_score(gender, waist, bmi, fam_hist, exercise, gdm_hist)
            
            st.metric("Total Risk Score (Max 11)", f"{risk_score}")
            
            if risk_score > 5:
                st.error("High Risk (>5). Proceed to Blood Sugar Testing.")
                rbs = st.number_input("Random Blood Sugar (RBS)", value=0.0)
                if st.button("Analyze High Risk Case"):
                    return "young_adult_risk", {"score": risk_score, "rbs": rbs}
            else:
                st.success("Low Risk. Re-evaluate in 1 year.")
                return None, None

        # --- Scenario 1 & 2: Age 30+ ---
        else:
            st.subheader("Step 2: Clinical Assessment (Age 30+)")
            pre_existing = st.radio("Pre-existing Diabetes?", ["No", "Yes"], horizontal=True) == "Yes"
            
            # Symptom Checklist
            st.write("Select Symptoms:")
            symptoms = []
            c1, c2 = st.columns(2)
            with c1:
                if st.checkbox("Excessive Thirst"): symptoms.append("Thirst")
                if st.checkbox("Excessive Hunger"): symptoms.append("Hunger")
                if st.checkbox("Frequent Urination"): symptoms.append("Urination")
            with c2:
                if st.checkbox("Delayed Wound Healing"): symptoms.append("Wound Healing")
                if st.checkbox("Weakness/Tiredness"): symptoms.append("Fatigue")
            
            data = {"symptoms": symptoms, "pre_existing": pre_existing}

            if pre_existing:
                data['medication'] = st.radio("Prescribed Anti-diabetic meds?", ["No", "Yes"])
                if data['medication'] == "Yes":
                    data['compliance'] = st.radio("Taking meds regularly?", ["No", "Yes"])
            
            data['rbs'] = st.number_input("Enter RBS Value (mg/dl)", value=0.0)
            
            if st.button("Submit Assessment"):
                return "adult_general", data

    return None, None
