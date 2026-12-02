
import json
import re
import unicodedata

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

KNOWLEDGE_FILE = (
    BASE_DIR / "knowledge" / "sop_knowledge.json"
)

SOURCE_NAME = "GridPulse Training SOP Knowledge Base"

MAX_QUERY_LENGTH = 2000

MAX_SEARCH_RESULTS = 3


def normalize_text(value):

    value = unicodedata.normalize(
        "NFKC",
        value
    )

    value = value.casefold()

    value = re.sub(
        r"[-_/]+",
        " ",
        value
    )

    return " ".join(value.split())


def load_knowledge():

    with KNOWLEDGE_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        documents = json.load(file)

    if not isinstance(documents, list):

        raise ValueError(
            "Knowledge base must contain a list."
        )

    if not documents:

        raise ValueError(
            "Knowledge base cannot be empty."
        )

    required_text_fields = {

        "id",

        "title",

        "version",

        "category"
    }

    required_list_fields = {

        "keywords",

        "applicable_scenarios",

        "guidance",

        "safety_notes"
    }

    seen_ids = set()

    for document in documents:

        if not isinstance(document, dict):

            raise ValueError("Invalid SOP document.")

        for field in required_text_fields:

            value = document.get(field)

            if (
                not isinstance(value, str)
                or not value.strip()
            ):

                raise ValueError(
                    f"Invalid SOP field: {field}"
                )

        for field in required_list_fields:

            value = document.get(field)

            if (

                not isinstance(value, list)

                or not value

                or any(
                    not isinstance(item, str)
                    or not item.strip()
                    for item in value
                )
            ):

                raise ValueError(
                    f"Invalid SOP field: {field}"
                )

        if type(
            document.get("engineer_review_required")
        ) is not bool:

            raise ValueError(
                "Invalid engineer review flag."
            )

        sop_id = document["id"]

        if not re.fullmatch(
            r"GP-SOP-\d{3}",
            sop_id
        ):

            raise ValueError("Invalid SOP identifier.")

        if sop_id in seen_ids:

            raise ValueError("Duplicate SOP identifier.")

        seen_ids.add(sop_id)

    return documents


def knowledge_error():

    return {

        "success": False,

        "environment": "simulation",

        "error": "SOP_KNOWLEDGE_UNAVAILABLE",

        "message": (
            "The SOP knowledge base is unavailable. "
            "Do not invent procedure guidance."
        )
    }


def public_document(document):

    return {

        "id": document["id"],

        "title": document["title"],

        "version": document["version"],

        "category": document["category"],

        "applicable_scenarios":
            document["applicable_scenarios"],

        "guidance": document["guidance"],

        "safety_notes": document["safety_notes"],

        "engineer_review_required":
            document["engineer_review_required"],

        "source": SOURCE_NAME,

        "document_type": "fictional_training_sop"
    }


def keyword_matches(query, keyword):

    normalized_keyword = normalize_text(keyword)

    pattern = (

        r"(?<!\w)"

        + re.escape(normalized_keyword)

        + r"(?!\w)"
    )

    return bool(
        re.search(pattern, query)
    )


def calculate_relevance(query, document):

    score = 0

    matches = []

    for keyword in set(document["keywords"]):

        if keyword_matches(query, keyword):

            normalized = normalize_text(keyword)

            matches.append(keyword)

            # Multi-word phrases receive extra weight.

            score += 4 if " " in normalized else 2

    return score, sorted(matches)


def search_sop(query):

    if (

        not isinstance(query, str)

        or not query.strip()

        or len(query) > MAX_QUERY_LENGTH
    ):

        return {

            "success": False,

            "error": "INVALID_SOP_QUERY"
        }

    try:

        documents = load_knowledge()

    except (OSError, ValueError, TypeError):

        return knowledge_error()

    normalized_query = normalize_text(query)

    candidates = []

    for document in documents:

        score, matches = calculate_relevance(

            normalized_query,

            document
        )

        if score > 0:

            candidates.append({

                **public_document(document),

                "relevance_score": score,

                "matched_keywords": matches
            })

    candidates.sort(

        key=lambda item: (

            -item["relevance_score"],

            item["id"]
        )
    )

    results = candidates[:MAX_SEARCH_RESULTS]

    if not results:

        return {

            "success": True,

            "environment": "simulation",

            "query": query.strip(),

            "grounded": False,

            "count": 0,

            "results": [],

            "message": (
                "No matching training SOP was found. "
                "Ask for clarification or recommend "
                "authorized human review. "
                "Do not invent procedure guidance."
            )
        }

    return {

        "success": True,

        "environment": "simulation",

        "query": query.strip(),

        "grounded": True,

        "retrieval_method": "keyword_matching",

        "count": len(results),

        "results": results,

        "message": (
            "Use only relevant retrieved guidance. "
            "Cite the actual SOP identifier and version."
        )
    }


def get_sop_details(sop_id):

    if (

        not isinstance(sop_id, str)

        or not sop_id.strip()

        or len(sop_id) > 50
    ):

        return {

            "success": False,

            "error": "INVALID_SOP_ID"
        }

    normalized_id = sop_id.strip().upper()

    try:

        documents = load_knowledge()

    except (OSError, ValueError, TypeError):

        return knowledge_error()

    for document in documents:

        if document["id"] == normalized_id:

            return {

                "success": True,

                "environment": "simulation",

                "grounded": True,

                "sop": public_document(document)
            }

    return {

        "success": False,

        "error": "SOP_NOT_FOUND",

        "message": (
            "No SOP exists with this identifier."
        )
    }


def list_available_sops():

    try:

        documents = load_knowledge()

    except (OSError, ValueError, TypeError):

        return knowledge_error()

    return {

        "success": True,

        "environment": "simulation",

        "source": SOURCE_NAME,

        "count": len(documents),

        "sops": [

            {

                "id": document["id"],

                "title": document["title"],

                "version": document["version"],

                "category": document["category"]
            }

            for document in documents
        ]
    }
