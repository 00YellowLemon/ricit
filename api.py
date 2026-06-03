import os
import base64
import mimetypes
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the refactored agent function from receipt_extractor
from receipt_extractor import extract_receipt_details_from_base64

app = FastAPI(
    title="Receipt Extraction Agent API",
    description="API for extracting structured information from receipt images using a LangChain v1 agent and Gemini on Vertex AI.",
    version="1.0.0"
)

# CORS Setup
# Load allowed origins from environment variable (comma separated), default to "*"
cors_origins_raw = os.environ.get("CORS_ORIGINS", "*")
cors_origins = [origin.strip() for origin in cors_origins_raw.split(",") if origin.strip()]

# Determine if credentials should be allowed (not permitted with wildcard "*" in FastAPI/starlette)
allow_credentials = "*" not in cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Base64ExtractRequest(BaseModel):
    base64_data: str
    mime_type: str = "image/jpeg"

@app.get("/health", summary="Health Check")
async def health_check():
    """Returns the operational status of the API."""
    return {"status": "healthy"}

@app.post("/extract/file", summary="Extract from uploaded image file")
async def extract_from_file(file: UploadFile = File(...)):
    """
    Upload an image of a receipt.
    The receipt details will be extracted and returned in a custom JSON format.
    """
    try:
        # Read the file contents
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        # Determine MIME type
        mime_type = file.content_type
        if not mime_type:
            mime_type, _ = mimetypes.guess_type(file.filename or "")
        if not mime_type:
            mime_type = "image/jpeg"

        # Encode bytes to base64
        encoded_image = base64.b64encode(content).decode("utf-8")

        # Run extraction
        result = extract_receipt_details_from_base64(encoded_image, mime_type)
        return result
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process receipt: {str(e)}")

@app.post("/extract/base64", summary="Extract from base64 encoded image string")
async def extract_from_base64(request: Base64ExtractRequest):
    """
    Extract receipt details from a base64-encoded image string.
    Supports raw base64 data strings as well as Data URI formatted strings (e.g., data:image/png;base64,...).
    """
    try:
        base64_data = request.base64_data
        mime_type = request.mime_type

        # Parse Data URI scheme if present (e.g., data:image/png;base64,iVBOR...)
        if base64_data.startswith("data:"):
            try:
                header, base64_data = base64_data.split(",", 1)
                if ";base64" in header:
                    mime_type = header.split(";")[0].replace("data:", "")
            except Exception:
                # Fallback to defaults if header parsing fails
                pass

        if not base64_data:
            raise HTTPException(status_code=400, detail="Base64 data is empty.")

        # Run extraction
        result = extract_receipt_details_from_base64(base64_data, mime_type)
        return result
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process receipt: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    print(f"Starting server on {host}:{port}")
    uvicorn.run("api:app", host=host, port=port, reload=True)
