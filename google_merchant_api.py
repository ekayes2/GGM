"""
Google Merchant Center API - Python Integration
================================================
Connects to the Google Content API for Shopping (Merchant Center API)
using OAuth 2.0 service account or OAuth client credentials.

Requirements:
    pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client

Setup:
    1. Go to https://console.cloud.google.com/
    2. Enable the "Content API for Shopping"
    3. Create credentials (Service Account or OAuth 2.0 Client ID)
    4. Download the JSON key file
    5. Set MERCHANT_ID and credentials path below
"""

import os
import json
from typing import Optional

# Google API libraries
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pickle


# ──────────────────────────────────────────────
# CONFIGURATION — update these values
# ──────────────────────────────────────────────

MERCHANT_ID = "YOUR_MERCHANT_ID"          # e.g. "123456789"
SERVICE_ACCOUNT_FILE = "service_account.json"   # Path to service account JSON
OAUTH_CLIENT_SECRET_FILE = "client_secret.json" # Path to OAuth client secret JSON
TOKEN_PICKLE_FILE = "token.pickle"              # Cached OAuth token (auto-created)

# API scopes required
SCOPES = ["https://www.googleapis.com/auth/content"]


# ──────────────────────────────────────────────
# AUTHENTICATION
# ──────────────────────────────────────────────

def authenticate_service_account(key_file: str = SERVICE_ACCOUNT_FILE):
    """
    Authenticate using a Service Account (recommended for server-side/automated use).
    Download the JSON key from Google Cloud Console > IAM & Admin > Service Accounts.
    """
    credentials = service_account.Credentials.from_service_account_file(
        key_file,
        scopes=SCOPES
    )
    print("✅ Authenticated via Service Account")
    return credentials


def authenticate_oauth(client_secret_file: str = OAUTH_CLIENT_SECRET_FILE,
                        token_file: str = TOKEN_PICKLE_FILE) -> Credentials:
    """
    Authenticate using OAuth 2.0 (for user-based access).
    Opens a browser the first time; caches token for future runs.
    """
    creds: Optional[Credentials] = None

    # Load cached token if it exists
    if os.path.exists(token_file):
        with open(token_file, "rb") as f:
            creds = pickle.load(f)

    # Refresh or re-authenticate if needed
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            print("🔄 Token refreshed")
        else:
            flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
            creds = flow.run_local_server(port=0)
            print("✅ Authenticated via OAuth 2.0")

        # Cache the token
        with open(token_file, "wb") as f:
            pickle.dump(creds, f)

    return creds


# ──────────────────────────────────────────────
# BUILD THE API CLIENT
# ──────────────────────────────────────────────

def build_merchant_service(use_service_account: bool = True):
    """
    Build and return the Google Content API service client.

    Args:
        use_service_account: True = Service Account auth, False = OAuth 2.0
    """
    if use_service_account:
        credentials = authenticate_service_account()
    else:
        credentials = authenticate_oauth()

    service = build("content", "v2.1", credentials=credentials)
    print("🚀 Merchant Center API client ready")
    return service


# ──────────────────────────────────────────────
# EXAMPLE API CALLS
# ──────────────────────────────────────────────

def get_account_info(service, merchant_id: str = MERCHANT_ID):
    """Fetch basic info about your Merchant Center account."""
    try:
        result = service.accounts().get(
            merchantId=merchant_id,
            accountId=merchant_id
        ).execute()
        print(f"\n📦 Account Info:")
        print(f"  Name    : {result.get('name')}")
        print(f"  ID      : {result.get('id')}")
        print(f"  Website : {result.get('websiteUrl')}")
        return result
    except HttpError as e:
        print(f"❌ Error fetching account info: {e}")
        return None


def list_products(service, merchant_id: str = MERCHANT_ID, max_results: int = 10):
    """List products in your Merchant Center account."""
    try:
        result = service.products().list(
            merchantId=merchant_id,
            maxResults=max_results
        ).execute()

        products = result.get("resources", [])
        print(f"\n🛍️  Products ({len(products)} returned):")
        for product in products:
            print(f"  - [{product.get('id')}] {product.get('title')} | "
                  f"Price: {product.get('price', {}).get('value')} "
                  f"{product.get('price', {}).get('currency')}")
        return products
    except HttpError as e:
        print(f"❌ Error listing products: {e}")
        return []


def get_product(service, product_id: str, merchant_id: str = MERCHANT_ID):
    """Fetch a single product by its ID."""
    try:
        result = service.products().get(
            merchantId=merchant_id,
            productId=product_id
        ).execute()
        print(f"\n🔍 Product Details: {json.dumps(result, indent=2)}")
        return result
    except HttpError as e:
        print(f"❌ Error fetching product {product_id}: {e}")
        return None


def insert_product(service, product_data: dict, merchant_id: str = MERCHANT_ID):
    """
    Insert (create or update) a product in Merchant Center.

    Example product_data:
        {
            "offerId": "my-product-001",
            "title": "My Awesome Product",
            "description": "A great product",
            "link": "https://mystore.com/product",
            "imageLink": "https://mystore.com/image.jpg",
            "contentLanguage": "en",
            "targetCountry": "US",
            "channel": "online",
            "availability": "in stock",
            "condition": "new",
            "googleProductCategory": "Apparel & Accessories",
            "price": {"value": "29.99", "currency": "USD"}
        }
    """
    try:
        result = service.products().insert(
            merchantId=merchant_id,
            body=product_data
        ).execute()
        print(f"✅ Product inserted: {result.get('id')}")
        return result
    except HttpError as e:
        print(f"❌ Error inserting product: {e}")
        return None


def delete_product(service, product_id: str, merchant_id: str = MERCHANT_ID):
    """Delete a product from Merchant Center by product ID."""
    try:
        service.products().delete(
            merchantId=merchant_id,
            productId=product_id
        ).execute()
        print(f"🗑️  Product {product_id} deleted successfully")
        return True
    except HttpError as e:
        print(f"❌ Error deleting product {product_id}: {e}")
        return False


def list_product_statuses(service, merchant_id: str = MERCHANT_ID, max_results: int = 10):
    """Check approval/disapproval statuses for products."""
    try:
        result = service.productstatuses().list(
            merchantId=merchant_id,
            maxResults=max_results
        ).execute()

        statuses = result.get("resources", [])
        print(f"\n📊 Product Statuses ({len(statuses)} returned):")
        for status in statuses:
            issues = status.get("itemLevelIssues", [])
            issue_summary = f"{len(issues)} issue(s)" if issues else "No issues"
            print(f"  - {status.get('productId')} | {issue_summary}")
        return statuses
    except HttpError as e:
        print(f"❌ Error fetching product statuses: {e}")
        return []


# ──────────────────────────────────────────────
# MAIN — Demo Usage
# ──────────────────────────────────────────────

if __name__ == "__main__":
    # Choose authentication method:
    # use_service_account=True  → Service Account (recommended for automation)
    # use_service_account=False → OAuth 2.0 (for user-facing apps)

    service = build_merchant_service(use_service_account=True)

    # 1. Get account info
    get_account_info(service)

    # 2. List products
    list_products(service, max_results=5)

    # 3. Check product statuses
    list_product_statuses(service, max_results=5)

    # 4. Insert a sample product (uncomment to test)
    # sample_product = {
    #     "offerId": "test-product-001",
    #     "title": "Test Product",
    #     "description": "A test product for API integration",
    #     "link": "https://example.com/product",
    #     "imageLink": "https://example.com/image.jpg",
    #     "contentLanguage": "en",
    #     "targetCountry": "US",
    #     "channel": "online",
    #     "availability": "in stock",
    #     "condition": "new",
    #     "price": {"value": "19.99", "currency": "USD"}
    # }
    # insert_product(service, sample_product)
