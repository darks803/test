import requests
import json
from pathlib import Path
from src.registration import data_dir

PRIMARY_CARE_BASE_URL = "http://159.203.105.138:8080/fhir"


def validate_resource(resource_type, resource_id):
    """
    Validate a FHIR resource using $validate operation
    """
    print(f"\n=== VALIDATING {resource_type}/{resource_id} ===")

    # Fetch the resource
    url = f"{PRIMARY_CARE_BASE_URL}/{resource_type}/{resource_id}"
    response = requests.get(url)
    resource = response.json()

    print(f"Resource fetched: {resource_type}/{resource_id}")
    print(f"Profile: {resource.get('meta', {}).get('profile', ['None'])[0]}")

    # Validate using $validate operation
    validate_url = f"{PRIMARY_CARE_BASE_URL}/{resource_type}/$validate"
    headers = {"Content-Type": "application/fhir+json"}

    response = requests.post(validate_url, headers=headers, json=resource)
    result = response.json()

    # Check validation result
    if result.get('resourceType') == 'OperationOutcome':
        issues = result.get('issue', [])

        # Check for errors
        errors = [i for i in issues if i['severity'] in ['error', 'fatal']]
        warnings = [i for i in issues if i['severity'] == 'warning']

        if errors:
            print("❌ VALIDATION FAILED")
            for error in errors:
                print(f"  - {error['severity'].upper()}: {error.get('diagnostics', 'No details')}")
        else:
            print("✅ VALIDATION PASSED")
            if warnings:
                print("⚠️  Warnings:")
                for warning in warnings:
                    print(f"  - {warning.get('diagnostics', 'No details')}")

    return result


def main():
    """
    Validate Patient and Condition created in Task 1
    """
    print("\n" + "=" * 60)
    print("VALIDATION DEMO FOR TASK 1")
    print("=" * 60)

    # Load results from task1
    results_file = Path(data_dir / "task1_results.json")
    with open(results_file, 'r') as f:
        results = json.load(f)

    patient_id = results['patient_id']
    condition_id = results['condition_id']

    # Validate Patient
    patient_result = validate_resource("Patient", patient_id)

    # Validate Condition
    condition_result = validate_resource("Condition", condition_id)

    print("\n" + "=" * 60)
    print("VALIDATION COMPLETE")
    print("=" * 60)


if __name__ == '__main__':
    main()