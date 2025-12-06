# ETL Pipeline Documentation

## Pipeline Overview

Our ETL pipeline automates the flow of healthcare data from OpenEMR to the Primary Care EHR system, ensuring data quality, terminology standardization, and interoperability.

## System Components

### Source System: OpenEMR FHIR Server
- **Base URL**: `https://in-info-web20.luddy.indianapolis.iu.edu/apis/default/fhir`
- **Resources**: Patient, Condition, Observation, Procedure
- **Authentication**: Bearer token (managed by refresh_token.py)

### Terminology Service: Hermes
- **Base URL**: `http://159.203.121.13:8080/v1/snomed`
- **Purpose**: SNOMED CT hierarchy navigation
- **Explorer**: hermes_explorer.py

### Target System: Primary Care EHR
- **Base URL**: `http://159.203.105.138:8080/fhir`
- **Registration**: registration.py
- **Token Management**: Automated refresh

---

## Extraction Phase

### Authentication & Token Management

Our `refresh_token.py` module handles automatic token refresh:
```python
# Token refresh functionality
def refresh_access_token():
    """Automatically refreshes expired tokens"""
    # Checks token expiration
    # Requests new token if expired
    # Updates configuration
    pass
```

### FHIR Resource Retrieval

The `get_fhir_resource.py` module provides reusable functions:
```python
def get_patient(patient_id):
    """Retrieve patient resource from OpenEMR"""
    url = f"{OPENEMR_BASE_URL}/Patient/{patient_id}"
    response = requests.get(url, headers=headers)
    return response.json()

def get_patient_conditions(patient_id):
    """Get all conditions for a patient"""
    url = f"{OPENEMR_BASE_URL}/Condition"
    params = {'patient': patient_id}
    response = requests.get(url, params=params, headers=headers)
    return response.json()
```

### OpenEMR Exploration

The `explore_openemr.py` script helps discover available resources:
```python
# Explore available patients
# Search with various parameters
# Discover resource relationships
```

---

## Transformation Phase

### SNOMED CT Concept Mapping

The `hermes_explorer.py` module handles terminology operations:
```python
def get_parent_concept(concept_id):
    """Retrieve parent concept from Hermes"""
    url = f'http://159.203.121.13:8080/v1/snomed/concepts/{concept_id}/extended'
    response = requests.get(url)
    data = response.json()
    
    parents = data.get('parentRelationships', [])
    if parents:
        return parents[0]['destinationId']
    return None

def get_child_concept(concept_id):
    """Retrieve child concept from Hermes"""
    url = f'http://159.203.121.13:8080/v1/snomed/concepts/{concept_id}/extended'
    response = requests.get(url)
    data = response.json()
    
    children = data.get('childRelationships', [])
    if children:
        return children[0]['destinationId']
    return None
```

---

## Loading Phase

### Task 1: Parent Concept Mapping (task1_1.py)

**Purpose**: Create patient and condition with parent SNOMED CT concept

**Process**:
1. Retrieve patient from OpenEMR
2. Get patient's conditions
3. Extract SNOMED CT code from condition
4. Find parent concept using Hermes
5. Create patient on Primary Care EHR
6. Create condition with parent concept

**Key Code**:
```python
# Extract from task1_1.py
def main():
    # Get patient from OpenEMR
    patient = get_patient_from_openemr()
    
    # Get conditions
    conditions = get_patient_conditions()
    condition = conditions['entry'][0]['resource']
    
    # Get SNOMED concept
    concept_id = condition['code']['coding'][0]['code']
    
    # Find parent
    parent_concept = get_parent_concept(concept_id)
    
    # Create resources on target
    new_patient = create_patient_primary_care(patient)
    new_condition = create_condition_with_parent(new_patient['id'], parent_concept)
    
    print(f"Created Patient: {new_patient['id']}")
    print(f"Created Condition with parent concept: {parent_concept}")
```

### Task 2: Child Concept Mapping (coding_task_2.py)

**Purpose**: Create condition with child SNOMED CT concept

**Process**:
1. Use patient from Task 1
2. Get different condition
3. Find child concept
4. Create condition with child concept

**Key Features**:
```python
# From coding_task_2.py
# Retrieves child concepts
# Creates condition with child terminology
# Stores results in data/task2_results.json
```

### Task 3: Blood Pressure Observation (coding_task3.py)

**Purpose**: Create vital signs observation

**Process**:
1. Create blood pressure observation
2. Include systolic and diastolic components
3. Use LOINC codes for standardization

**FHIR Structure**:
```python
observation = {
    "resourceType": "Observation",
    "status": "final",
    "category": [{
        "coding": [{
            "system": "http://terminology.hl7.org/CodeSystem/observation-category",
            "code": "vital-signs"
        }]
    }],
    "code": {
        "coding": [{
            "system": "http://loinc.org",
            "code": "85354-9",
            "display": "Blood pressure panel"
        }]
    },
    "subject": {"reference": f"Patient/{patient_id}"},
    "component": [
        {
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "8480-6",
                    "display": "Systolic blood pressure"
                }]
            },
            "valueQuantity": {"value": 120, "unit": "mmHg"}
        },
        {
            "code": {
                "coding": [{
                    "system": "http://loinc.org",
                    "code": "8462-4",
                    "display": "Diastolic blood pressure"
                }]
            },
            "valueQuantity": {"value": 80, "unit": "mmHg"}
        }
    ]
}
```

### Task 4: Procedure Resource (coding_task_4.py)

**Purpose**: Create procedure resource for clinical action

**Key Elements**:
```python
procedure = {
    "resourceType": "Procedure",
    "status": "completed",
    "code": {
        "coding": [{
            "system": "http://snomed.info/sct",
            "code": "80146002",
            "display": "Appendectomy"
        }]
    },
    "subject": {"reference": f"Patient/{patient_id}"},
    "performedDateTime": "2024-12-01T10:00:00Z"
}
```

### Task 5: HL7 v2 Message Generation (coding_task_5.py)

**Purpose**: Generate HL7 v2 ADT message for legacy systems

**Process**:
1. Extract patient demographics
2. Extract condition information
3. Map SNOMED CT to ICD-10
4. Generate ADT^A01 message
5. Export to data/adt_message.txt

**HL7 Message Structure**:
```python
from hl7apy.core import Message

def generate_hl7_message(patient, condition):
    # Create ADT^A01 message
    m = Message("ADT_A01")
    
    # MSH - Message Header
    m.msh.msh_3 = "OpenEMR"
    m.msh.msh_5 = "PrimaryCareEHR"
    m.msh.msh_9 = "ADT^A01"
    
    # PID - Patient Identification
    m.pid.pid_3 = patient['id']
    m.pid.pid_5 = f"{patient['name'][0]['family']}^{patient['name'][0]['given'][0]}"
    m.pid.pid_7 = patient['birthDate'].replace('-', '')
    m.pid.pid_8 = patient['gender'].upper()
    
    # DG1 - Diagnosis
    snomed_code = condition['code']['coding'][0]['code']
    icd_code = map_snomed_to_icd10(snomed_code)
    m.dg1.dg1_3 = icd_code
    m.dg1.dg1_4 = condition['code']['coding'][0]['display']
    
    # Save to file
    with open('data/adt_message.txt', 'w') as f:
        f.write(m.to_er7())
    
    return m.to_er7()
```

---

## Validation

### Resource Validation (validation.py & validation2.py)

Both validation scripts ensure FHIR resources conform to profiles:
```python
def validate_resource(resource, profile_url):
    """Validate FHIR resource against profile"""
    # Add meta profile
    if 'meta' not in resource:
        resource['meta'] = {}
    resource['meta']['profile'] = [profile_url]
    
    # Validate
    validation_url = f'{PRIMARY_CARE_BASE_URL}/{resource["resourceType"]}/$validate'
    response = requests.post(validation_url, json=resource)
    
    result = response.json()
    if result.get('issue'):
        print("Validation issues:")
        for issue in result['issue']:
            print(f"- {issue['severity']}: {issue['diagnostics']}")
        return False
    else:
        print("✓ Resource valid")
        return True
```

---

## Data Storage

All task results are stored in the `data/` folder:
- `task1_results.json` - Parent mapping results
- `task2_results.json` - Child mapping results
- `task3_results.json` - Observation results
- `task4_results.json` - Procedure results
- `adt_message.txt` - HL7 v2 message output

---

## Error Handling & Best Practices

### Robust Error Handling
```python
try:
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()
except requests.exceptions.Timeout:
    print("Request timed out")
    return None
except requests.exceptions.HTTPError as e:
    print(f"HTTP Error: {e.response.status_code}")
    return None
except Exception as e:
    print(f"Unexpected error: {str(e)}")
    return None
```

### Token Management
- Automatic refresh before expiration
- Secure storage of credentials
- Error recovery on authentication failure

### Data Quality
- Validation before posting
- Required field verification
- Default value assignment for missing data

---

## Challenges & Solutions

### Challenge 1: Token Expiration
**Problem**: Access tokens expire during long-running processes  
**Solution**: Implemented automatic token refresh in refresh_token.py

### Challenge 2: Missing SNOMED Relationships
**Problem**: Some concepts lack parent or child relationships  
**Solution**: Added fallback mechanisms and error handling

### Challenge 3: FHIR Validation Errors
**Problem**: Resources failing validation due to missing meta fields  
**Solution**: Created validation modules that add required profile information

### Challenge 4: HL7 Message Formatting
**Problem**: Complex HL7 v2 segment structure  
**Solution**: Used hl7apy library with helper functions for each segment

---

[← Back to Home](index.md) | [View Insights →](insights.md)