# Serverless URL Shortener (`url-shortener`)

A serverless URL Shortener application built with **HTML5/CSS3/Vanilla JavaScript** (including client-side **QR Code** generation), **Python 3.12 AWS Lambda** handlers (`create_url.py`, `redirect_url.py`), **Amazon API Gateway**, **Amazon DynamoDB**, and a local development server (`local_server.py`) for instant `localhost` execution.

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
10. [Setup & Execution Guide (Localhost & AWS)](#10--setup--execution-guide-localhost--aws)

---

## 1 — Introduction

Long, query-heavy URLs are difficult to share, prone to wrapping or breaking in messages, and inconvenient to type on mobile devices. The **Serverless URL Shortener** converts any valid `http://` or `https://` URL into a compact 6-character alphanumeric short link (e.g., `http://localhost:8000/4VDqLw` locally or `https://aadya.shop/4VDqLw` in production) and generates an instant scannable **QR Code** alongside the shortened link.

The system follows a cloud-native serverless architecture:
- **Frontend (`index.html`, `error.html`)**: Responsive dark-themed single-page interface with client-side URL validation, one-click clipboard copy, live shortened URL count, QR code canvas rendering (`Short Link` and `Direct Link` modes), PNG download, and a custom 404 error page.
- **Backend (`create_url.py`, `redirect_url.py`)**: Stateless Python Lambda handlers that generate 6-character Base62 short IDs, store mappings in Amazon DynamoDB (`url-shortener` table), and resolve `GET /{short_id}` requests with HTTP `301` redirects.
- **Local Runtime (`local_server.py`)**: Zero-dependency Python HTTP server with an in-memory DynamoDB shim so the full stack runs immediately on `http://localhost:8000` without AWS credentials.

---

## 2 — Goal and Scope

### Primary Goals
- **Fast URL Shortening**: Convert long URLs into 6-character short links via `POST /shorten`.
- **Reliable Redirection**: Resolve `GET /{short_id}` to the original destination URL via HTTP `301` `Location` headers, or return a styled 404 page (`error.html`) when a code is missing.
- **Instant QR Code Sharing**: Generate a scannable QR code on link creation (supporting both `Short Link` redirect mode and `Direct Link` mode for mobile testing) with PNG export.
- **Zero-Server-Management Cloud Deployment**: Deploy seamlessly on AWS Lambda, API Gateway, DynamoDB, S3, and CloudFront, while supporting full local testing via `local_server.py`.

### Project Scope
- **In Scope**:
  - Client-side URL syntax and scheme validation (`http://` / `https://`).
  - Random 6-character Base62 ID generation ($62^6 = 56.8\text{ billion}$ possible IDs).
  - Persistence of `short_id` → `long_url` mappings in DynamoDB (or in-memory store locally).
  - QR code rendering (`qrcode-generator`) and PNG download.
  - CORS headers (`Access-Control-Allow-Origin: *`) for cross-origin frontend integration.
- **Out of Scope (Current Version)**:
  - User authentication, login accounts, and private link dashboards.
  - Custom user-chosen slugs, per-link expiration TTL, or per-link click analytics storage.
  - Collision retry checks (`put_item` conditional expression) and rate-limiting rules in Lambda code.

---

## 3 — Advantages and Limitations

### Advantages
1. **Serverless Auto-Scaling & Low Cost**: AWS Lambda and DynamoDB scale automatically on demand with zero idle server costs.
2. **Instant Localhost Execution**: `local_server.py` emulates DynamoDB in memory, enabling zero-setup local testing on `http://localhost:8000`.
3. **Integrated QR Code Workflow**: Users receive both a copyable short URL and a downloadable PNG QR code in one step.
4. **Lightweight Static Frontend**: `index.html` and `error.html` require no build step or Node.js runtime and can be hosted directly on Amazon S3 + CloudFront.
5. **Clean Error Handling**: Invalid URLs display inline errors without breaking page state, and unknown short codes render a dedicated `error.html` 404 page locally.

### Limitations
1. **In-Memory Local Storage**: Data created through `local_server.py` resets when the local process stops.
2. **No Collision Check on `put_item`**: `create_url.py` generates a random 6-character ID without `ConditionExpression="attribute_not_exists(short_id)"`, so rare random collisions would overwrite an existing entry.
3. **Permanent `301` Caching**: `redirect_url.py` returns HTTP `301` without `Cache-Control: no-store`, so browsers cache redirects aggressively.
4. **Aggregate Stats Endpoint Only in Local Runner**: `index.html` calls `GET /stats`, which is served by `local_server.py` (`total_urls`) but requires an additional API Gateway/Lambda route in AWS.
5. **External CDN Dependency in Static HTML**: `index.html` loads Google Fonts and `qrcode-generator@1.4.4` from jsDelivr CDN, requiring internet access in the browser for font styling and QR rendering.

---

## 4 — Software Requirement Specification (SRS)

### 4.1 Functional Requirements

| ID | Requirement | Component |
| :--- | :--- | :--- |
| **FR-1** | Accept a long URL from the user and validate that it uses `http://` or `https://`. | `index.html` |
| **FR-2** | Send `POST /shorten` with JSON `{"url": "<long_url>"}` and return `{"short_url", "short_id"}`. | `create_url.py` |
| **FR-3** | Generate a 6-character alphanumeric (`A-Z`, `a-z`, `0-9`) `short_id` and store `{short_id, long_url}`. | `create_url.py` |
| **FR-4** | Resolve `GET /{short_id}` by querying `short_id` and returning `301` with `Location: <long_url>`. | `redirect_url.py` |
| **FR-5** | Return HTTP `404` JSON (Lambda) or `error.html` (local server) when `short_id` is not found. | `redirect_url.py` / `local_server.py` |
| **FR-6** | Render a QR code on `<canvas>` encoding the short link (with toggle for direct URL) and allow PNG download. | `index.html` |
| **FR-7** | Copy the shortened URL to the clipboard with visual `"Copied!"` confirmation. | `index.html` |
| **FR-8** | Expose `GET /stats` returning total shortened URLs count for the landing-page counter. | `local_server.py` / `index.html` |

### 4.2 Non-Functional Requirements

| Category | Specification |
| :--- | :--- |
| **Performance** | Sub-100ms local response time; low-latency serverless execution on AWS Lambda + DynamoDB key lookup (`O(1)`). |
| **Usability** | Responsive layout supporting desktop and mobile screens (`@media` breakpoints at `640px` and `560px`). |
| **Compatibility** | Modern browsers supporting Fetch API, HTML5 `<canvas>`, Clipboard API, and standard `background-clip: text`. |
| **Availability** | Stateless compute and managed DynamoDB storage designed for high availability in AWS. |
| **Security & CORS** | URL scheme restricted to `http:` / `https:` on client; HTTPS enforced via CloudFront/ACM in AWS; CORS enabled (`*`). |

### 4.3 Hardware & Software Requirements

- **Client Environment**: Any modern web browser (Chrome, Edge, Firefox, Safari) with JavaScript enabled.
- **Local Development Environment**:
  - OS: Windows, macOS, or Linux
  - Runtime: Python 3.11 / 3.12+ (`http.server`, `json`, `random`, `string`, `types`)
  - Hardware: Minimum 2 GB RAM, 50 MB free disk space
- **Production Cloud Environment (AWS)**:
  - AWS Lambda (Python 3.11/3.12 + `boto3`)
  - Amazon API Gateway (REST API, `/shorten` and `/{short_id}`)
  - Amazon DynamoDB (Table: `url-shortener`, PK: `short_id`)
  - Amazon S3 + CloudFront + ACM (optional static frontend hosting & HTTPS)

---

## 5 — COCOMO Model

The **Constructive Cost Model (COCOMO '81)** estimates software development effort, duration, and staffing based on codebase size in **KLOC** (Thousands of Lines of Code).

### 5.1 Codebase Size Measurement

Counting the primary source files in `url-shortener/` (excluding mirrored `front-end/` copies and documentation):

| File | Lines of Code (LOC) |
| :--- | ---: |
| `url-shortener/index.html` | 1,213 |
| `url-shortener/local_server.py` | 153 |
| `url-shortener/error.html` | 75 |
| `url-shortener/create_url.py` | 62 |
| `url-shortener/redirect_url.py` | 35 |
| **Total Size** | **1,538 LOC (1.538 KLOC)** |

### 5.2 Basic COCOMO (Organic Mode)

Because this is a small, well-understood serverless web application built with standard web technologies and Python, it falls under the **Organic** project mode ($a_b = 2.4$, $b_b = 1.05$, $c_b = 2.5$, $d_b = 0.38$):

$$\text{Effort } (E) = a_b \times (\text{KLOC})^{b_b} = 2.4 \times (1.538)^{1.05} \approx 2.4 \times 1.5715 = \mathbf{3.77\text{ Person-Months}}$$

$$\text{Development Time } (D) = c_b \times (E)^{d_b} = 2.5 \times (3.77)^{0.38} \approx 2.5 \times 1.656 = \mathbf{4.14\text{ Months}}$$

$$\text{Average Staff Size} = \frac{E}{D} = \frac{3.77}{4.14} \approx \mathbf{0.91\text{ Persons (1 Developer)}}$$

$$\text{Productivity} = \frac{\text{LOC}}{E} = \frac{1538}{3.77} \approx \mathbf{408\text{ LOC / Person-Month}}$$

### 5.3 Intermediate COCOMO (with Cost Drivers)

Intermediate COCOMO uses Organic constants ($a_i = 3.2$, $b_i = 1.05$) adjusted by the **Effort Adjustment Factor (EAF)**:

$$E_{\text{nominal}} = 3.2 \times (1.538)^{1.05} \approx \mathbf{5.03\text{ Person-Months}}$$

| Cost Driver | Rating | Multiplier |
| :--- | :--- | ---: |
| Product Complexity (`CPLX`) | Low | 0.85 |
| Analyst Capability (`ACAP`) | High | 0.86 |
| Programmer Capability (`PCAP`) | High | 0.86 |
| Use of Software Tools (`TOOL`) | High | 0.91 |
| All Other 11 Drivers | Nominal | 1.00 |
| **Effort Adjustment Factor (EAF)** | | **0.572** |

$$E_{\text{adjusted}} = E_{\text{nominal}} \times \text{EAF} = 5.03 \times 0.572 \approx \mathbf{2.88\text{ Person-Months}}$$

$$D_{\text{adjusted}} = 2.5 \times (2.88)^{0.38} \approx \mathbf{3.73\text{ Months}}$$

*(Note: COCOMO figures are theoretical software engineering estimates scaled from actual source line counts.)*

---

## 6 — ERD (Entity-Relationship Diagram)

Because Amazon DynamoDB is a NoSQL key-value/document store, the logical data model consists of a core `URL_MAPPING` entity accessed by `CLIENT_REQUEST` workflows (creation, redirection, and QR rendering).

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

### Entity Summary
- **`URL_MAPPING` (Persisted in DynamoDB `url-shortener` table)**:
  - `short_id` (**Primary / Partition Key**, String): Unique 6-character code generated from `[A-Za-z0-9]`.
  - `long_url` (String): Destination URL supplied by the user.

---

## 7 — Data Flow Diagram (DFD)

### Level 0 — Context Diagram

```mermaid
flowchart LR
    User["User / Browser"] -->|"Long URL, Short ID, QR Scan"| System["0.0 Serverless URL Shortener System"]
    System -->|"Short URL, QR Code PNG, 301 Redirect, 404 Page"| User
```

### Level 1 — Detailed System Data Flow

```mermaid
flowchart TD
    User["User / Browser"] -->|"1. Enter long URL"| UI["1.0 Frontend UI (index.html)"]
    UI -->|"2. POST /shorten {url}"| Router["2.0 API Gateway / local_server.py"]
    Router -->|"3. Invoke event"| CreateFn["3.0 Create Short URL (create_url.py)"]
    CreateFn -->|"4. put_item(short_id, long_url)"| DB[("D1: DynamoDB url-shortener")]
    CreateFn -->|"5. {short_url, short_id}"| UI
    UI -->|"6. Render QR Canvas & PNG"| User

    User -->|"7. GET /{short_id} (Click or QR Scan)"| Router
    Router -->|"8. Invoke event"| RedirectFn["4.0 Redirect Handler (redirect_url.py)"]
    RedirectFn -->|"9. get_item(short_id)"| DB
    DB -->|"10. long_url or Missing"| RedirectFn
    RedirectFn -->|"11a. 301 Location: long_url"| User
    RedirectFn -->|"11b. 404 Not Found (error.html)"| User
```

---

## 8 — File Structure of URL Shortener System

```text
url-shortener/
├── create_url.py           # AWS Lambda handler: generates 6-char short_id & writes to DynamoDB (62 lines)
├── redirect_url.py         # AWS Lambda handler: looks up short_id & returns 301 redirect or 404 (35 lines)
├── local_server.py         # Local HTTP server + in-memory DynamoDB shim for localhost:8000 (153 lines)
├── index.html              # Single-page UI: URL form, localhost/prod API routing, QR code & PNG export (1,213 lines)
├── error.html              # Custom styled 404 Link Not Found page (75 lines)
├── README.md               # Comprehensive project & engineering documentation
└── front-end/              # Static S3/CloudFront frontend bundle copy
    ├── index.html          # Frontend landing page with QR code generator (1,174 lines)
    ├── error.html          # Static 404 error page (74 lines)
    └── README.md           # Frontend & AWS CloudFront/S3 deployment documentation
```

---

## 9 — Database Structure

### 9.1 DynamoDB Table Specification

| Property | Value |
| :--- | :--- |
| **Database Engine** | Amazon DynamoDB (NoSQL Key-Value Store) |
| **Table Name** | `url-shortener` |
| **Partition Key (HASH)** | `short_id` (`S` — String) |
| **Sort Key** | None |
| **Local Development Mock** | `_STORE` dictionary via `_InMemoryTable` shim in `local_server.py` |

### 9.2 Item Attribute Schema

| Attribute Name | Data Type | Key Type | Constraints / Format | Example Value |
| :--- | :--- | :--- | :--- | :--- |
| `short_id` | String (`S`) | Partition Key | 6 characters from `A-Z`, `a-z`, `0-9` | `"4VDqLw"` |
| `long_url` | String (`S`) | Non-Key Attribute | Valid `http://` or `https://` URL | `"https://example.com/qr-test"` |

### 9.3 Database Operations & Least-Privilege IAM Policy

- **Write (`create_url.py`)**: `table.put_item(Item={'short_id': short_id, 'long_url': long_url})`
- **Read (`redirect_url.py`)**: `table.get_item(Key={'short_id': short_id})`

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/url-shortener"
    }
  ]
}
```

---

## 10 — Setup & Execution Guide (Localhost & AWS)

### Option A: Run Locally on `localhost`
1. From the workspace root, start the local server:
   ```bash
   py url-shortener/local_server.py
   ```
2. Open **http://localhost:8000** in your browser.
3. Enter any `http://` or `https://` URL and click **Shorten** to generate the short URL and scannable **QR Code** (use the **Short Link | Direct Link** toggle or **Download PNG** as needed).

### Option B: Deploy to AWS
1. **DynamoDB**: Create table `url-shortener` with Partition key `short_id` (String).
2. **Lambda**: Create two Python 3.11/3.12 functions (`create_url.py` and `redirect_url.py`) with `dynamodb:PutItem` and `dynamodb:GetItem` permissions on `arn:aws:dynamodb:*:*:table/url-shortener`.
3. **API Gateway**: Create REST API routes `POST /shorten` → `create_url` and `GET /{short_id}` → `redirect_url` and deploy to stage `prod`.
4. **Frontend**: Host `index.html` and `error.html` on S3 + CloudFront (update the fallback `API_BASE_URL` in `index.html` to your API domain).
5. **Verify with `curl`**:
   ```bash
   curl -X POST https://your-api-id.execute-api.region.amazonaws.com/prod/shorten \
     -H "Content-Type: application/json" \
     -d '{"url": "https://www.google.com"}'
   ```
