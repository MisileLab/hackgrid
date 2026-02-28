"""Firestore database service for HackGrid"""

import os
from google.cloud import firestore
from google.api_core.exceptions import GoogleAPIError


def get_firestore_client():
    """Initialize and return Firestore client.

    Uses application default credentials (gcloud auth login for local dev,
    service account key for Cloud Run).

    Returns:
        google.cloud.firestore.Client: Firestore client instance

    Raises:
        GoogleAPIError: If Firestore connection fails
    """
    try:
        project_id = os.getenv("GCP_PROJECT_ID")
        if not project_id:
            raise ValueError("GCP_PROJECT_ID environment variable not set")

        client = firestore.Client(project=project_id, database="default")
        # Test connection by making a simple call
        client.collection("_test").document("_test").get()
        return client
    except Exception as e:
        raise GoogleAPIError(f"Failed to initialize Firestore client: {str(e)}") from e


def get_collection(collection_name: str):
    """Get a Firestore collection reference.

    Args:
        collection_name: Name of the collection

    Returns:
        google.cloud.firestore.CollectionReference
    """
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID environment variable not set")
    client = firestore.Client(project=project_id, database="default")
    return client.collection(collection_name)


def add_document(collection_name: str, data: dict) -> str:
    """Add a new document to a collection.

    Args:
        collection_name: Name of the collection
        data: Dictionary of document data

    Returns:
        str: Document ID
    """
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID environment variable not set")
    client = firestore.Client(project=project_id, database="default")
    _, doc_ref = client.collection(collection_name).add(data)
    return doc_ref.id


def get_document(collection_name: str, document_id: str) -> dict:
    """Get a document from a collection.

    Args:
        collection_name: Name of the collection
        document_id: ID of the document

    Returns:
        dict: Document data (empty dict if not found)
    """
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID environment variable not set")
    client = firestore.Client(project=project_id, database="default")
    doc = client.collection(collection_name).document(document_id).get()
    if doc.exists:  # type: ignore[attr-defined]
        return doc.to_dict() or {}  # type: ignore[attr-defined]
    return {}


def update_document(collection_name: str, document_id: str, data: dict) -> bool:
    """Update a document in a collection.

    Args:
        collection_name: Name of the collection
        document_id: ID of the document
        data: Dictionary of fields to update

    Returns:
        bool: True if successful
    """
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID environment variable not set")
    client = firestore.Client(project=project_id, database="default")
    client.collection(collection_name).document(document_id).update(data)
    return True


def delete_document(collection_name: str, document_id: str) -> bool:
    """Delete a document from a collection.

    Args:
        collection_name: Name of the collection
        document_id: ID of the document

    Returns:
        bool: True if successful
    """
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID environment variable not set")
    client = firestore.Client(project=project_id, database="default")
    client.collection(collection_name).document(document_id).delete()
    return True
