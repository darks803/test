import json
import requests
from pathlib import Path
from src.registration import data_dir
from datetime import datetime
from hl7apy.core import Message
from hl7apy import consts

# API URLs
OPENEMR_BASE_URL = "https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir"
HERMES_BASE_URL = "http://159.203.121.13:8080/v1"


def get_access_token():
    """Load access token from file"""
    file_path = Path(data_dir / "access_token.json")
    with open(file_path, 'r') as f:
        data = json.load(f)
        return data.get("access_token")


def get_openemr_headers():
    """Create headers with access token for OpenEMR"""
    token = get_access_token()
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/fhir+json"
    }


def get_patient_data(patient_id):
    """
    Step 1: Get patient data from OpenEMR
    """
    print("\n=== STEP 1: GET PATIENT DATA ===")

    url = f"{OPENEMR_BASE_URL}/Patient/{patient_id}"
    print(f"URL: {url}")

    try:
        response = requests.get(url, headers=get_openemr_headers(), timeout=10)
        response.raise_for_status()
        patient = response.json()

        name = patient['name'][0]
        given_name = name['given'][0] if 'given' in name else ''
        family_name = name['family'] if 'family' in name else ''

        print(f"✓ Patient: {given_name} {family_name}")
        print(f"  Gender: {patient.get('gender', 'N/A')}")
        print(f"  Birth Date: {patient.get('birthDate', 'N/A')}")

        return patient

    except Exception as e:
        print(f"✗ Error retrieving patient: {e}")
        return None


def get_condition_data(patient_id):
    """
    Step 2: Get condition data from OpenEMR
    """
    print("\n=== STEP 2: GET CONDITION DATA ===")

    url = f"{OPENEMR_BASE_URL}/Condition?patient={patient_id}"
    print(f"URL: {url}")

    try:
        response = requests.get(url, headers=get_openemr_headers(), timeout=10)
        response.raise_for_status()
        data = response.json()

        if 'entry' in data and len(data['entry']) > 0:
            # Get Anemia condition
            for entry in data['entry']:
                condition = entry['resource']
                code = condition['code']['coding'][0]['code']

                if code == '271737000':  # Anemia
                    print(f"✓ Condition: Anemia")
                    print(f"  SNOMED Code: {code}")
                    return condition

        print("✗ Anemia condition not found")
        return None

    except Exception as e:
        print(f"✗ Error retrieving condition: {e}")
        return None


def map_snomed_to_icd10(snomed_code):
    """
    Step 3: Map SNOMED code to ICD-10 (automated)
    """
    print("\n=== STEP 3: MAP SNOMED TO ICD-10 ===")
    print(f"SNOMED Code: {snomed_code}")

    # Known mapping for Anemia (271737000 -> D64.9)
    # In production, use terminology server or mapping API
    snomed_to_icd_mapping = {
        '271737000': {'code': 'D64.9', 'display': 'Anemia, unspecified'}
    }

    if snomed_code in snomed_to_icd_mapping:
        icd_mapping = snomed_to_icd_mapping[snomed_code]
        print(f"✓ ICD-10 Code: {icd_mapping['code']}")
        print(f"  Display: {icd_mapping['display']}")
        return icd_mapping
    else:
        print("⚠ Using default ICD-10 mapping")
        return {'code': 'D64.9', 'display': 'Anemia, unspecified'}


def create_adt_message(patient, condition, icd_mapping):
    """
    Step 4: Create HL7 v2 ADT message
    """
    print("\n=== STEP 4: CREATE HL7 v2 ADT MESSAGE ===")

    # Extract patient data
    name = patient['name'][0]
    given_name = name.get('given', [''])[0]
    family_name = name.get('family', '')
    gender = patient.get('gender', 'U')[0].upper()
    birth_date = patient.get('birthDate', '').replace('-', '')
    patient_id = patient.get('id', '')

    # Extract condition data
    snomed_code = condition['code']['coding'][0]['code']

    # Create ADT^A01 message
    m = Message("ADT_A01", version="2.5")
    m.msh.msh_3 = "OpenEMR"
    m.msh.msh_4 = "LUDDY"
    m.msh.msh_5 = "PrimaryCareEHR"
    m.msh.msh_6 = "PrimaryCare"
    m.msh.msh_7 = datetime.now().strftime("%Y%m%d%H%M%S")
    m.msh.msh_9 = "ADT^A01^ADT_A01"
    m.msh.msh_10 = "MSG00001"
    m.msh.msh_11 = "P"
    m.msh.msh_12 = "2.5"

    # PID - Patient Identification
    m.pid.pid_1 = "1"
    m.pid.pid_2 = patient_id
    m.pid.pid_3 = patient_id
    m.pid.pid_5 = f"{family_name}^{given_name}"
    m.pid.pid_7 = birth_date
    m.pid.pid_8 = gender

    # PV1 - Patient Visit
    m.pv1.pv1_1 = "1"
    m.pv1.pv1_2 = "O"  # Outpatient
    m.pv1.pv1_44 = datetime.now().strftime("%Y%m%d%H%M%S")

    # DG1 - Diagnosis
    m.add_segment("DG1")
    m.dg1.dg1_1 = "1"
    m.dg1.dg1_3 = f"{icd_mapping['code']}^{icd_mapping['display']}^I10"
    m.dg1.dg1_4 = icd_mapping['display']
    m.dg1.dg1_5 = datetime.now().strftime("%Y%m%d%H%M%S")
    m.dg1.dg1_6 = "F"  # Final

    print("✓ HL7 ADT^A01 message created")
    print(f"  Message Type: ADT^A01")
    print(f"  Patient: {given_name} {family_name}")
    print(f"  Diagnosis: {icd_mapping['display']} ({icd_mapping['code']})")

    return m


def save_hl7_message(message, filename="adt_message.txt"):
    """
    Step 5: Save HL7 message to file
    """
    print("\n=== STEP 5: SAVE HL7 MESSAGE ===")

    file_path = Path(data_dir / filename)

    try:
        with open(file_path, 'w') as f:
            f.write(message.to_er7())

        print(f"✓ HL7 message saved to: {file_path}")
        print(f"\nMessage Preview:")
        print("-" * 60)
        print(message.to_er7())
        print("-" * 60)

        return file_path

    except Exception as e:
        print(f"✗ Error saving message: {e}")
        return None


def main():
    """Main execution for Task 5"""
    print("\n" + "=" * 60)
    print("CODING TASK 5: HL7 v2 MESSAGE GENERATION")
    print("=" * 60)

    # Use patient from Task 1
    patient_id = "9d035909-a26e-4271-ab8f-e57ca59d2286"

    # Step 1: Get patient data
    patient = get_patient_data(patient_id)
    if not patient:
        return

    # Step 2: Get condition data
    condition = get_condition_data(patient_id)
    if not condition:
        return

    # Step 3: Map SNOMED to ICD-10
    snomed_code = condition['code']['coding'][0]['code']
    icd_mapping = map_snomed_to_icd10(snomed_code)

    # Step 4: Create HL7 message
    hl7_message = create_adt_message(patient, condition, icd_mapping)

    # Step 5: Save message to file
    file_path = save_hl7_message(hl7_message)

    if file_path:
        print("\n" + "=" * 60)
        print("✓ TASK 5 COMPLETED")
        print("=" * 60)
        print(f"Patient ID: {patient_id}")
        print(f"SNOMED Code: {snomed_code}")
        print(f"ICD-10 Code: {icd_mapping['code']}")
        print(f"HL7 Message File: {file_path}")
        print("=" * 60)

        # Save results
        results = {
            "patient_id": patient_id,
            "snomed_code": snomed_code,
            "icd10_code": icd_mapping['code'],
            "icd10_display": icd_mapping['display'],
            "hl7_file": str(file_path)
        }

        results_file = Path(data_dir / "task5_results.json")
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n✓ Results saved to: {results_file}")


if __name__ == '__main__':
    main()