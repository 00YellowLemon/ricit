import os
import sys

def test_imports():
    print("[TEST] Checking required imports and version compliance...")
    required_libraries = [
        ("dotenv", "python-dotenv"),
        ("pydantic", "pydantic"),
        ("google.auth", "google-auth"),
        ("langchain_core", "langchain-core"),
        ("langchain_google_genai", "langchain-google-genai")
    ]
    
    missing = []
    for lib, package in required_libraries:
        try:
            mod = __import__(lib)
            # Retrieve version if available
            version = getattr(mod, "__version__", None)
            if not version and lib == "langchain_google_genai":
                try:
                    import importlib.metadata
                    version = importlib.metadata.version("langchain-google-genai")
                except Exception:
                    version = "Installed (unknown version)"
            
            version_str = f" (version: {version})" if version else ""
            print(f"  - {package}: Installed{version_str}.")
        except ImportError:
            print(f"  - {package}: MISSING.")
            missing.append(package)
            
    if missing:
        print("\n[WARNING] Some packages are missing. Run this command to install:")
        print(f"  pip install -r requirements.txt")
    else:
        print("\n[SUCCESS] All dependencies are installed!")
        
        # Verify specific LangChain version compatibility
        try:
            import langchain
            import langchain_core
            import importlib.metadata
            
            lc_ver = langchain.__version__
            lc_core_ver = langchain_core.__version__
            
            try:
                lc_gg_ver = importlib.metadata.version("langchain-google-genai")
            except Exception:
                lc_gg_ver = "unknown"
                
            print("\n[COMPLIANCE CHECK] LangChain v1 compatibility verification:")
            
            # Verify langchain version 1.x
            if lc_ver.startswith("1."):
                print(f"  - langchain version {lc_ver}: COMPLIANT (v1.x LTS)")
            else:
                print(f"  - WARNING: langchain version {lc_ver} is not v1.x!")
                
            # Verify langchain-core version 1.x
            if lc_core_ver.startswith("1."):
                print(f"  - langchain-core version {lc_core_ver}: COMPLIANT (v1.x LTS)")
            else:
                print(f"  - WARNING: langchain-core version {lc_core_ver} is not v1.x!")
                
            # Verify langchain-google-genai version >= 4.0
            try:
                major_gg = int(lc_gg_ver.split(".")[0])
                if major_gg >= 4:
                    print(f"  - langchain-google-genai version {lc_gg_ver}: COMPLIANT (>= 4.0 for Vertex AI)")
                else:
                    print(f"  - WARNING: langchain-google-genai version {lc_gg_ver} is < 4.0!")
            except Exception:
                print(f"  - langchain-google-genai version {lc_gg_ver}: (Version could not be validated)")
        except ImportError:
            pass

def test_env():
    print("[TEST] Checking environment variables...")
    # Load env just in case
    from dotenv import load_dotenv
    load_dotenv()
    
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    sa_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    
    if not project:
        print("  - GOOGLE_CLOUD_PROJECT: NOT SET (Please configure in .env)")
    else:
        print(f"  - GOOGLE_CLOUD_PROJECT: '{project}'")
        
    if sa_json:
        print("  - GOOGLE_SERVICE_ACCOUNT_JSON: SET (direct JSON string configuration)")
    elif creds_path:
        print(f"  - GOOGLE_APPLICATION_CREDENTIALS: '{creds_path}'")
        if creds_path.strip().startswith("{"):
            print("    * Configured with inline JSON string.")
        elif os.path.exists(creds_path):
            print("    * File exists.")
        else:
            print("    * WARNING: Key file does not exist at this path.")
    else:
        print("  - GOOGLE_APPLICATION_CREDENTIALS: NOT SET (Please configure in .env)")
        print("  - GOOGLE_SERVICE_ACCOUNT_JSON: NOT SET (Please configure in .env)")

if __name__ == "__main__":
    print("=== Receipt Extractor Setup Verification ===\n")
    test_imports()
    print()
    test_env()
    print("\nVerification process complete.")
