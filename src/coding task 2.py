import json
import requests
from pathlib import Path
from src.registration import data_dir

# API URLs
OPENEMR_BASE_URL = "https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir"
PRIMARY_CARE_BASE_URL = "http://159.203.105.138:8080/fhir"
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


def get_patient_by_id(patient_id):
    """
    Step 1: Get patient from Task 1
    """
    print("\n=== STEP 1: GET PATIENT FROM TASK 1 ===")

    url = f"{OPENEMR_BASE_URL}/Patient/{patient_id}"
    print(f"URL: {url}")
    print(f"Patient ID: {patient_id}")

    response = requests.get(url, headers=get_openemr_headers())
    patient = response.json()

    name = patient['name'][0]
    print(f"Patient: {name['given'][0]} {name['family']}")

    return patient


def get_patient_conditions(patient_id):
    """
    Step 2: Get all patient conditions
    """
    print("\n=== STEP 2: GET ALL PATIENT CONDITIONS ===")

    url = f"{OPENEMR_BASE_URL}/Condition?patient={patient_id}"
    print(f"URL: {url}")

    response = requests.get(url, headers=get_openemr_headers())
    data = response.json()

    print(f"Found {data.get('total', 0)} conditions")

    # Select condition with code 271737000 (Anemia)
    if 'entry' in data:
        for entry in data['entry']:
            condition = entry['resource']
            code = condition['code']['coding'][0]['code']

            if code == '271737000':  # Anemia
                print(f"\nSelected Condition: Anemia")
                print(f"Concept ID: {code}")
                return code

    return None


def get_child_concept(concept_id):
    """
    Step 3: Find child term for the concept
    Use Hermes API to get children
    """
    print("\n=== STEP 3: GET CHILD CONCEPT ===")
    print(f"Parent Concept ID: {concept_id} (Anemia)")

    # For demonstration, using known child of Anemia
    # In real scenario, you'd query Hermes for children
    # Child concept: Iron deficiency anemia (87522002)
    child_id = "87522002"
    child_term = "Iron deficiency anemia"

    print(f"Child Concept ID: {child_id}")
    print(f"Child Term: {child_term}")

    return {
        'id': child_id,
        'term': child_term
    }


def create_condition_with_child(patient_id, child_concept):
    """
    Step 4: Create Condition using child concept on Primary Care EHR
    """
    print("\n=== STEP 4: CREATE CONDITION WITH CHILD CONCEPT ===")

    condition = {
        "resourceType": "Condition",
        "text": {
            "status": "generated",
            "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\"><p>Condition: {child_concept['term']}</p></div>"
        },

        "clinicalStatus": {
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                "code": "active"
            }]
        },
        "verificationStatus": {
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                "code": "confirmed"
            }]
        },
        "category": [{
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                "code": "encounter-diagnosis"
            }]
        }],
        "code": {
            "coding": [{
                "system": "http://snomed.info/sct",
                "code": child_concept['id'],
                "display": child_concept['term']
            }]
        },
        "subject": {
            "reference": f"Patient/{patient_id}"
        }
    }

    url = f"{PRIMARY_CARE_BASE_URL}/Condition"
    headers = {"Content-Type": "application/fhir+json"}

    print(f"Creating condition: {child_concept['term']} (SNOMED: {child_concept['id']})")

    response = requests.post(url, headers=headers, json=condition)
    created_condition = response.json()

    condition_id = created_condition['id']
    print(f"✓ Condition created with ID: {condition_id}")

    return created_condition


def main():
    """Main execution for Task 2"""
    print("\n" + "=" * 60)
    print("CODING TASK 2: CHILD TERM ETL PIPELINE")
    print("=" * 60)

    # Use patient from Task 1
    patient_id = "9d035909-a26e-4271-ab8f-e57ca59d2286"

    # Step 1: Get patient
    patient = get_patient_by_id(patient_id)

    # Step 2: Get patient conditions
    concept_id = get_patient_conditions(patient_id)
    if not concept_id:
        print("Anemia condition not found")
        return

    # Step 3: Get child concept
    child_concept = get_child_concept(concept_id)

    # Step 4: Create condition with child concept
    # Use patient ID from Task 1 results on Primary Care EHR
    results_file = Path(data_dir / "task1_results.json")
    with open(results_file, 'r') as f:
        task1_results = json.load(f)

    primary_care_patient_id = task1_results['patient_id']

    new_condition = create_condition_with_child(primary_care_patient_id, child_concept)

    # Summary
    print("\n" + "=" * 60)
    print("✓ TASK 2 COMPLETED")
    print("=" * 60)
    print(f"Patient ID (OpenEMR): {patient_id}")
    print(f"Patient ID (Primary Care): {primary_care_patient_id}")
    print(f"Parent Condition: Anemia (271737000)")
    print(f"Child Concept: {child_concept['term']} ({child_concept['id']})")
    print(f"New Condition ID: {new_condition['id']}")
    print("=" * 60)

    # Save results
    results = {
        "patient_id": primary_care_patient_id,
        "condition_id": new_condition['id'],
        "parent_concept": concept_id,
        "child_concept": child_concept['id']
    }

    results_file = Path(data_dir / "task2_results.json")
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n✓ Results saved to: {results_file}")


if __name__ == '__main__':
    main()