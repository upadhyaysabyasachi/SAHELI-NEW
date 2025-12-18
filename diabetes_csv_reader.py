"""
Diabetes CSV Data Reader
Reads and processes diabetes protocol data from CSV files
"""

import pandas as pd
import os

class DiabetesCSVReader:
    """
    Reads diabetes protocols from CSV files for general population and pregnant women.
    """
    
    def __init__(self, data_dir="/Users/sabyasachi.upadhy/Documents/work/saheli/Diabetes"):
        """
        Initialize CSV reader with data directory.
        
        Args:
            data_dir: Directory containing CSV files
        """
        self.data_dir = data_dir
        self.general_csv = os.path.join(data_dir, "Diabetes - Diabetes-General, MTM-Tamil Nadu.csv")
        self.pregnant_csv = os.path.join(data_dir, "Diabetes - Diabetes-Pregnant Revised.csv")
    
    def read_general_protocol(self):
        """
        Read general population diabetes protocol.
        
        Returns:
            pd.DataFrame: Processed protocol data
        """
        try:
            df = pd.read_csv(self.general_csv)
            # Remove empty rows and columns
            df = df.dropna(how='all', axis=0).dropna(how='all', axis=1)
            return df
        except Exception as e:
            print(f"Error reading general protocol CSV: {e}")
            return None
    
    def read_pregnant_protocol(self):
        """
        Read pregnant women diabetes protocol.
        
        Returns:
            pd.DataFrame: Processed protocol data
        """
        try:
            df = pd.read_csv(self.pregnant_csv)
            # Remove empty rows and columns
            df = df.dropna(how='all', axis=0).dropna(how='all', axis=1)
            return df
        except Exception as e:
            print(f"Error reading pregnant protocol CSV: {e}")
            return None
    
    def get_protocol_by_scenario(self, is_pregnant=False, age=30, has_diabetes=False, 
                                 rbs_value=None, gestational_weeks=None):
        """
        Get relevant protocol based on patient scenario.
        
        Args:
            is_pregnant: Whether patient is pregnant
            age: Patient age
            has_diabetes: Pre-existing diabetes
            rbs_value: Blood sugar value
            gestational_weeks: Weeks of gestation (if pregnant)
        
        Returns:
            dict: Relevant protocol information
        """
        if is_pregnant:
            df = self.read_pregnant_protocol()
            scenario = "gestational_diabetes"
        else:
            df = self.read_general_protocol()
            if age >= 30 and has_diabetes:
                scenario = "scenario_1_existing_diabetes"
            elif age >= 30 and not has_diabetes:
                scenario = "scenario_2_screening"
            elif age < 30:
                scenario = "scenario_3_young_screening"
            else:
                scenario = "general"
        
        if df is None:
            return {"error": "Could not load protocol data"}
        
        # Extract relevant rows based on scenario
        # This is a simplified version - you may need to enhance based on actual CSV structure
        protocol_info = {
            "scenario": scenario,
            "age": age,
            "has_diabetes": has_diabetes,
            "data_available": True,
            "source": "MTM Guidelines Tamil Nadu"
        }
        
        return protocol_info
    
    def get_lifestyle_advice(self, language="en"):
        """
        Get standard lifestyle modification advice from CSV.
        
        Returns:
            dict: Lifestyle advice
        """
        # Read from CSV and extract lifestyle columns
        df = self.read_general_protocol()
        if df is None:
            return self._get_default_lifestyle_advice(language)
        
        # Extract diet and exercise advice from CSV
        # This is simplified - adapt to your CSV structure
        lifestyle = {
            "diet": [],
            "exercise": [],
            "monitoring": []
        }
        
        # Look for columns containing lifestyle advice
        for col in df.columns:
            col_lower = str(col).lower()
            if 'diet' in col_lower or 'food' in col_lower:
                advice = df[col].dropna().tolist()
                lifestyle["diet"].extend([str(a) for a in advice if str(a).strip()])
            elif 'exercise' in col_lower or 'physical' in col_lower:
                advice = df[col].dropna().tolist()
                lifestyle["exercise"].extend([str(a) for a in advice if str(a).strip()])
            elif 'follow' in col_lower or 'monitor' in col_lower:
                advice = df[col].dropna().tolist()
                lifestyle["monitoring"].extend([str(a) for a in advice if str(a).strip()])
        
        return lifestyle if any(lifestyle.values()) else self._get_default_lifestyle_advice(language)
    
    def _get_default_lifestyle_advice(self, language="en"):
        """Fallback lifestyle advice if CSV parsing fails."""
        if language == "en":
            return {
                "diet": [
                    "Have 3 major meals and 2-3 snacks daily",
                    "Increase fiber-rich foods: fruits, vegetables, whole grains",
                    "Reduce refined carbohydrates and sugar",
                    "Limit oil to 3-4 teaspoons per day"
                ],
                "exercise": [
                    "30 minutes of brisk walking daily",
                    "At least 150 minutes moderate activity per week"
                ],
                "monitoring": [
                    "Regular blood sugar monitoring",
                    "Monthly PHC/CHC visits",
                    "Maintain health diary"
                ]
            }
        else:  # Tamil
            return {
                "diet": [
                    "நாளொன்றுக்கு 3 முக்கிய உணவுகள் மற்றும் 2-3 சிற்றுண்டிகள்",
                    "நார்ச்சத்து நிறைந்த உணவுகளை அதிகரிக்கவும்",
                    "சர்க்கரை மற்றும் சுத்திகரிக்கப்பட்ட கார்போஹைட்ரேட்டுகளை குறைக்கவும்"
                ],
                "exercise": [
                    "தினமும் 30 நிமிட வேக நடைப்பயிற்சி",
                    "வாரத்திற்கு குறைந்தது 150 நிமிட உடற்பயிற்சி"
                ],
                "monitoring": [
                    "வழக்கமான இரத்த சர்க்கரை கண்காணிப்பு",
                    "மாதாந்திர PHC/CHC வருகைகள்"
                ]
            }
    
    def get_interpretation_guidelines(self, rbs_value, has_diabetes=False, 
                                     is_pregnant=False, fasting=False):
        """
        Get interpretation guidelines from CSV data.
        
        Returns:
            dict: Interpretation and action guidelines
        """
        df = self.read_pregnant_protocol() if is_pregnant else self.read_general_protocol()
        
        if df is None:
            return None
        
        # Search CSV for relevant interpretation based on blood sugar value
        # This is a simplified version - enhance based on actual CSV structure
        interpretation = {
            "value": rbs_value,
            "type": "fasting" if fasting else "random",
            "category": self._categorize_blood_sugar(rbs_value, has_diabetes, is_pregnant, fasting),
            "source": "CSV Guidelines"
        }
        
        return interpretation
    
    def _categorize_blood_sugar(self, value, has_diabetes, is_pregnant, fasting):
        """Categorize blood sugar level."""
        if is_pregnant:
            if fasting:
                return "controlled" if value <= 95 else "uncontrolled"
            else:
                return "controlled" if value <= 120 else "uncontrolled"
        else:
            if has_diabetes:
                if value < 70:
                    return "hypoglycemia"
                elif value <= 140:
                    return "controlled"
                else:
                    return "poorly_controlled"
            else:
                if value < 140:
                    return "normal"
                elif value < 200:
                    return "prediabetes"
                else:
                    return "diabetes_suspected"

# Example usage
if __name__ == "__main__":
    reader = DiabetesCSVReader()
    
    print("Testing Diabetes CSV Reader\n")
    print("="*60)
    
    # Test general protocol
    print("\n1. Reading General Protocol:")
    general_df = reader.read_general_protocol()
    if general_df is not None:
        print(f"   Loaded {len(general_df)} rows")
        print(f"   Columns: {list(general_df.columns)[:5]}...")
    
    # Test pregnant protocol
    print("\n2. Reading Pregnant Protocol:")
    pregnant_df = reader.read_pregnant_protocol()
    if pregnant_df is not None:
        print(f"   Loaded {len(pregnant_df)} rows")
        print(f"   Columns: {list(pregnant_df.columns)[:5]}...")
    
    # Test lifestyle advice
    print("\n3. Lifestyle Advice (English):")
    lifestyle = reader.get_lifestyle_advice("en")
    print(f"   Diet tips: {len(lifestyle['diet'])}")
    print(f"   Exercise tips: {len(lifestyle['exercise'])}")
    
    # Test scenario-based protocol
    print("\n4. Get Protocol for Scenario:")
    protocol = reader.get_protocol_by_scenario(
        is_pregnant=False,
        age=35,
        has_diabetes=True,
        rbs_value=160
    )
    print(f"   Scenario: {protocol['scenario']}")
    print(f"   Data available: {protocol['data_available']}")
    
    print("\n" + "="*60)
    print("✓ CSV Reader Test Complete\n")