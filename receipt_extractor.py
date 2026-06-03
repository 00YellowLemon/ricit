import os
import base64
import mimetypes
import argparse
import json
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

def get_credentials():
    """Load service account credentials if configured, otherwise returns None to use Application Default Credentials (ADC)."""
    # Try loading from raw JSON string first
    sa_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if sa_json:
        print("[INFO] Loading service account credentials from GOOGLE_SERVICE_ACCOUNT_JSON environment variable.")
        try:
            from google.oauth2 import service_account
            info = json.loads(sa_json)
            return service_account.Credentials.from_service_account_info(
                info,
                scopes=["https://www.googleapis.com/auth/cloud-platform"]
            )
        except ImportError:
            print("[ERROR] 'google-auth' library is not installed. Run 'pip install google-auth' to load credentials.")
            return None
        except Exception as e:
            print(f"[ERROR] Failed to load credentials from GOOGLE_SERVICE_ACCOUNT_JSON: {e}")
            return None

    cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not cred_path:
        print("[INFO] GOOGLE_APPLICATION_CREDENTIALS not set in environment. Using default ADC.")
        return None

    # Check if GOOGLE_APPLICATION_CREDENTIALS contains the actual JSON string
    if cred_path.strip().startswith("{"):
        print("[INFO] GOOGLE_APPLICATION_CREDENTIALS contains inline JSON. Loading directly.")
        try:
            from google.oauth2 import service_account
            info = json.loads(cred_path)
            return service_account.Credentials.from_service_account_info(
                info,
                scopes=["https://www.googleapis.com/auth/cloud-platform"]
            )
        except ImportError:
            print("[ERROR] 'google-auth' library is not installed. Run 'pip install google-auth' to load credentials.")
            return None
        except Exception as e:
            print(f"[ERROR] Failed to parse GOOGLE_APPLICATION_CREDENTIALS as inline JSON: {e}")
            return None

    if not os.path.exists(cred_path):
        print(f"[WARNING] Service account key file not found at: {cred_path}. Using default ADC.")
        return None

    print(f"[INFO] Loading service account credentials from: {cred_path}")
    try:
        from google.oauth2 import service_account
        return service_account.Credentials.from_service_account_file(
            cred_path,
            scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
    except ImportError:
        print("[ERROR] 'google-auth' library is not installed. Run 'pip install google-auth' to load credentials.")
        return None
    except Exception as e:
        print(f"[ERROR] Failed to load credentials from file: {e}")
        return None

def encode_image(image_path: str) -> tuple[str, str]:
    """Encode local image to base64 string and determine mime type."""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Receipt image not found at: {image_path}")

    mime_type, _ = mimetypes.guess_type(image_path)
    if not mime_type:
        mime_type = "image/jpeg"
        print(f"[WARNING] Could not determine mime type for {image_path}. Defaulting to image/jpeg.")

    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode("utf-8")
        
    return encoded_string, mime_type

def extract_receipt_details_from_base64(encoded_image: str, mime_type: str) -> dict:
    """Extract receipt information from a base64 encoded image using a LangChain v1 agent and Google Vertex AI."""
    # Ensure Vertex AI flag is set for the google-genai library
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")

    if not project:
        raise ValueError("GOOGLE_CLOUD_PROJECT environment variable is required when using Vertex AI.")

    # Lazy import of langchain modules to avoid import errors during basic CLI parse
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import HumanMessage
        from langchain.agents import create_agent
    except ImportError as e:
        raise ImportError(
            "Failed to import LangChain Google integration. Make sure you install requirements.txt: "
            "pip install -r requirements.txt"
        ) from e

    credentials = get_credentials()

    # Initialize the Gemini model via Vertex AI backend
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        project=project,
        location=location,
        credentials=credentials,
        temperature=0.0,
        response_mime_type="application/json"
    )

    # Construct the multimodal message
    message = HumanMessage(
        content=[
            {
                "type": "text",
                "text": "Extract all details from this receipt image. Decide the JSON structure yourself based on the content."
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{encoded_image}"
                }
            }
        ]
    )

    # Define dynamic JSON extraction instructions for the agent
    system_prompt = (
        "You are a receipt extraction agent. You will receive an image of a receipt. "
        "Analyze the receipt and extract all details into a JSON object. "
        "Do not use any pre-defined strict schema. You should decide the structure, keys, "
        "and values of the JSON based on what is actually present on the receipt. "
        "Ensure all details like merchant info, items purchased, taxes, totals, dates, "
        "and payment details are fully represented in a clean, logical JSON structure. "
        "Make sure to output valid JSON."
    )

    print("[INFO] Creating LangChain agent...")
    agent = create_agent(
        model=llm,
        tools=[],
        system_prompt=system_prompt
    )

    print("[INFO] Submitting receipt image to Gemini agent via Google Vertex AI...")
    result = agent.invoke({"messages": [message]})
    
    # Retrieve the final response message content
    raw_response = result["messages"][-1].content
    cleaned_response = raw_response.strip()
    
    # Clean markdown format tags if returned by mistake
    if cleaned_response.startswith("```"):
        lines = cleaned_response.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned_response = "\n".join(lines).strip()

    try:
        return json.loads(cleaned_response)
    except json.JSONDecodeError as parse_err:
        print(f"[WARNING] Failed to parse agent response as JSON: {parse_err}")
        print(f"[WARNING] Raw response was: {raw_response}")
        return {"raw_response": raw_response}

def extract_receipt_details(image_path: str) -> dict:
    """Extract receipt information from an image using a LangChain v1 agent and Google Vertex AI."""
    # Encode receipt image
    encoded_image, mime_type = encode_image(image_path)
    return extract_receipt_details_from_base64(encoded_image, mime_type)

def main():
    parser = argparse.ArgumentParser(description="Extract structured receipt data using Google Vertex AI.")
    parser.add_argument("image_path", help="Path to the screenshot/image of the receipt.")
    parser.add_argument("--project", help="Google Cloud Project ID (overrides GOOGLE_CLOUD_PROJECT env var).")
    parser.add_argument("--location", help="Google Cloud Region/Location (overrides GOOGLE_CLOUD_LOCATION env var).")
    parser.add_argument("--creds", help="Path to service account JSON key file.")
    
    args = parser.parse_args()

    # Apply command line overrides to environment
    if args.project:
        os.environ["GOOGLE_CLOUD_PROJECT"] = args.project
    if args.location:
        os.environ["GOOGLE_CLOUD_LOCATION"] = args.location
    if args.creds:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = args.creds

    # Validate project variable
    if not os.environ.get("GOOGLE_CLOUD_PROJECT"):
        print("[ERROR] GOOGLE_CLOUD_PROJECT is not set. Please set it in your .env file or pass via --project.")
        return

    try:
        receipt_data = extract_receipt_details(args.image_path)
        print("\n=== Extraction Result ===")
        # Print pretty JSON representation of the dictionary
        print(json.dumps(receipt_data, indent=2))
    except Exception as e:
        print(f"\n[ERROR] Extraction failed: {e}")

if __name__ == "__main__":
    main()
