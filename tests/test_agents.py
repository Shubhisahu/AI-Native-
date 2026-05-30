import uuid
import pytest
import httpx
from unittest.mock import patch, AsyncMock, MagicMock

from backbone.db.models import TraceStatus
from backbone.agents.icp_matcher import icp_matcher_node
from backbone.agents.tools.external_tools import search_accounts_apollo
from backbone.integrations.apollo import ApolloIntegration

@pytest.mark.asyncio
@patch("backbone.agents.tools.external_tools.get_valid_api_key")
@patch("backbone.integrations.apollo.httpx.AsyncClient.request")
async def test_apollo_rate_limit_backoff(mock_request, mock_key):
    """
    Test agent resilience: Verify that Apollo adapter handles 429 rate limits 
    by backing off and successfully retrying.
    """
    mock_key.return_value = "REAL_APOLLO_API_KEY"
    
    # 1. Setup mock responses: first response is 429, second is 200 OK with data
    mock_response_429 = MagicMock()
    mock_response_429.status_code = 429
    mock_response_429.headers = {"x-rate-limit-reset-in-seconds": "0.1"} # fast dev reset
    
    mock_response_200 = MagicMock()
    mock_response_200.status_code = 200
    mock_response_200.json.return_value = {
        "organizations": [
            {"name": "Stripe", "primary_domain": "stripe.com", "estimated_num_employees": 120, "industry": "software"}
        ]
    }
    
    mock_request.side_effect = [mock_response_429, mock_response_200]
    
    # 2. Invoke search
    adapter = ApolloIntegration()
    res = await adapter.search_accounts({
        "api_key": "REAL_APOLLO_API_KEY",
        "firmographics": {"headcount_min": 50, "headcount_max": 200, "industries": ["software"]}
    })
    
    # 3. Assertions: request was called twice, returned transformed account
    assert mock_request.call_count == 2
    assert len(res) == 1
    assert res[0]["name"] == "Stripe"


@pytest.mark.asyncio
@patch("backbone.agents.icp_matcher.call_structured_llm")
@patch("backbone.agents.icp_matcher.get_icp_by_id")
@patch("backbone.agents.icp_matcher.search_accounts_apollo")
@patch("backbone.agents.icp_matcher.save_account")
@patch("backbone.agents.icp_matcher.append_trace_step")
async def test_icp_matcher_isolation(
    mock_trace, mock_save, mock_search, mock_get_icp, mock_llm, 
    test_session=MagicMock()
):
    """
    Test agent node in isolation: Verify state mutations and trace step logging 
    inside the icp_matcher_node.
    """
    # 1. Mock DB and tool outputs
    mock_get_icp.return_value = {
        "id": "5058ec0e-a3ab-41c3-8889-4977cc4bcf54",
        "name": "SaaS",
        "firmographics": {"headcount_min": 50}
    }
    mock_search.return_value = [
        {"name": "Stripe", "domain": "stripe.com", "headcount": 120}
    ]
    
    from backbone.agents.icp_matcher import MatchScoreResponse
    mock_llm.return_value = (
        MatchScoreResponse(score=92, reason="Great match for technical profiles"), 
        150
    )
    
    mock_save.return_value = "saved_acct_uuid_stripe"

    # 2. Pass realistic state
    state = {
        "tenant_id": str(uuid.uuid4()),
        "icp_id": "5058ec0e-a3ab-41c3-8889-4977cc4bcf54",
        "run_id": str(uuid.uuid4()),
        "accounts_found": [],
        "errors": []
    }
    config = {"configurable": {"db_session": test_session}}

    # 3. Execute isolated node
    output = await icp_matcher_node(state, config)

    # 4. Assert mutations and traces
    assert len(output["accounts_found"]) == 1
    assert output["accounts_found"][0]["id"] == "saved_acct_uuid_stripe"
    assert output["accounts_found"][0]["icp_score"] == 92
    
    # Verify trace steps were appended
    assert mock_trace.call_count > 0
