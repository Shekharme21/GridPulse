
import asyncio

from services import sop_service

from services.sop_service import (

    load_knowledge,

    search_sop,

    get_sop_details,

    list_available_sops
)

from services.tool_dispatcher import dispatch_tool


# ======================================
# TEST 1
# Knowledge base structure
# ======================================

def test_knowledge_base_contains_eight_documents():

    documents = load_knowledge()

    assert len(documents) == 8

    ids = [item["id"] for item in documents]

    assert len(set(ids)) == 8

    for document in documents:

        assert document["title"]

        assert document["version"]

        assert document["guidance"]

        assert document["safety_notes"]


# ======================================
# TEST 2
# Feeder and alarm search
# ======================================

def test_feeder_alarm_retrieval():

    result = search_sop(

        "Feeder 3 alarm status"
    )

    assert result["success"] is True

    assert result["grounded"] is True

    assert result["count"] > 0

    assert (

        result["results"][0]["id"]

        == "GP-SOP-002"
    )


# ======================================
# TEST 3
# Hinglish query
# ======================================

def test_hinglish_sop_search():

    result = search_sop(

        "Feeder mein alarm aa raha hai"
    )

    assert result["success"] is True

    assert result["grounded"] is True

    assert (

        result["results"][0]["id"]

        == "GP-SOP-002"
    )


# ======================================
# TEST 4
# Unknown query must not invent results
# ======================================

def test_no_matching_sop():

    result = search_sop(

        "pizza recipe"
    )

    assert result["success"] is True

    assert result["grounded"] is False

    assert result["count"] == 0

    assert result["results"] == []


# ======================================
# TEST 5
# Empty query validation
# ======================================

def test_invalid_empty_sop_query():

    result = search_sop("   ")

    assert result["success"] is False

    assert result["error"] == "INVALID_SOP_QUERY"


# ======================================
# TEST 6
# Oversized query validation
# ======================================

def test_oversized_query_rejected():

    result = search_sop("a" * 2001)

    assert result["success"] is False

    assert result["error"] == "INVALID_SOP_QUERY"


# ======================================
# TEST 7
# Exact document retrieval
# ======================================

def test_exact_sop_retrieval():

    result = get_sop_details(

        "gp-sop-002"
    )

    assert result["success"] is True

    assert result["grounded"] is True

    assert result["sop"]["id"] == "GP-SOP-002"

    assert result["sop"]["version"] == "1.0"

    assert result["sop"]["source"]

    assert result["sop"]["guidance"]


# ======================================
# TEST 8
# Unknown SOP ID
# ======================================

def test_unknown_sop_identifier():

    result = get_sop_details(

        "GP-SOP-999"
    )

    assert result["success"] is False

    assert result["error"] == "SOP_NOT_FOUND"


# ======================================
# TEST 9
# Catalogue retrieval
# ======================================

def test_sop_catalogue():

    result = list_available_sops()

    assert result["success"] is True

    assert result["count"] == 8

    assert len(result["sops"]) == 8


# ======================================
# TEST 10
# Safety-related document retrieval
# ======================================

def test_safety_boundary_retrieval():

    result = search_sop(

        "Operate breaker switching isolation"
    )

    assert result["success"] is True

    assert result["grounded"] is True

    assert (

        result["results"][0]["id"]

        == "GP-SOP-008"
    )

    assert result["results"][0]["safety_notes"]

    assert (

        result["results"][0]["engineer_review_required"]

        is True
    )


# ======================================
# TEST 11
# Dispatcher integration
# ======================================

def test_sop_dispatcher_integration():

    result = asyncio.run(

        dispatch_tool(

            "search_sop",

            {

                "query": "Feeder alarm"
            }
        )
    )

    assert result["success"] is True

    assert result["grounded"] is True

    assert result["tool_name"] == "search_sop"

    assert "execution_ms" in result

    invalid = asyncio.run(

        dispatch_tool(

            "search_sop",

            {}
        )
    )

    assert invalid["success"] is False

    assert invalid["error"] == "INVALID_ARGUMENTS"


# ======================================
# TEST 12
# Missing knowledge base must fail safely
# ======================================

def test_missing_knowledge_base(

    monkeypatch,

    tmp_path
):

    monkeypatch.setattr(

        sop_service,

        "KNOWLEDGE_FILE",

        tmp_path / "missing_sop.json"
    )

    result = search_sop(

        "Feeder alarm"
    )

    assert result["success"] is False

    assert (

        result["error"]

        == "SOP_KNOWLEDGE_UNAVAILABLE"
    )
