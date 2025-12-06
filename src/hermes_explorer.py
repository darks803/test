import requests
import json
import sys

# Hermes Terminology Server
HERMES_BASE = "http://159.203.121.13:8080/v1/snomed"
REQUEST_TIMEOUT = 10  # seconds


def make_request(url, description="request"):
    """Make HTTP request with error handling"""
    try:
        print(f"  → Attempting to connect to: {url}")
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectTimeout:
        print(f"  ❌ Connection timeout - server is not reachable")
        print(f"     The server at {HERMES_BASE} is not responding")
        print(f"     Possible issues:")
        print(f"       • Server is down")
        print(f"       • VPN connection required")
        print(f"       • Firewall blocking the connection")
        print(f"       • Wrong server address")
        return None
    except requests.exceptions.Timeout:
        print(f"  ❌ Request timed out after {REQUEST_TIMEOUT} seconds")
        return None
    except requests.exceptions.HTTPError as e:
        print(f"  ❌ HTTP Error: {e}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Request failed: {e}")
        return None
    except json.JSONDecodeError:
        print(f"  ❌ Invalid JSON response from server")
        return None


def get_concept_details(concept_id):
    """Get details about a SNOMED concept"""
    print(f"\n{'=' * 60}")
    print(f"Getting details for concept: {concept_id}")
    print('=' * 60)

    url = f"{HERMES_BASE}/concepts/{concept_id}"
    data = make_request(url, "concept details")

    if data is None:
        print("  ❌ Failed to retrieve concept details")
        return None

    # Get the preferred term
    preferred_term = data.get('preferredDescription', {}).get('term', 'N/A')

    print(f"  ✓ Concept ID: {concept_id}")
    print(f"  ✓ Preferred Term: {preferred_term}")

    return preferred_term


def get_parent_concept(concept_id):
    """Get parent concept for a SNOMED code"""
    print(f"\n{'=' * 60}")
    print(f"Finding parent for concept: {concept_id}")
    print('=' * 60)

    url = f"{HERMES_BASE}/concepts/{concept_id}/extended"
    data = make_request(url, "parent relationships")

    if data is None:
        print("  ❌ Failed to retrieve parent relationships")
        return None, None

    # Get parent relationships
    parent_relationships = data.get('parentRelationships', [])

    if parent_relationships:
        # Get first parent
        parent_id = parent_relationships[0]['destinationId']
        print(f"  → Found parent ID: {parent_id}")

        # Get parent details
        parent_url = f"{HERMES_BASE}/concepts/{parent_id}"
        parent_data = make_request(parent_url, "parent concept details")

        if parent_data is None:
            print("  ❌ Failed to retrieve parent concept details")
            return parent_id, None

        parent_term = parent_data.get('preferredDescription', {}).get('term', 'N/A')

        print(f"  ✓ Parent Concept ID: {parent_id}")
        print(f"  ✓ Parent Term: {parent_term}")

        return parent_id, parent_term
    else:
        print("  ✗ No parent found")
        return None, None


def print_summary(concept_id, concept_term, parent_id, parent_term):
    """Print formatted summary"""
    print("\n" + "=" * 60)
    print("SUMMARY FOR TASK 1")
    print("=" * 60)

    print(f"\nOriginal Concept:")
    print(f"  ID: {concept_id}")
    print(f"  Term: {concept_term if concept_term else 'N/A'}")

    print(f"\nParent Concept:")
    print(f"  ID: {parent_id if parent_id else 'N/A'}")
    print(f"  Term: {parent_term if parent_term else 'N/A'}")

    print("\n" + "=" * 60)
    print("READY FOR TASK 1!")
    print("=" * 60)
    print("\nPatient Info (from OpenEMR):")
    print("  Patient ID: 9d035909-a26e-4271-ab8f-e57ca59d2286")
    print("  Patient Name: James Kuvalis")

    print("\nOriginal Condition:")
    print(f"  SNOMED Code: {concept_id}")
    print(f"  Display: {concept_term if concept_term else 'N/A'}")

    print("\nParent Condition (to create in Primary Care EHR):")
    print(f"  SNOMED Code: {parent_id if parent_id else 'N/A'}")
    print(f"  Display: {parent_term if parent_term else 'N/A'}")
    print("=" * 60)


def main():
    """Explore SNOMED concept and find parent"""
    print("\n" + "=" * 60)
    print("HERMES API EXPLORER - FINDING PARENT TERM")
    print("=" * 60)
    print(f"\nServer: {HERMES_BASE}")
    print(f"Timeout: {REQUEST_TIMEOUT} seconds")

    # Use the SNOMED code we found
    concept_id = "224299000"

    # Step 1: Get concept details
    concept_term = get_concept_details(concept_id)

    if concept_term is None:
        print("\n❌ Failed to retrieve concept details. Exiting.")
        print("\nTroubleshooting steps:")
        print("  1. Check if you're connected to the required VPN")
        print("  2. Verify the HERMES server is running")
        print("  3. Test connectivity: curl http://159.203.121.13:8080/v1/snomed/concepts/224299000")
        print("  4. Contact your system administrator for the correct server address")
        sys.exit(1)

    # Step 2: Get parent concept
    parent_id, parent_term = get_parent_concept(concept_id)

    if parent_id is None:
        print("\n⚠️  Warning: Could not retrieve parent concept")

    # Summary
    print_summary(concept_id, concept_term, parent_id, parent_term)


if __name__ == '__main__':
    main()