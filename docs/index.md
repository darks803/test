# Healthcare ETL Pipeline Project

## Project Overview

Welcome to our Healthcare Interoperability ETL Pipeline project. This project demonstrates the implementation of a comprehensive Extract, Transform, Load (ETL) pipeline designed to facilitate seamless data exchange between healthcare systems using FHIR APIs.

### Team Members
- **Sumant Tiwari** - Data Extraction & API Integration Lead
- **Mahitha** - Terminology Mapping & SNOMED CT Specialist
- **Rashmitha** - FHIR Resource Development & Validation
- **Nisha** - HL7 Integration & Documentation Lead

### Purpose

The primary purpose of this ETL pipeline is to:
- Extract patient data and clinical information from OpenEMR FHIR server
- Transform data using SNOMED CT terminology mappings (parent/child concepts)
- Load processed data into Primary Care EHR FHIR server
- Enable interoperability with legacy systems through HL7 v2 message generation

### Key Technologies

- **Python 3.x** - Primary programming language
- **FHIR API** - Healthcare data interoperability standard
- **Hermes Terminology Server** - SNOMED CT concept management
- **requests library** - HTTP API communication
- **hl7apy** - HL7 v2 message generation

### Project Deliverables

1. **Five Coding Tasks**
   - Task 1: Parent concept mapping (task1_1.py)
   - Task 2: Child concept mapping (coding_task_2.py)
   - Task 3: Blood Pressure Observation (coding_task3.py)
   - Task 4: Procedure resource creation (coding_task_4.py)
   - Task 5: HL7 v2 ADT message generation (coding_task_5.py)

2. **Supporting Modules**
   - FHIR resource retrieval (get_fhir_resource.py)
   - Resource validation (validation.py, validation2.py)
   - Token management (refresh_token.py, registration.py)
   - Hermes terminology explorer (hermes_explorer.py)

### System Architecture
### Navigation

┌─────────────────┐
│   OpenEMR       │
│   FHIR Server   │ (Source)
└────────┬────────┘
         │ Extract
         ▼
┌─────────────────┐     ┌──────────────────┐
│   Python ETL    │────▶│  Hermes Server   │
│   Pipeline      │     │  (Terminology)   │
└────────┬────────┘     └──────────────────┘
         │ Transform
         ▼   
┌─────────────────┐
│ Primary Care    │
│   EHR Server    │ (Target)
└─────────────────┘
- [ETL Pipeline Documentation](pipeline.md) - Technical implementation details
- [Insights & Visualizations](insights.md) - Data analysis and findings
- [Team Contributions](team.md) - Individual member roles and contributions
- [Presentation](presentation.md) - Project demonstration materials

---

*For technical details and code, visit our [GitHub Repository](https://github.com/Sumanttiwari732/his_test_project)*