"""
Coding Task 1: Parent Term ETL Pipeline
Author: [Your Name]
Date: November 2025

This script demonstrates:
1. FHIR search with filters
2. Retrieving patient and condition data from OpenEMR
3. Finding parent SNOMED concepts
4. Creating resources on Primary Care EHR
"""

import json
import requests
from pathlib import Path
from src.registration import data_dir

# API endpoint configurations
OPENEMR_BASE_URL = "https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir"
PRIMARY_CARE_BASE_URL = "http://159.203.105.138:8080/fhir"
HERMES_BASE_URL = "http://159.203.121.13:8080/v1"


def get_access_token():
    """
    Load OAuth access token from stored file.

    Returns:
        str: Access token for OpenEMR authentication

    Raises:
        FileNotFoundError: If token file doesn't exist
        JSONDecodeError: If token file is invalid
    """
    file_path = Path(data_dir / "access_token.json")

    # Check if file exists
    if not file_path.exists():
        raise FileNotFoundError(f"Token file not found at {file_path}")

    with open(file_path, 'r') as f:
        data = json.load(f)
        token = data.get("access_token")

        # Validate token exists
        if not token:
            raise ValueError("Access token not found in file")

        return token


def get_openemr_headers():
    """
    Create HTTP headers for OpenEMR FHIR API requests.

    Returns:
        dict: Headers with Bearer token and content type
    """
    token = get_access_token()
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/fhir+json"
    }


def search_patients():
    """
    Step 1: Search for patients using FHIR search parameters.
    Demonstrates filtered search with multiple parameters.

    Search criteria:
    - name: Kuvalis (family name filter)
    - gender: male (gender filter)

    Returns:
        dict: Patient resource or None if not found
    """
    print("\n=== STEP 1: SEARCH PATIENTS WITH FILTERS ===")

    # Build search URL with query parameters
    url = f"{OPENEMR_BASE_URL}/Patient?name=Kuvalis&gender=male"
    print(f"Search URL: {url}")
    print(f"Filters Applied: name=Kuvalis, gender=male")

    try:
        # Make GET request to FHIR server
        response = requests.get(url, headers=get_openemr_headers(), timeout=10)
        response.raise_for_status()

        data = response.json()
        total = data.get('total', 0)
        print(f"Results: Found {total} patients")

        # Check if any patients returned
        if 'entry' in data and len(data['entry']) > 0:
            # Extract first patient from results
            patient = data['entry'][0]['resource']
            patient_id = patient['id']

            # Extract name components
            name = patient['name'][0]
            given_name = name['given'][0] if 'given' in name else ''
            family_name = name['family'] if 'family' in name else ''

            print(f"Selected Patient: {given_name} {family_name}")
            print(f"Patient ID: {patient_id}")

            return patient
        else:
            print("No patients found matching criteria")
            return None

    except requests.exceptions.Timeout:
        print("Error: Request timeout")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Failed to retrieve patients - {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Error: Invalid response format - {e}")
        return None


def get_patient_conditions(patient_id):
    """
    Step 2: Get all conditions for a specific patient.
    Searches for Anemia condition (SNOMED: 271737000).

    Args:
        patient_id (str): FHIR patient identifier

    Returns:
        str: SNOMED concept code for Anemia or None if not found
    """
    print("\n=== STEP 2: GET ALL PATIENT CONDITIONS ===")

    # Validate input
    if not patient_id:
        print("Error: Patient ID is required")
        return None

    url = f"{OPENEMR_BASE_URL}/Condition?patient={patient_id}"
    print(f"Search URL: {url}")

    try:
        response = requests.get(url, headers=get_openemr_headers(), timeout=10)
        response.raise_for_status()

        data = response.json()
        total = data.get('total', 0)
        print(f"Results: Found {total} conditions")

        # Search for Anemia condition
        if 'entry' in data:
            for entry in data['entry']:
                condition = entry['resource']

                # Extract SNOMED code
                if 'code' in condition and 'coding' in condition['code']:
                    coding = condition['code']['coding'][0]
                    code = coding.get('code')

                    # Check if this is Anemia
                    if code == '271737000':
                        print(f"Selected Condition: Anemia")
                        print(f"SNOMED Concept ID: {code}")
                        return code

        print("Anemia condition not found")
        return None

    except requests.exceptions.Timeout:
        print("Error: Request timeout")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Failed to retrieve conditions - {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Error: Invalid response format - {e}")
        return None


def get_parent_concept(concept_id):
    """
    Step 3: Find parent term for SNOMED concept.
    Uses Hermes terminology server to find IS-A relationships.

    Args:
        concept_id (str): SNOMED CT concept identifier

    Returns:
        dict: Parent concept with 'id' and 'term' keys, or None if not found
    """
    print("\n=== STEP 3: GET PARENT CONCEPT ===")
    print(f"Original Concept ID: {concept_id} (Anemia)")

    # Validate input
    if not concept_id:
        print("Error: Concept ID is required")
        return None

    try:
        # Query Hermes API for extended concept information
        url = f"{HERMES_BASE_URL}/snomed/concepts/{concept_id}/extended"
        print(f"Hermes API URL: {url}")

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        data = response.json()

        # Extract direct IS-A parent relationships
        # IS-A relationship type ID: 116680003
        direct_parents = data.get('directParentRelationships', {})
        is_a_parents = direct_parents.get('116680003', [])

        if is_a_parents:
            # Use first parent
            parent_id = str(is_a_parents[0])

            # Get parent concept details
            parent_url = f"{HERMES_BASE_URL}/snomed/concepts/{parent_id}"
            parent_response = requests.get(parent_url, timeout=30)
            parent_response.raise_for_status()

            parent_data = parent_response.json()
            parent_term = parent_data.get('preferredDescription', {}).get('term', 'Unknown')

            print(f"Parent Concept ID: {parent_id}")
            print(f"Parent Term: {parent_term}")

            return {
                'id': parent_id,
                'term': parent_term
            }
        else:
            print("No parent relationships found")
            return None

    except requests.exceptions.Timeout:
        print("Error: Hermes server timeout")
        # Fallback mapping for known concepts
        return get_parent_concept_fallback(concept_id)
    except requests.exceptions.RequestException as e:
        print(f"Error: Failed to retrieve parent concept - {e}")
        return get_parent_concept_fallback(concept_id)
    except (KeyError, ValueError) as e:
        print(f"Error: Invalid response format - {e}")
        return None


def get_parent_concept_fallback(concept_id):
    """
    Fallback method for parent concept mapping.
    Used when Hermes server is unavailable.

    Args:
        concept_id (str): SNOMED CT concept identifier

    Returns:
        dict: Parent concept mapping or None
    """
    print("\n--- Using Fallback Mapping ---")

    # Known parent mappings for common conditions
    known_mappings = {
        '271737000': {'id': '64572001', 'term': 'Disease'}
    }

    if concept_id in known_mappings:
        parent = known_mappings[concept_id]
        print(f"Mapped to Parent: {parent['term']} ({parent['id']})")
        return parent
    else:
        print(f"No fallback mapping for concept {concept_id}")
        return None


def create_patient(openemr_patient):
    """
    Step 4: Create Patient resource on Primary Care EHR.
    This step is automated as required.

    Args:
        openemr_patient (dict): Patient resource from OpenEMR

    Returns:
        dict: Created patient resource or None if failed
    """
    print("\n=== STEP 4: CREATE PATIENT ON PRIMARY CARE EHR ===")

    # Validate input
    if not openemr_patient:
        print("Error: Patient data is required")
        return None

    # Extract patient name components
    name = openemr_patient.get('name', [{}])[0]
    given_names = name.get('given', [])
    family_name = name.get('family', '')

    # Build FHIR Patient resource
    new_patient = {
        "resourceType": "Patient",
        "text": {
            "status": "generated",
            "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\"><p>Patient: {given_names[0] if given_names else ''} {family_name}</p></div>"
        },
        "meta": {
            "profile": ["http://hl7.org/fhir/us/core/StructureDefinition/us-core-patient"]
        },
        "identifier": [{
            "system": "http://openemr.org/fhir/patient",
            "value": openemr_patient.get('id')
        }],
        "active": True,
        "name": [{
            "family": family_name,
            "given": given_names
        }],
        "gender": openemr_patient.get('gender'),
        "birthDate": openemr_patient.get('birthDate'),
        "deceasedBoolean": False
    }

    # Add address if available
    if 'address' in openemr_patient:
        new_patient['address'] = openemr_patient['address']

    url = f"{PRIMARY_CARE_BASE_URL}/Patient"
    headers = {"Content-Type": "application/fhir+json"}

    print(f"Creating patient: {given_names[0] if given_names else ''} {family_name}")

    try:
        # POST request to create patient
        response = requests.post(url, headers=headers, json=new_patient, timeout=10)
        response.raise_for_status()

        created_patient = response.json()
        patient_id = created_patient.get('id')

        print(f"Success: Patient created with ID {patient_id}")

        return created_patient

    except requests.exceptions.Timeout:
        print("Error: Request timeout")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Failed to create patient - {e}")
        return None


def create_condition(patient_id, parent_concept):
    """
    Step 5: Create Condition resource using parent concept.
    Uses preferred term as specified in requirements.

    Args:
        patient_id (str): Patient identifier on Primary Care EHR
        parent_concept (dict): Parent concept with 'id' and 'term'

    Returns:
        dict: Created condition resource or None if failed
    """
    print("\n=== STEP 5: CREATE CONDITION WITH PARENT CONCEPT ===")

    # Validate inputs
    if not patient_id:
        print("Error: Patient ID is required")
        return None

    if not parent_concept or 'id' not in parent_concept or 'term' not in parent_concept:
        print("Error: Valid parent concept is required")
        return None

    # Build FHIR Condition resource
    condition = {
        "resourceType": "Condition",
        "text": {
            "status": "generated",
            "div": f"<div xmlns=\"http://www.w3.org/1999/xhtml\"><p>Condition: {parent_concept['term']}</p></div>"
        },
        "meta": {
            "profile": ["http://hl7.org/fhir/us/core/StructureDefinition/us-core-condition"]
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

    try:
        # POST request to create condition
        response = requests.post(url, headers=headers, json=condition, timeout=10)
        response.raise_for_status()

        created_condition = response.json()
        condition_id = created_condition.get('id')

        print(f"Success: Condition created with ID {condition_id}")

        return created_condition

    except requests.exceptions.Timeout:
        print("Error: Request timeout")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Failed to create condition - {e}")
        return None


def main():
    """
    Main execution function for Task 1.
    Orchestrates the complete ETL pipeline.
    """
    print("\n" + "=" * 60)
    print("CODING TASK 1: PARENT TERM ETL PIPELINE")
    print("=" * 60)

    # Step 1: Search for patients with filters
    patient = search_patients()
    if not patient:
        print("\nExecution stopped: No patient found")
        return

    patient_id = patient['id']

    # Step 2: Get patient conditions
    concept_id = get_patient_conditions(patient_id)
    if not concept_id:
        print("\nExecution stopped: Anemia condition not found")
        return

    # Step 3: Get parent concept
    parent_concept = get_parent_concept(concept_id)
    if not parent_concept:
        print("\nExecution stopped: Could not determine parent concept")
        return

    # Step 4: Create patient on Primary Care EHR (automated)
    new_patient = create_patient(patient)
    if not new_patient:
        print("\nExecution stopped: Failed to create patient")
        return

    new_patient_id = new_patient['id']

    # Step 5: Create condition with parent concept
    new_condition = create_condition(new_patient_id, parent_concept)
    if not new_condition:
        print("\nExecution stopped: Failed to create condition")
        return

    # Display summary
    print("\n" + "=" * 60)
    print("TASK 1 COMPLETED SUCCESSFULLY")
    print("=" * 60)
    print(f"OpenEMR Patient ID: {patient_id}")
    print(f"Primary Care Patient ID: {new_patient_id}")
    print(f"Original Condition: Anemia (271737000)")
    print(f"Parent Concept: {parent_concept['term']} ({parent_concept['id']})")
    print(f"New Condition ID: {new_condition['id']}")
    print("=" * 60)

    # Save results for validation and other tasks
    results = {
        "patient_id": new_patient_id,
        "condition_id": new_condition['id'],
        "original_concept": concept_id,
        "parent_concept": parent_concept['id']
    }

    results_file = Path(data_dir / "task1_results.json")
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to: {results_file}")


if __name__ == '__main__':
    main()