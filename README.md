# LangChain Receipt Extractor with Google Vertex AI

This project is a structured data extraction agent that processes screenshots/images of receipts and extracts key details (merchant info, items list, subtotal, tax, total, currency, payment method, etc.) into structured JSON format.

It uses **LangChain** and the **Google Vertex AI** backend via `langchain-google-genai` and authenticates using a Google Cloud Service Account.

## Features
- **Multimodal extraction**: Reads receipt images directly (PNG, JPG, JPEG, etc.).
- **Structured Pydantic output**: Guarantees output formats matching a rigorous receipt data model.
- **Service Account support**: Designed to run securely locally or in production environments using a Google Cloud Service Account.
- **Vertex AI fallback**: Uses the `gemini-2.5-flash` model routed through Vertex AI.

---

## Prerequisites
1. **Python 3.10 or higher**.
2. **Google Cloud Project** with **Vertex AI API** enabled.
3. A **Service Account** with the **Vertex AI User** role (`roles/aiplatform.user`) and its key downloaded as a JSON file.

---

## Installation

1. Clone or navigate to the project directory:
   ```bash
   cd c:/Users/lemon/ricit
   ```

2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Configuration

1. Copy `.env.example` to create your active `.env` file:
   ```bash
   cp .env.example .env
   ```

2. Open the `.env` file and configure the settings:
   - `GOOGLE_CLOUD_PROJECT`: Set to your actual Google Cloud Project ID.
   - `GOOGLE_APPLICATION_CREDENTIALS`: Set to the absolute or relative path to your service account JSON key file.
   - `GOOGLE_CLOUD_LOCATION`: Set to your preferred region (default is `us-central1`).
   - `GOOGLE_GENAI_USE_VERTEXAI`: Keep as `true` to force Vertex AI routing for service accounts.

---

## Usage

You can run the extractor directly from the command line:

```bash
python receipt_extractor.py path/to/your/receipt.jpg
```

### Options
You can also override environment configurations dynamically using CLI arguments:

```bash
python receipt_extractor.py path/to/your/receipt.jpg --project your-gcp-project-id --creds /path/to/key.json --location us-central1
```

---

## Extraction Schema Details

The extractor returns a JSON object following this Pydantic schema:

- **merchant_name**: The name of the merchant/store.
- **merchant_address**: The physical address of the merchant.
- **merchant_phone**: The phone number of the merchant.
- **transaction_date**: The date of the transaction (e.g., `YYYY-MM-DD`).
- **transaction_time**: The time of the transaction.
- **items**: List of items purchased, where each item has:
  - `name`: Item name or description.
  - `quantity`: Quantity purchased (default: `1.0`).
  - `unit_price`: Price of a single unit.
  - `total_price`: Total price of the item line.
- **subtotal**: Subtotal before tax/tip.
- **tax**: Tax amount.
- **tip**: Tip amount.
- **total**: Total amount paid.
- **currency**: Currency of the transaction (e.g., `USD`).
- **payment_method**: Method of payment (e.g., `Cash`, `Visa`, `Mastercard`).
- **confidence_score**: Extraction confidence score between `0.0` and `1.0`.
- **additional_notes**: Any extra notes or special details found on the receipt.
