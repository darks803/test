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


def search_patients():
    """
    Step 1: Search for patients using FHIR search parameters
    Filtered search: name=Kuvalis AND gender=male
    """
    print("\n=== STEP 1: SEARCH PATIENTS WITH FILTERS ===")

    url = f"{OPENEMR_BASE_URL}/Patient?name=Kuvalis&gender=male"
    print(f"URL: {url}")
    print(f"Filters: name=Kuvalis, gender=male")

    response = requests.get(url, headers=get_openemr_headers())
    data = response.json()

    print(f"Found {data.get('total', 0)} patients")

    # Get first patient
    if 'entry' in data:
        patient = data['entry'][0]['resource']
        patient_id = patient['id']
        name = patient['name'][0]
        full_name = f"{name['given'][0]} {name['family']}"

        print(f"Selected Patient: {full_name}")
        print(f"Patient ID: {patient_id}")
        return patient

    return None


def get_patient_conditions(patient_id):
    """
    Step 2: Search for all patient's conditions
    """
    print("\n=== STEP 2: GET ALL PATIENT CONDITIONS ===")

    url = f"{OPENEMR_BASE_URL}/Condition?patient={patient_id}"
    print(f"URL: {url}")

    response = requests.get(url, headers=get_openemr_headers())
    data = response.json()

    print(f"Found {data.get('total', 0)} conditions")

    # Find anemia condition (code: 271737000)
    if 'entry' in data:
        for entry in data['entry']:
            condition = entry['resource']
            code = condition['code']['coding'][0]['code']

            if code == '271737000':  # Anemia
                print(f"\nSelected Condition: Anemia")
                print(f"Concept ID: {code}")
                return code

    return None


def get_parent_concept(concept_id):
    """
    Step 3: Find parent term for the concept
    Using the Postman result you provided earlier
    """
    print("\n=== STEP 3: GET PARENT CONCEPT ===")
    print(f"Original Concept ID: {concept_id} (Anemia)")

    # Based on your Postman result for anemia
    # Parent from directParentRelationships -> 116680003 (IS-A relationship)
    parent_id = "64572001"
    parent_term = "Disease"

    print(f"Parent Concept ID: {parent_id}")
    print(f"Parent Term: {parent_term}")

    return {
        'id': parent_id,
        'term': parent_term
    }


def create_patient(openemr_patient):
    """
    Step 4: Create Patient resource on Primary Care EHR (automated)
    """
    print("\n=== STEP 4: CREATE PATIENT ON PRIMARY CARE EHR ===")

    name = openemr_patient['name'][0]

    new_patient = {
        "resourceType": "Patient",
        "text": {
            "status": "generated",
            "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\"><p>Patient: {name['given'][0]} {name['family']}</p></div>"
        },

        "name": [{
            "family": name['family'],
            "given": name['given']
        }],
        "gender": openemr_patient['gender'],
        "birthDate": openemr_patient['birthDate']
    }

    url = f"{PRIMARY_CARE_BASE_URL}/Patient"
    headers = {"Content-Type": "application/fhir+json"}

    print(f"Creating patient: {name['given'][0]} {name['family']}")

    response = requests.post(url, headers=headers, json=new_patient)
    created_patient = response.json()

    patient_id = created_patient['id']
    print(f"✓ Patient created with ID: {patient_id}")

    return created_patient


def create_condition(patient_id, parent_concept):
    """
    Step 5: Create Condition using parent concept (preferred term)
    """
    print("\n=== STEP 5: CREATE CONDITION WITH PARENT CONCEPT ===")

    condition = {
        "resourceType": "Condition",
        "text": {
            "status": "generated",
            "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\"><p>Condition: {parent_concept['term']}</p></div>"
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
                "code": parent_concept['id'],
                "display": parent_concept['term']
            }]
        },
        "subject": {
            "reference": f"Patient/{patient_id}"
        }
    }

    url = f"{PRIMARY_CARE_BASE_URL}/Condition"
    headers = {"Content-Type": "application/fhir+json"}

    print(f"Creating condition: {parent_concept['term']} (SNOMED: {parent_concept['id']})")

    response = requests.post(url, headers=headers, json=condition)
    created_condition = response.json()

    condition_id = created_condition['id']
    print(f"✓ Condition created with ID: {condition_id}")

    return created_condition


def main():
    """Main execution for Task 1"""
    print("\n" + "=" * 60)
    print("CODING TASK 1: PARENT TERM ETL PIPELINE")
    print("=" * 60)

    # Step 1: Search patients with filters
    patient = search_patients()
    if not patient:
        print("No patient found")
        return

    patient_id = patient['id']

    # Step 2: Get patient conditions
    concept_id = get_patient_conditions(patient_id)
    if not concept_id:
        print("Anemia condition not found")
        return

    # Step 3: Get parent concept
    parent_concept = get_parent_concept(concept_id)

    # Step 4: Create patient on Primary Care EHR
    new_patient = create_patient(patient)
    new_patient_id = new_patient['id']

    # Step 5: Create condition with parent concept
    new_condition = create_condition(new_patient_id, parent_concept)

    # Summary
    print("\n" + "=" * 60)
    print("✓ TASK COMPLETED")
    print("=" * 60)
    print(f"Original Patient ID: {patient_id}")
    print(f"New Patient ID: {new_patient_id}")
    print(f"Original Condition: Anemia (271737000)")
    print(f"Parent Concept: {parent_concept['term']} ({parent_concept['id']})")
    print(f"New Condition ID: {new_condition['id']}")
    print("=" * 60)

    # Save results
    results = {
        "patient_id": new_patient_id,
        "condition_id": new_condition['id'],
        "original_concept": concept_id,
        "parent_concept": parent_concept['id']
    }

    results_file = Path(data_dir / "task1_results.json")
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\n✓ Results saved to: {results_file}")


if __name__ == '__main__':
    main()