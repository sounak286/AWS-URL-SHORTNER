# Serverless URL Shortener Frontend (`url-shortener/front-end`)

Static frontend bundle for the Serverless URL Shortener (AWS S3 + CloudFront + API Gateway + Lambda + DynamoDB) with integrated client-side **QR Code** generation.

---

## Table of Contents

1. [Introduction](#1--introduction)
2. [Goal and Scope](#2--goal-and-scope)
3. [Advantages and Limitations](#3--advantages-and-limitations)
4. [Software Requirement Specification (SRS)](#4--software-requirement-specification-srs)
5. [COCOMO Model](#5--cocomo-model)
6. [ERD (Entity-Relationship Diagram)](#6--erd-entity-relationship-diagram)
7. [Data Flow Diagram (DFD)](#7--data-flow-diagram-dfd)
8. [File Structure of URL Shortener System](#8--file-structure-of-url-shortener-system)
9. [Database Structure](#9--database-structure)
10. [CloudFront + S3 Setup & API Contract](#10--cloudfront--s3-setup--api-contract)

---

## 1 — Introduction

This frontend provides a fast, responsive web interface (`index.html` and `error.html`) for the Serverless URL Shortener. It converts long URLs into 6-character short links via the backend `/shorten` API, automatically renders a scannable **QR Code** (`Short Link` or `Direct Link` mode) with PNG download, and falls back to `http://localhost:8000` (or `window.location.origin`) when opened locally.

---

## 2 — Goal and Scope

- **Goal**: Provide a zero-build static UI deployable on Amazon S3 + CloudFront (with HTTPS via ACM) and runnable locally via `../local_server.py`.
- **In Scope**: URL validation (`http://`/`https://`), `POST /shorten` integration, clipboard copy, QR code rendering and PNG export, `GET /stats` counter integration, and a custom 404 page (`error.html`).
- **Out of Scope**: User login, custom aliases, link expiration TTL UI, and per-link analytics tables.

---

## 3 — Advantages and Limitations

- **Advantages**: Zero build tools required; ~\$0.50–2/month AWS hosting cost at moderate traffic; instant QR code generation on the client `<canvas>`; automatic `localhost` detection.
- **Limitations**: Depends on jsDelivr CDN for `qrcode-generator@1.4.4` and Google Fonts for typography; `GET /stats` requires a backing stats endpoint in AWS API Gateway (falls back to `1,000+` if absent).

---

## 4 — Software Requirement Specification (SRS)

- **Functional**: Validate URL (`FR-1`), call `POST /shorten` (`FR-2`), display & copy short URL (`FR-3`), render QR code with `Short Link` / `Direct Link` toggle & PNG download (`FR-4`), display 404 page (`error.html`) on missing links (`FR-5`).
- **Non-Functional**: Responsive CSS layout (`640px` and `560px` breakpoints), standard `background-clip: text` compatibility, HTTPS via CloudFront/ACM, and CORS support.
- **Environment**: Any modern browser; hosted on Amazon S3 + CloudFront (production) or served by `../local_server.py` (localhost).

---

## 5 — COCOMO Model

Based on the full `url-shortener` system size of **1,538 LOC (1.538 KLOC)** (`index.html`, `local_server.py`, `error.html`, `create_url.py`, `redirect_url.py`):

- **Basic COCOMO (Organic: $a_b=2.4, b_b=1.05, c_b=2.5, d_b=0.38$)**:
  - Effort: $E = 2.4 \times (1.538)^{1.05} \approx \mathbf{3.77\text{ Person-Months}}$
  - Duration: $D = 2.5 \times (3.77)^{0.38} \approx \mathbf{4.14\text{ Months}}$
  - Staff Size: $\approx \mathbf{1\text{ Developer}}$ | Productivity: $\approx \mathbf{408\text{ LOC/PM}}$
- **Intermediate COCOMO (Organic: $a_i=3.2, b_i=1.05$, $\text{EAF}=0.572$)**:
  - Effort: $E = 3.2 \times (1.538)^{1.05} \times 0.572 \approx \mathbf{2.88\text{ Person-Months}}$
  - Duration: $D = 2.5 \times (2.88)^{0.38} \approx \mathbf{3.73\text{ Months}}$

---

## 6 — ERD (Entity-Relationship Diagram)

```mermaid
erDiagram
    CLIENT_REQUEST ||--o{ URL_MAPPING : "creates / resolves"
    URL_MAPPING {
        string short_id PK "6-char Base62 partition key"
        string long_url "Original destination HTTP/HTTPS URL"
    }
    CLIENT_REQUEST {
        string request_type "POST /shorten or GET /{short_id}"
        string target_host "Host header (localhost:8000 or domain)"
        string qr_mode "Short Link or Direct Link (UI state)"
    }
```

---

## 7 — Data Flow Diagram (DFD)

```mermaid
flowchart TD
    User["User / Browser"] -->|"1. Long URL"| UI["1.0 Frontend UI (index.html)"]
    UI -->|"2. POST /shorten"| API["2.0 API Gateway / local_server.py"]
    API -->|"3. Create Short ID"| CreateFn["3.0 create_url.py"]
    CreateFn -->|"4. put_item"| DB[("D1: DynamoDB url-shortener")]
    CreateFn -->|"5. short_url + short_id"| UI
    UI -->|"6. QR Canvas + PNG"| User
    User -->|"7. GET /{short_id}"| API
    API -->|"8. Lookup"| RedirectFn["4.0 redirect_url.py"]
    RedirectFn -->|"9. get_item"| DB
    RedirectFn -->|"10. 301 Redirect or 404 error.html"| User
```

---

## 8 — File Structure of URL Shortener System

```text
url-shortener/
├── create_url.py           # Lambda handler to create short_id & write to DynamoDB
├── redirect_url.py         # Lambda handler to resolve short_id & return 301/404
├── local_server.py         # Localhost server + in-memory DynamoDB shim
├── index.html              # Primary landing page with QR code generator
├── error.html              # 404 error page
├── README.md               # Main project documentation
└── front-end/
    ├── index.html          # Static S3/CloudFront landing page (with QR code)
    ├── error.html          # Static 404 error page
    └── README.md           # This documentation file
```

---

## 9 — Database Structure

- **Table**: `url-shortener` (Amazon DynamoDB)
- **Partition Key**: `short_id` (`S` — String, 6-character Base62)
- **Attributes**: `long_url` (`S` — String, validated `http://` or `https://` URL)
- **IAM Permissions**: `dynamodb:PutItem`, `dynamodb:GetItem` on `arn:aws:dynamodb:*:*:table/url-shortener`

---

## 10 — CloudFront + S3 Setup & API Contract

1. Update the fallback `API_BASE_URL` in `index.html` to your API Gateway URL or custom domain (localhost automatically uses `window.location.origin`).
2. Upload `index.html` and `error.html` to your S3 bucket fronted by CloudFront + ACM SSL.
3. Ensure Lambda/API Gateway endpoints match:

| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/shorten` | Request `{"url": "https://..."}` → Response `{"short_url", "short_id"}` |
| `GET` | `/{short_id}` | `301` redirect to `long_url`, or `404` |
| `GET` | `/stats` | Optional aggregate URL count (`total_urls`) |
