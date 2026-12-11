"""FastAPI routes for ReviewShield review authenticity, SHAP, collusion graph, and store intelligence."""

from __future__ import annotations

from typing import Callable

from fastapi import APIRouter

from app.ml.review_engine import (
    PageIntelligenceRequest,
    ProductChatRequest,
    ReviewRequest,
    ReviewShieldEngine,
    ScanRequest,
)


def create_reviews_routers(get_review_engine: Callable[[], ReviewShieldEngine]) -> tuple[APIRouter, APIRouter]:
    """Return (api_router under /api/reviews, legacy_router at root for Chrome extension compatibility)."""

    def model_diagnostics() -> dict:
        return get_review_engine().get_model_diagnostics()

    def predict(request: ReviewRequest) -> dict:
        return get_review_engine().predict(request.review)

    def explain(request: ReviewRequest) -> dict:
        return get_review_engine().explain(request.review)

    def page_intelligence(request: PageIntelligenceRequest) -> dict:
        return get_review_engine().page_intelligence(request)

    def product_chat(request: ProductChatRequest) -> dict:
        return get_review_engine().product_chat(request)

    def save_scan(request: ScanRequest) -> dict:
        return get_review_engine().save_scan(request)

    def collusion_graph() -> dict:
        return get_review_engine().get_collusion_graph()

    def scan_history() -> list[dict]:
        return get_review_engine().get_scan_history()

    def scan_details(scan_id: int) -> dict:
        return get_review_engine().get_scan_details(scan_id)

    def _register(router: APIRouter, include_in_schema: bool = True) -> None:
        router.add_api_route("/model-diagnostics", model_diagnostics, methods=["GET"], include_in_schema=include_in_schema)
        router.add_api_route("/predict", predict, methods=["POST"], include_in_schema=include_in_schema)
        router.add_api_route("/explain", explain, methods=["POST"], include_in_schema=include_in_schema)
        router.add_api_route("/page-intelligence", page_intelligence, methods=["POST"], include_in_schema=include_in_schema)
        router.add_api_route("/product-chat", product_chat, methods=["POST"], include_in_schema=include_in_schema)
        router.add_api_route("/save-scan", save_scan, methods=["POST"], include_in_schema=include_in_schema)
        router.add_api_route("/collusion-graph", collusion_graph, methods=["GET"], include_in_schema=include_in_schema)
        router.add_api_route("/scan-history", scan_history, methods=["GET"], include_in_schema=include_in_schema)
        router.add_api_route("/scan-history/{scan_id}", scan_details, methods=["GET"], include_in_schema=include_in_schema)

    api_router = APIRouter(prefix="/api/reviews", tags=["ReviewShield"])
    legacy_router = APIRouter(tags=["ReviewShield Extension Aliases"])
    _register(api_router, include_in_schema=True)
    _register(legacy_router, include_in_schema=False)
    return api_router, legacy_router
