"""
DataForSEO MCP Server
Etsy keyword research, competitor analysis, and trend tracking
via DataForSEO API for Portraithy/Sambanis shops.
"""

import json
import base64
import os
from typing import List
import httpx
from pydantic import BaseModel, Field, ConfigDict
from mcp.server.fastmcp import FastMCP

API_BASE = "https://api.dataforseo.com/v3"
DEFAULT_LOCATION = "United States"
DEFAULT_LANGUAGE = "English"
DEFAULT_LIMIT = 50

mcp = FastMCP("dataforseo_mcp")

def _auth_header() -> str:
    login = os.environ.get("DATAFORSEO_LOGIN", "")
    password = os.environ.get("DATAFORSEO_PASSWORD", "")
    if not login or not password:
        raise ValueError("Set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD env vars.")
    return "Basic " + base64.b64encode(f"{login}:{password}".encode()).decode()

def _headers() -> dict:
    return {"Authorization": _auth_header(), "Content-Type": "application/json"}

async def _post(endpoint: str, payload: list) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{API_BASE}{endpoint}", headers=_headers(), json=payload)
        r.raise_for_status()
        return r.json()

async def _get(endpoint: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"{API_BASE}{endpoint}", headers=_headers())
        r.raise_for_status()
        return r.json()

def _results(data: dict) -> list:
    tasks = data.get("tasks", [])
    return (tasks[0].get("result") or []) if tasks else []

def _err(e: Exception) -> str:
    if isinstance(e, httpx.HTTPStatusError):
        code = e.response.status_code
        if code == 401: return "Error: Invalid credentials."
        if code == 402: return "Error: Insufficient balance."
        if code == 429: return "Error: Rate limit exceeded."
        return f"HTTP {code}: {e.response.text[:300]}"
    if isinstance(e, httpx.TimeoutException): return "Error: Request timed out."
    if isinstance(e, ValueError): return f"Config error: {e}"
    return f"Unexpected error: {type(e).__name__}: {e}"

class KeywordsInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    keywords: List[str] = Field(..., min_length=1, max_length=200)
    location_name: str = Field(default=DEFAULT_LOCATION)
    language_name: str = Field(default=DEFAULT_LANGUAGE)
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=1000)

class KeywordInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    keyword: str = Field(..., min_length=1, max_length=200)
    location_name: str = Field(default=DEFAULT_LOCATION)
    language_name: str = Field(default=DEFAULT_LANGUAGE)
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=1000)

class DomainInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    domain: str = Field(..., min_length=3)
    location_name: str = Field(default=DEFAULT_LOCATION)
    language_name: str = Field(default=DEFAULT_LANGUAGE)
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=1000)

class VolumeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    keywords: List[str] = Field(..., min_length=1, max_length=700)
    location_name: str = Field(default=DEFAULT_LOCATION)
    language_name: str = Field(default=DEFAULT_LANGUAGE)

class EmptyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

@mcp.tool(name="dfs_keyword_search_volume", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_keyword_search_volume(params: VolumeInput) -> str:
    """Get monthly search volume, CPC, competition for a list of keywords. Use to validate Etsy tags."""
    try:
        data = await _post("/keywords_data/google/search_volume/live", [{
            "keywords": params.keywords, "location_name": params.location_name, "language_name": params.language_name,
        }])
        results = _results(data)
        if not results:
            return json.dumps({"keywords": [], "message": "No data returned."})
        out = []
        for it in results:
            monthly = it.get("monthly_searches") or []
            out.append({"keyword": it.get("keyword"), "search_volume": it.get("search_volume"),
                "competition_level": it.get("competition_level"), "cpc": it.get("cpc"),
                "monthly_trend": [{"year": m["year"], "month": m["month"], "volume": m["search_volume"]} for m in monthly[-12:]]})
        return json.dumps({"keywords": out, "total": len(out)}, indent=2)
    except Exception as e:
        return _err(e)

@mcp.tool(name="dfs_keyword_ideas", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_keyword_ideas(params: KeywordsInput) -> str:
    """Generate keyword ideas from seed keywords (category-based). Like eRank keyword tool — finds new Etsy tags."""
    try:
        data = await _post("/dataforseo_labs/google/keyword_ideas/live", [{
            "keywords": params.keywords, "location_name": params.location_name,
            "language_name": params.language_name, "limit": params.limit,
        }])
        results = _results(data)
        if not results:
            return json.dumps({"ideas": [], "message": "No keyword ideas found."})
        items = results[0].get("items") or []
        out = sorted([{"keyword": it.get("keyword"),
            "search_volume": it.get("keyword_info", {}).get("search_volume"),
            "competition_level": it.get("keyword_info", {}).get("competition_level"),
            "cpc": it.get("keyword_info", {}).get("cpc")} for it in items],
            key=lambda x: x.get("search_volume") or 0, reverse=True)
        return json.dumps({"ideas": out, "total": len(out)}, indent=2)
    except Exception as e:
        return _err(e)

@mcp.tool(name="dfs_keyword_suggestions", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_keyword_suggestions(params: KeywordInput) -> str:
    """Long-tail suggestions containing seed keyword as substring. E.g. 'portrait' → 'custom portrait painting'."""
    try:
        data = await _post("/dataforseo_labs/google/keyword_suggestions/live", [{
            "keyword": params.keyword, "location_name": params.location_name,
            "language_name": params.language_name, "limit": params.limit,
        }])
        results = _results(data)
        if not results:
            return json.dumps({"suggestions": [], "message": "No suggestions found."})
        items = results[0].get("items") or []
        out = sorted([{"keyword": it.get("keyword"),
            "search_volume": it.get("keyword_info", {}).get("search_volume"),
            "competition_level": it.get("keyword_info", {}).get("competition_level"),
            "cpc": it.get("keyword_info", {}).get("cpc")} for it in items],
            key=lambda x: x.get("search_volume") or 0, reverse=True)
        return json.dumps({"suggestions": out, "total": len(out)}, indent=2)
    except Exception as e:
        return _err(e)

@mcp.tool(name="dfs_related_keywords", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_related_keywords(params: KeywordInput) -> str:
    """Semantically related keywords via Google SERP. Finds unexpected niches and cross-sell opportunities."""
    try:
        data = await _post("/dataforseo_labs/google/related_keywords/live", [{
            "keyword": params.keyword, "location_name": params.location_name,
            "language_name": params.language_name, "limit": params.limit,
        }])
        results = _results(data)
        if not results:
            return json.dumps({"related": [], "message": "No related keywords found."})
        items = results[0].get("items") or []
        out = sorted([{"keyword": it.get("keyword_data", {}).get("keyword"),
            "search_volume": it.get("keyword_data", {}).get("keyword_info", {}).get("search_volume"),
            "competition_level": it.get("keyword_data", {}).get("keyword_info", {}).get("competition_level"),
            "depth": it.get("depth")} for it in items if it.get("keyword_data", {}).get("keyword")],
            key=lambda x: x.get("search_volume") or 0, reverse=True)
        return json.dumps({"related": out, "total": len(out)}, indent=2)
    except Exception as e:
        return _err(e)

@mcp.tool(name="dfs_keyword_trends", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_keyword_trends(params: KeywordsInput) -> str:
    """Historical monthly search volume since 2019. Use for Etsy seasonality planning (Q4 peaks, etc.)."""
    try:
        data = await _post("/dataforseo_labs/google/historical_search_volume/live", [{
            "keywords": params.keywords, "location_name": params.location_name, "language_name": params.language_name,
        }])
        results = _results(data)
        if not results:
            return json.dumps({"trends": [], "message": "No trend data found."})
        items = results[0].get("items") or []
        out = [{"keyword": it.get("keyword"),
            "current_volume": it.get("keyword_info", {}).get("search_volume"),
            "monthly_data": [{"year": m["year"], "month": m["month"], "volume": m["search_volume"]}
                for m in (it.get("keyword_info", {}).get("monthly_searches") or [])]} for it in items]
        return json.dumps({"trends": out}, indent=2)
    except Exception as e:
        return _err(e)

@mcp.tool(name="dfs_domain_keywords", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_domain_keywords(params: DomainInput) -> str:
    """Keywords for a domain — competitor analysis. Use 'etsy.com' for Etsy-wide trends."""
    try:
        data = await _post("/dataforseo_labs/google/keywords_for_site/live", [{
            "target": params.domain, "location_name": params.location_name,
            "language_name": params.language_name, "limit": params.limit,
        }])
        results = _results(data)
        if not results:
            return json.dumps({"keywords": [], "message": "No keywords found for this domain."})
        items = results[0].get("items") or []
        out = sorted([{"keyword": it.get("keyword"),
            "search_volume": it.get("keyword_info", {}).get("search_volume"),
            "competition_level": it.get("keyword_info", {}).get("competition_level"),
            "cpc": it.get("keyword_info", {}).get("cpc")} for it in items],
            key=lambda x: x.get("search_volume") or 0, reverse=True)
        return json.dumps({"keywords": out, "total": len(out)}, indent=2)
    except Exception as e:
        return _err(e)

@mcp.tool(name="dfs_account_balance", annotations={"readOnlyHint": True, "destructiveHint": False})
async def dfs_account_balance(params: EmptyInput) -> str:
    """Check current DataForSEO account balance in USD."""
    try:
        data = await _get("/appendix/user_data")
        tasks = data.get("tasks", [])
        if not tasks:
            return "Could not retrieve account data."
        result = (tasks[0].get("result") or [{}])[0]
        return json.dumps({"balance_usd": result.get("money_balance"), "login": result.get("login")}, indent=2)
    except Exception as e:
        return _err(e)

if __name__ == "__main__":
    mcp.run()
