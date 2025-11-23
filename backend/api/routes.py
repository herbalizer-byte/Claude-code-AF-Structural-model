"""
FastAPI routes for WENDI AI orchestration.

Provides endpoints for:
- Query routing decisions
- Model selection analysis
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from backend.ai_orchestration.langchain_router import LangChainRouter


# Initialize router
api_router = APIRouter(prefix="/api/query", tags=["query-routing"])

# Initialize the LangChain router (can be injected with dependencies in production)
langchain_router = LangChainRouter()


class QueryRouteRequest(BaseModel):
    """Request model for query routing."""

    query: str = Field(
        ...,
        min_length=1,
        description="The user query to analyze and route",
        example="Design a secure authentication system"
    )
    fallback_from: Optional[str] = Field(
        None,
        description="If this is a fallback request, specify which model failed",
        example="claude"
    )


class QueryRouteResponse(BaseModel):
    """Response model for query routing."""

    model: str = Field(
        ...,
        description="The AI model to use for this query",
        example="claude"
    )
    query_hash: str = Field(
        ...,
        description="SHA-256 hash of the query for provenance",
        example="a3f5..."
    )
    analysis: Dict[str, Any] = Field(
        ...,
        description="Detailed analysis of the query"
    )
    approved: bool = Field(
        ...,
        description="Whether the query was approved (if approval was required)"
    )
    fallback_used: bool = Field(
        ...,
        description="Whether this routing used fallback logic"
    )
    timestamp: float = Field(
        ...,
        description="Unix timestamp when the routing decision was made"
    )
    load_balance_choice: Optional[str] = Field(
        None,
        description="If load balancing was used, which model was chosen"
    )


@api_router.post(
    "/route",
    response_model=QueryRouteResponse,
    status_code=status.HTTP_200_OK,
    summary="Route a query to the appropriate AI model",
    description="""
    Analyzes a user query and determines which AI model should handle it.

    - **Claude**: Strategic queries (architecture, security, governance, analysis)
    - **GPT-5**: Tactical queries (implementation, debugging, code generation, DevOps)

    The endpoint also detects sensitive operations that require HumanTask approval.

    **Note**: This endpoint only returns routing decisions. It does not call AI models.
    """
)
async def route_query(request: QueryRouteRequest) -> QueryRouteResponse:
    """
    Route a query to the appropriate AI model.

    Args:
        request: Query routing request

    Returns:
        QueryRouteResponse with routing decision and metadata

    Raises:
        HTTPException: If query is invalid or approval is denied
    """
    try:
        decision = langchain_router.route(
            query=request.query,
            fallback_from=request.fallback_from,
        )

        return QueryRouteResponse(
            model=decision.model,
            query_hash=decision.query_hash,
            analysis=decision.to_dict()["analysis"],
            approved=decision.approved,
            fallback_used=decision.fallback_used,
            timestamp=decision.timestamp,
            load_balance_choice=decision.load_balance_choice,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@api_router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health check for query routing service"
)
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint.

    Returns:
        Status information
    """
    return {
        "status": "healthy",
        "service": "query-routing",
        "version": "1.0.0"
    }
