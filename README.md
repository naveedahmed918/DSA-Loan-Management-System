# ExtractIQ

**Intelligent Document Processing and Verification Platform**

ExtractIQ is a development-stage document processing platform designed for loan-document workflows. It combines OCR, document classification, structured field extraction, IDVE verification, CDV, reviewer workflows, and reporting.

> **Project status:** Active development. OCR, document-level IDVE, JSON export, and PDF generation have been exercised. CDV and application workflows remain partially implemented. This is not yet a production-ready system.

## Features

- Document upload and processing.
- OCR using RapidOCR with Tesseract fallback.
- PDF text extraction using PyMuPDF.
- Document classification and structured field extraction.
- Seven IDVE verification modules.
- Document review and reviewer notes.
- Application/document association.
- Partial Cross-Document Verification.
- JSON verification export.
- PDF verification report generation.

## Technology Stack

| Component      | Technology          |
| -------------- | ------------------- |
| Frontend       | Vue 3, TypeScript   |
| Build          | Vite 6              |
| Backend        | Python, FastAPI     |
| Server         | Uvicorn             |
| OCR            | RapidOCR, Tesseract |
| PDF extraction | PyMuPDF             |
| Database       | SQLite              |
| PDF reports    | ReportLab           |

## Architecture

```text
Vue 3 Frontend
      |
      v
Vite Proxy (/api)
      |
      v
FastAPI Backend
      |
      +-- OCR
      +-- Classification
      +-- Field Extraction
      +-- IDVE
      +-- CDV (partial)
      +-- PDF Reports
      |
      v
SQLite
```

## Project Structure

```text
ExtractIQ/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/routes.py
│   │   └── services/
│   │       ├── cdv.py
│   │       ├── report_generator.py
│   │       └── verification/
│   │           └── repository.py
│   ├── data/
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── App.vue
    │   ├── main.ts
    │   ├── style.css
    │   └── components/
    │       └── IDVEReport.vue
    ├── vite.config.ts
    └── package.json
```

This is a known high-level subset, not an exhaustive source inventory.

## Requirements

- WSL2 Ubuntu or compatible Linux environment.
- Python 3.10+ recommended.
- Node.js and npm.
- Tesseract installed if using the fallback OCR engine.

## Installation

### Backend

```bash
cd backend

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install "reportlab>=4.2,<5"
```

Ensure ReportLab is recorded in `requirements.txt`.

### Frontend

```bash
cd frontend
npm install
```

## Running ExtractIQ

### Start backend

```bash
cd backend
source .venv/bin/activate

python -m uvicorn app.main:app --reload --port 8000
```

Backend: `http://127.0.0.1:8000`

### Start frontend

Open a second terminal:

```bash
cd frontend
npm run dev
```

Frontend: `http://localhost:5173/`

The Vite development proxy forwards `/api` requests to port 8000.

## API Documentation

FastAPI Swagger documentation: `http://127.0.0.1:8000/docs`

Known API endpoints:

| Method | Endpoint                                       | Purpose              |
| ------ | ---------------------------------------------- | -------------------- |
| GET    | `/api/documents`                               | List documents       |
| POST   | `/api/documents/process`                       | Process document     |
| GET    | `/api/documents/{doc_id}`                      | Retrieve document    |
| GET    | `/api/documents/{doc_id}/verification`         | Retrieve IDVE        |
| GET    | `/api/documents/{doc_id}/report/pdf`            | Download PDF         |
| PATCH  | `/api/documents/{doc_id}/review`               | Update review        |
| POST   | `/api/applications`                            | Create application   |
| GET    | `/api/applications/{application_id}`           | Retrieve application |
| GET    | `/api/applications/{application_id}/documents` | List documents       |
| GET    | `/api/applications/{application_id}/cdv`       | Retrieve CDV         |

This list may not be exhaustive. Consult the live OpenAPI documentation for the current API contract.

## IDVE Verification

IDVE evaluates individual documents using seven modules:

1. File Integrity
2. Document Quality
3. Document Completeness
4. Field Validation
5. Tampering Detection
6. QR Verification
7. Digital Signature Verification

The frontend provides a detailed report with individual check statuses.

Available exports:

- JSON
- PDF

## CDV

CDV is designed to compare extracted information across documents belonging to the same application.

The implementation is partial. Missing or non-comparable fields must not be incorrectly reported as mismatches.

## PDF Reports

PDF reports are generated using ReportLab.

**Backend service:** `backend/app/services/report_generator.py`

**Endpoint:** `GET /api/documents/{doc_id}/report/pdf`

The report includes document information, OCR results, IDVE module summaries, individual checks, warnings, reviewer information, and technical information.

## Development Checks

### Backend syntax

```bash
python -m py_compile app/api/routes.py app/services/report_generator.py
```

### Frontend build

```bash
cd frontend
npm run build
```

### PDF smoke test

```bash
curl -f "http://127.0.0.1:8000/api/documents/<DOCUMENT_ID>/report/pdf" -o ExtractIQ_Report.pdf

file ExtractIQ_Report.pdf
```

## Current Limitations

- CDV is partially implemented.
- Application workflow needs further validation.
- OCR output requires human review.
- Some IDVE checks may not be performed or applicable.
- Production authentication and security controls are incomplete.
- Full backend test-suite status is not yet established.

## Roadmap

- Complete IDVE testing.
- Complete CDV field mapping and comparison logic.
- Build application document checklist.
- Add reviewer audit history.
- Implement authentication and role-based access.
- Add secure file handling and retention controls.
- Add end-to-end tests.
- Prepare production deployment and monitoring.

## Security Notice

This build is intended for local development with synthetic or anonymised files.

Do not use real applicant identity or financial documents in an unsecured deployment.

ExtractIQ is a document-processing aid. It does not independently establish authenticity, identity, creditworthiness, or loan eligibility. Human review is required.
