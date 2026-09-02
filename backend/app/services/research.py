"""
Company research via OpenAI.
One LLM call per company — cached to cache/research/{company_id}.json forever.
Optionally scrapes the company homepage for richer context before the LLM call.
"""
import json

import requests
from bs4 import BeautifulSoup
from openai import OpenAI

from app import config
from app.core.cache import cached_call
from app.models.domain import Company, CompanyResearch


def _scrape_homepage(domain: str) -> str:
    if not domain:
        return ""
    try:
        url = f"https://{domain}" if not domain.startswith("http") else domain
        resp = requests.get(
            url,
            timeout=8,
            headers={"User-Agent": "Mozilla/5.0 (compatible; outreach-research/1.0)"},
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        meta = soup.find("meta", attrs={"name": "description"})
        meta_text = meta.get("content", "") if meta else ""
        h1 = soup.find("h1")
        h1_text = h1.get_text(strip=True) if h1 else ""
        paras = " ".join(p.get_text(strip=True) for p in soup.find_all("p")[:5])
        return f"{meta_text}\n{h1_text}\n{paras}"[:2000]
    except Exception:
        return ""


def research_company(company: Company, scrape_homepage: bool = True) -> CompanyResearch:
    """Research a company. Result is cached — calling this twice for the same company is free."""

    def _call() -> dict:
        client = OpenAI(api_key=config.OPENAI_API_KEY)

        homepage_text = _scrape_homepage(company.domain) if scrape_homepage else ""
        tech_list = ", ".join(company.technologies[:15]) if company.technologies else "unknown"

        prompt = f"""You are researching a company for a software engineering job outreach.

Company: {company.name}
Industry: {company.industry or "unknown"}
Size: ~{company.employee_count or "unknown"} employees
Description from Apollo: {company.description or "N/A"}
Technologies: {tech_list}
Homepage text: {homepage_text or "N/A"}

Return ONLY valid JSON with exactly these three keys:
{{
  "summary": "2-3 sentence overview of what the company does and their position in the market",
  "hook": "One specific, compelling sentence to open a cold email — reference something concrete (product, mission, a problem they solve, a notable customer type). Avoid 'innovative' or 'cutting-edge'.",
  "tech_notes": "1-2 sentences on their engineering challenges and how a software engineer's work would matter there"
}}"""

        resp = client.chat.completions.create(
            model=config.OPENAI_RESEARCH_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.7,
        )
        return json.loads(resp.choices[0].message.content)

    data = cached_call("research", company.id, _call)

    return CompanyResearch(
        company_id=company.id,
        company_name=company.name,
        summary=data.get("summary", ""),
        hook=data.get("hook", f"I came across {company.name} and was impressed by your work."),
        tech_notes=data.get("tech_notes", ""),
    )
