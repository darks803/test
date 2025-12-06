import json
import requests
from pathlib import Path
from src.registration import data_dir

# API URLs
OPENEMR_BASE_URL = "https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir"
PRIMARY_CARE_BASE_URL = "http://159.203.105.138:8080/fhir"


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


def check_blood_pressure_observation(patient_id):
    """
    Step 1: Check if Blood Pressure Observation exists in OpenEMR
    """
    print("\n=== STEP 1: CHECK FOR BLOOD PRESSURE OBSERVATION ===")

    url = f"{OPENEMR_BASE_URL}/Observation?patient={patient_id}&code=85354-9"
    print(f"URL: {url}")
    print(f"Searching for Blood Pressure observations...")

    try:
        response = requests.get(url, headers=get_openemr_headers(), timeout=10)
        data = response.json()

        total = data.get('total', 0)
        print(f"Found {total} Blood Pressure observations")

        if 'entry' in data and len(data['entry']) > 0:
            observation = data['entry'][0]['resource']
            print(f"✓ Blood Pressure observation exists")
            print(f"Observation ID: {observation['id']}")
            return observation
        else:
            print("✗ No Blood Pressure observation found in OpenEMR")
            return None

    except requests.exceptions.JSONDecodeError:
        print("✗ Invalid response from OpenEMR (empty or non-JSON)")
        return None
    except requests.exceptions.Timeout:
        print("✗ Request timeout")
        return None
    except Exception as e:
        print(f"✗ Error checking observation: {e}")
        return None


def create_blood_pressure_observation(patient_id):
    """
    Step 2: Create Blood Pressure Observation on Primary Care EHR
    """
    print("\n=== STEP 2: CREATE BLOOD PRESSURE OBSERVATION ===")

    observation = {
        "resourceType": "Observation",
        "text": {
            "status": "generated",
            "div": "<div xmlns=\"http://www.w3.org/1999/xhtml\"><p>Blood Pressure: 120/80 mmHg</p></div>"
        },
        "meta": {
            "profile": ["http://hl7.org/fhir/StructureDefinition/vitalsigns"]
        },
        "status": "final",
        "category": [{
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                "code": "vital-signs",
                "display": "Vital Signs"
            }]
        }],
        "code": {
            "coding": [{
                "system": "http://loinc.org",
                "code": "85354-9",
                "display": "Blood pressure panel with all children optional"
            }],
            "text": "Blood Pressure"
        },
        "subject": {
            "reference": f"Patient/{patient_id}"
        },
        "effectiveDateTime": "2024-11-23T10:00:00Z",
        "component": [
            {
                "code": {
                    "coding": [{
                        "system": "http://loinc.org",
                        "code": "8480-6",
                        "display": "Systolic blood pressure"
                    }]
                },
                "valueQuantity": {
                    "value": 120,
                    "unit": "mmHg",
                    "system": "http://unitsofmeasure.org",
                    "code": "mm[Hg]"
                }
            },
            {
                "code": {
                    "coding": [{
                        "system": "http://loinc.org",
                        "code": "8462-4",
                        "display": "Diastolic blood pressure"
                    }]
                },
                "valueQuantity": {
                    "value": 80,
                    "unit": "mmHg",
                    "system": "http://unitsofmeasure.org",
                    "code": "mm[Hg]"
                }
            }
        ]
    }

    url = f"{PRIMARY_CARE_BASE_URL}/Observation"
    headers = {"Content-Type": "application/fhir+json"}

    print(f"Creating Blood Pressure observation...")
    print(f"Systolic: 120 mmHg")
    print(f"Diastolic: 80 mmHg")

    try:
        response = requests.post(url, headers=headers, json=observation, timeout=10)
        response.raise_for_status()

        created_observation = response.json()
        observation_id = created_observation['id']
        print(f"✓ Observation created with ID: {observation_id}")

        return created_observation

    except requests.exceptions.Timeout:
        print("✗ Request timeout")
        return None
    except Exception as e:
        print(f"✗ Error creating observation: {e}")
        return None


def main():
    """Main execution for Task 3"""
    print("\n" + "=" * 60)
    print("CODING TASK 3: BLOOD PRESSURE OBSERVATION")
    print("=" * 60)

    # Get patient from Task 1
    openemr_patient_id = "9d035909-a26e-4271-ab8f-e57ca59d2286"

    # Step 1: Check if observation exists in OpenEMR
    observation = check_blood_pressure_observation(openemr_patient_id)

    # Step 2: Create observation on Primary Care EHR
    # Load Task 1 results to get Primary Care patient ID
    results_file = Path(data_dir / "task1_results.json")

    try:
        with open(results_file, 'r') as f:
            task1_results = json.load(f)

        primary_care_patient_id = task1_results['patient_id']

    except FileNotFoundError:
        print("✗ Task 1 results file not found. Please run Task 1 first.")
        return
    except Exception as e:
        print(f"✗ Error reading Task 1 results: {e}")
        return

    new_observation = create_blood_pressure_observation(primary_care_patient_id)

    if not new_observation:
        print("\n✗ Failed to create observation")
        return

    # Summary
    print("\n" + "=" * 60)
    print("✓ TASK 3 COMPLETED")
    print("=" * 60)
    print(f"OpenEMR Patient ID: {openemr_patient_id}")
    print(f"Primary Care Patient ID: {primary_care_patient_id}")
    print(f"Observation Type: Blood Pressure")
    print(f"New Observation ID: {new_observation['id']}")
    print("=" * 60)

    # Save results
    results = {
        "patient_id": primary_care_patient_id,
        "observation_id": new_observation['id'],
        "observation_type": "Blood Pressure",
        "loinc_code": "85354-9"
    }

    results_file = Path(data_dir / "task3_results.json")
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n✓ Results saved to: {results_file}")


if __name__ == '__main__':
    main()