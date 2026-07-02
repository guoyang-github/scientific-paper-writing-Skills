#!/usr/bin/env python3
"""
Literature Database Search Script
Unified query interface for OpenAlex, Semantic Scholar, PubMed, arXiv, and bioRxiv.
Supports parallel search, deduplication, and ranking by citations or relevance.
"""

import argparse
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import requests


# Common normalized result schema
RESULT_FIELDS = [
    "id", "title", "authors", "year", "doi", "pmid", "arxiv_id",
    "url", "source", "abstract", "citations", "relevance_score",
    "journal", "volume", "issue", "pages", "open_access", "pdf_url"
]


def normalize_result(raw: Dict, source: str) -> Dict:
    """Normalize a raw result from any database to the common schema."""
    result = {}
    for field in RESULT_FIELDS:
        result[field] = raw.get(field)
    result["source"] = source
    # Ensure numeric fields are integers or None
    for field in ("citations", "relevance_score"):
        try:
            result[field] = int(result[field]) if result[field] is not None else 0
        except (ValueError, TypeError):
            result[field] = 0
    # Year as string or empty
    if result.get("year") is not None:
        result["year"] = str(result["year"])
    else:
        result["year"] = ""
    # Authors as a single string for backward compatibility
    authors = result.get("authors")
    if isinstance(authors, list):
        result["authors"] = ", ".join(authors)
    elif authors is None:
        result["authors"] = "Unknown"
    return result


def clean_doi(doi: str) -> str:
    """Normalize a DOI string."""
    if not doi:
        return ""
    doi = doi.strip()
    if doi.lower().startswith("doi:"):
        doi = doi[4:].strip()
    if doi.lower().startswith("https://doi.org/"):
        doi = doi[16:].strip()
    if doi.lower().startswith("http://doi.org/"):
        doi = doi[15:].strip()
    return doi


def clean_title(title: str) -> str:
    """Normalize a title for deduplication."""
    if not title:
        return ""
    title = title.lower()
    title = re.sub(r"[^a-z0-9]", "", title)
    return title


class BaseSearcher:
    """Base class for database searchers."""

    source = "base"

    def __init__(self, api_key: Optional[str] = None, email: Optional[str] = None):
        self.api_key = api_key
        self.email = email
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "ScientificLiteratureReview/1.0 (Multi-Database Search Tool)"
        })

    def search(self, query: str, max_results: int = 50,
               year_start: Optional[int] = None,
               year_end: Optional[int] = None) -> List[Dict]:
        """Search the database and return normalized results."""
        raise NotImplementedError

    def _rate_limit(self, seconds: float = 0.2):
        time.sleep(seconds)


class OpenAlexSearcher(BaseSearcher):
    """Search OpenAlex (free, no API key required)."""

    source = "openalex"
    base_url = "https://api.openalex.org"

    def __init__(self, api_key: Optional[str] = None, email: Optional[str] = None):
        super().__init__(api_key=api_key, email=email)
        self.mailto = email or os.getenv("OPENALEX_MAILTO", "")

    def search(self, query: str, max_results: int = 50,
               year_start: Optional[int] = None,
               year_end: Optional[int] = None) -> List[Dict]:
        results = []
        cursor = "*"
        per_page = min(200, max_results)
        select = "id,doi,title,publication_year,authorships,abstract_inverted_index,cited_by_count,open_access,biblio"

        filters = []
        if year_start and year_end:
            filters.append(f"publication_year:{year_start}-{year_end}")
        elif year_start:
            filters.append(f"publication_year:{year_start}-")
        elif year_end:
            filters.append(f"publication_year:-{year_end}")

        while len(results) < max_results:
            params = {
                "search": query,
                "per_page": per_page,
                "cursor": cursor,
                "select": select,
            }
            if filters:
                params["filter"] = ",".join(filters)
            if self.mailto:
                params["mailto"] = self.mailto

            try:
                response = self.session.get(f"{self.base_url}/works",
                                            params=params, timeout=30)
                response.raise_for_status()
                data = response.json()

                for work in data.get("results", []):
                    results.append(self._normalize(work))
                    if len(results) >= max_results:
                        break

                cursor = data.get("meta", {}).get("next_cursor")
                if not cursor:
                    break
                self._rate_limit(0.1)
            except requests.RequestException as e:
                print(f"OpenAlex search error: {e}", file=sys.stderr)
                break

        return results[:max_results]

    def _normalize(self, work: Dict) -> Dict:
        authors = []
        for authorship in work.get("authorships", []):
            author = authorship.get("author", {})
            name = author.get("display_name", "")
            if name:
                authors.append(name)

        # Reconstruct abstract from inverted index if available
        abstract = ""
        inv_idx = work.get("abstract_inverted_index")
        if inv_idx:
            try:
                word_positions = []
                for word, positions in inv_idx.items():
                    for pos in positions:
                        word_positions.append((pos, word))
                word_positions.sort()
                abstract = " ".join(word for _, word in word_positions)
            except Exception:
                abstract = ""

        biblio = work.get("biblio", {})
        open_access = work.get("open_access", {}) or {}

        return normalize_result({
            "id": work.get("id"),
            "title": work.get("display_name") or work.get("title"),
            "authors": authors,
            "year": work.get("publication_year"),
            "doi": clean_doi(work.get("doi") or ""),
            "url": open_access.get("oa_url") or (f"https://doi.org/{work.get('doi')}" if work.get("doi") else ""),
            "abstract": abstract,
            "citations": work.get("cited_by_count", 0),
            "relevance_score": work.get("relevance_score", 0),
            "journal": biblio.get("venue") or biblio.get("journal"),
            "volume": biblio.get("volume"),
            "issue": biblio.get("issue"),
            "pages": biblio.get("first_page") + (f"-{biblio.get('last_page')}" if biblio.get("last_page") else "") if biblio.get("first_page") else None,
            "open_access": open_access.get("is_oa", False),
            "pdf_url": open_access.get("oa_url"),
        }, source=self.source)


class SemanticScholarSearcher(BaseSearcher):
    """Search Semantic Scholar (free, API key optional for higher limits)."""

    source = "semantic_scholar"
    base_url = "https://api.semanticscholar.org/graph/v1"

    def __init__(self, api_key: Optional[str] = None, email: Optional[str] = None):
        super().__init__(api_key=api_key, email=email)
        self.api_key = api_key or os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
        if self.api_key:
            self.session.headers.update({"x-api-key": self.api_key})

    def search(self, query: str, max_results: int = 50,
               year_start: Optional[int] = None,
               year_end: Optional[int] = None) -> List[Dict]:
        fields = "paperId,title,authors,year,doi,citationCount,influentialCitationCount,abstract,venue,publicationVenue,openAccessPdf,fieldsOfStudy"
        results = []
        offset = 0
        limit = min(100, max_results)

        while len(results) < max_results:
            params = {
                "query": query,
                "fields": fields,
                "limit": limit,
                "offset": offset,
            }
            if year_start:
                params["publicationDateOrYear"] = f"{year_start}:"
                if year_end:
                    params["publicationDateOrYear"] = f"{year_start}:{year_end}"
            elif year_end:
                params["publicationDateOrYear"] = f":{year_end}"

            try:
                response = self.session.get(f"{self.base_url}/paper/search",
                                            params=params, timeout=30)
                if response.status_code == 429:
                    print("Semantic Scholar rate limit reached. Consider providing an API key.", file=sys.stderr)
                    break
                response.raise_for_status()
                data = response.json()

                papers = data.get("data", [])
                if not papers:
                    break

                for paper in papers:
                    results.append(self._normalize(paper))
                    if len(results) >= max_results:
                        break

                offset += len(papers)
                self._rate_limit(0.2)
            except requests.RequestException as e:
                print(f"Semantic Scholar search error: {e}", file=sys.stderr)
                break

        return results[:max_results]

    def _normalize(self, paper: Dict) -> Dict:
        authors = [a.get("name") for a in paper.get("authors", []) if a.get("name")]
        venue = paper.get("venue") or ""
        if not venue and paper.get("publicationVenue"):
            venue = paper.get("publicationVenue", {}).get("name", "")
        doi = clean_doi(paper.get("doi") or "")
        open_access_pdf = paper.get("openAccessPdf") or {}
        return normalize_result({
            "id": paper.get("paperId"),
            "title": paper.get("title"),
            "authors": authors,
            "year": paper.get("year"),
            "doi": doi,
            "url": f"https://doi.org/{doi}" if doi else f"https://www.semanticscholar.org/paper/{paper.get('paperId', '')}",
            "abstract": paper.get("abstract"),
            "citations": paper.get("citationCount", 0),
            "relevance_score": paper.get("influentialCitationCount", 0),
            "journal": venue,
            "open_access": bool(open_access_pdf.get("url")),
            "pdf_url": open_access_pdf.get("url"),
        }, source=self.source)


class PubMedSearcher(BaseSearcher):
    """Search PubMed via NCBI E-utilities (API key optional)."""

    source = "pubmed"
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"

    def __init__(self, api_key: Optional[str] = None, email: Optional[str] = None):
        super().__init__(api_key=api_key, email=email)
        self.api_key = api_key or os.getenv("NCBI_API_KEY", "")
        self.email = email or os.getenv("NCBI_EMAIL", "")
        self.delay = 0.11 if self.api_key else 0.34

    def search(self, query: str, max_results: int = 50,
               year_start: Optional[int] = None,
               year_end: Optional[int] = None) -> List[Dict]:
        full_query = query
        if year_start or year_end:
            start = year_start or "1900"
            end = year_end or datetime.now().strftime("%Y")
            full_query += f" AND {start}:{end}[Publication Date]"

        params = {
            "db": "pubmed",
            "term": full_query,
            "retmax": max_results,
            "retmode": "json",
        }
        if self.email:
            params["email"] = self.email
        if self.api_key:
            params["api_key"] = self.api_key

        try:
            response = self.session.get(self.base_url + "esearch.fcgi",
                                        params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            pmids = data["esearchresult"].get("idlist", [])
        except (requests.RequestException, KeyError, json.JSONDecodeError) as e:
            print(f"PubMed search error: {e}", file=sys.stderr)
            return []

        return self.fetch_metadata(pmids[:max_results])

    def fetch_metadata(self, pmids: List[str]) -> List[Dict]:
        if not pmids:
            return []

        results = []
        batch_size = 200
        for i in range(0, len(pmids), batch_size):
            batch = pmids[i:i + batch_size]
            params = {
                "db": "pubmed",
                "id": ",".join(batch),
                "retmode": "xml",
                "rettype": "abstract",
            }
            if self.email:
                params["email"] = self.email
            if self.api_key:
                params["api_key"] = self.api_key

            try:
                response = self.session.get(self.base_url + "efetch.fcgi",
                                            params=params, timeout=60)
                response.raise_for_status()
                root = ET.fromstring(response.content)
                for article in root.findall(".//PubmedArticle"):
                    meta = self._extract(article)
                    if meta:
                        results.append(meta)
                time.sleep(self.delay)
            except Exception as e:
                print(f"PubMed metadata fetch error: {e}", file=sys.stderr)
                continue

        return results

    def _extract(self, article: ET.Element) -> Optional[Dict]:
        try:
            medline = article.find(".//MedlineCitation")
            art = medline.find(".//Article")
            journal = art.find(".//Journal")

            pmid = medline.findtext(".//PMID", "")

            doi = None
            for article_id in article.findall(".//ArticleId"):
                if article_id.get("IdType") == "doi":
                    doi = article_id.text
                    break

            authors = []
            author_list = art.find(".//AuthorList")
            if author_list is not None:
                for author in author_list.findall(".//Author"):
                    last = author.findtext(".//LastName", "")
                    fore = author.findtext(".//ForeName", "")
                    if last:
                        authors.append(f"{last}, {fore}" if fore else last)

            year = art.findtext(".//Journal/JournalIssue/PubDate/Year", "")
            if not year:
                medline_date = art.findtext(".//Journal/JournalIssue/PubDate/MedlineDate", "")
                match = re.search(r"\d{4}", medline_date or "")
                if match:
                    year = match.group()

            abstract_parts = []
            abstract_elem = art.find(".//Abstract")
            if abstract_elem is not None:
                for text in abstract_elem.findall(".//AbstractText"):
                    label = text.get("Label")
                    part = text.text or ""
                    if label and part:
                        abstract_parts.append(f"{label}: {part}")
                    elif part:
                        abstract_parts.append(part)
            abstract = " ".join(abstract_parts)

            return normalize_result({
                "id": f"pmid:{pmid}",
                "pmid": pmid,
                "title": art.findtext(".//ArticleTitle", ""),
                "authors": authors,
                "year": year,
                "doi": clean_doi(doi or ""),
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "abstract": abstract,
                "citations": 0,
                "journal": journal.findtext(".//Title", ""),
                "volume": journal.findtext(".//JournalIssue/Volume", ""),
                "issue": journal.findtext(".//JournalIssue/Issue", ""),
                "pages": art.findtext(".//Pagination/MedlinePgn", ""),
                "open_access": False,
            }, source=self.source)
        except Exception as e:
            print(f"PubMed XML extraction error: {e}", file=sys.stderr)
            return None


class ArXivSearcher(BaseSearcher):
    """Search arXiv via the Atom API (free, no API key)."""

    source = "arxiv"
    base_url = "http://export.arxiv.org/api/query"

    def search(self, query: str, max_results: int = 50,
               year_start: Optional[int] = None,
               year_end: Optional[int] = None) -> List[Dict]:
        # Map spaces to AND for arXiv search syntax
        search_query = quote_plus(query.replace(" ", " AND "))
        date_filter = ""
        if year_start:
            date_filter += f"+AND+submittedDate:[{year_start}0101"
            if year_end:
                date_filter += f"+TO+{year_end}1231]"
            else:
                date_filter += "*]"
        elif year_end:
            date_filter += f"+AND+submittedDate:[*+TO+{year_end}1231]"

        results = []
        start = 0
        per_page = min(200, max_results)
        ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

        while len(results) < max_results:
            params = {
                "search_query": f"all:{search_query}{date_filter}",
                "start": start,
                "max_results": per_page,
                "sortBy": "relevance",
                "sortOrder": "descending",
            }
            try:
                response = self.session.get(self.base_url, params=params, timeout=30)
                response.raise_for_status()
                root = ET.fromstring(response.content)
                entries = root.findall("atom:entry", ns)
                if not entries:
                    break

                for entry in entries:
                    results.append(self._normalize(entry, ns))
                    if len(results) >= max_results:
                        break

                start += len(entries)
                self._rate_limit(0.3)
            except requests.RequestException as e:
                print(f"arXiv search error: {e}", file=sys.stderr)
                break
            except ET.ParseError as e:
                print(f"arXiv XML parse error: {e}", file=sys.stderr)
                break

        return results[:max_results]

    def _normalize(self, entry: ET.Element, ns: Dict) -> Dict:
        arxiv_id = entry.findtext("atom:id", "", ns)
        if arxiv_id:
            arxiv_id = arxiv_id.split("/abs/")[-1]

        authors = []
        for author in entry.findall("atom:author", ns):
            name = author.findtext("atom:name", "", ns)
            if name:
                authors.append(name)

        published = entry.findtext("atom:published", "", ns)
        year = published[:4] if published else ""

        pdf_link = None
        for link in entry.findall("atom:link", ns):
            if link.get("title") == "pdf":
                pdf_link = link.get("href")
                break

        doi_elem = entry.find("arxiv:doi", ns)
        doi = clean_doi(doi_elem.text if doi_elem is not None else "")

        return normalize_result({
            "id": arxiv_id,
            "arxiv_id": arxiv_id,
            "title": entry.findtext("atom:title", "", ns).strip().replace("\n", " "),
            "authors": authors,
            "year": year,
            "doi": doi,
            "url": entry.findtext("atom:id", "", ns),
            "abstract": entry.findtext("atom:summary", "", ns).strip().replace("\n", " "),
            "citations": 0,
            "journal": entry.findtext("arxiv:journal_ref", "", ns),
            "open_access": True,
            "pdf_url": pdf_link,
        }, source=self.source)


class BioRxivSearcher(BaseSearcher):
    """
    Search bioRxiv/medRxiv via the content API.
    The public API is date-range based, so results are filtered client-side by query terms.
    """

    source = "biorxiv"
    base_url = "https://api.biorxiv.org/details/biorxiv"

    def search(self, query: str, max_results: int = 50,
               year_start: Optional[int] = None,
               year_end: Optional[int] = None) -> List[Dict]:
        now = datetime.now()
        end = now.strftime("%Y-%m-%d")
        if year_end:
            end = f"{year_end}-12-31"
        if year_start:
            start = f"{year_start}-01-01"
        else:
            # Default to last 2 years to keep requests reasonable
            start = (now.replace(year=now.year - 2)).strftime("%Y-%m-%d")

        terms = [t.lower() for t in query.split() if len(t) > 2]
        results = []
        cursor = 0
        per_page = min(100, max_results)

        while len(results) < max_results:
            url = f"{self.base_url}/{start}/{end}/{cursor}/{per_page}/json"
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                data = response.json()
                papers = data.get("collection", [])
                if not papers:
                    break

                for paper in papers:
                    text = f"{paper.get('title', '')} {paper.get('abstract', '')}".lower()
                    if all(term in text for term in terms):
                        results.append(self._normalize(paper))
                        if len(results) >= max_results:
                            break

                if len(papers) < per_page:
                    break
                cursor += per_page
                self._rate_limit(0.3)
            except requests.RequestException as e:
                print(f"bioRxiv search error: {e}", file=sys.stderr)
                break

        return results[:max_results]

    def _normalize(self, paper: Dict) -> Dict:
        doi = clean_doi(paper.get("doi") or "")
        return normalize_result({
            "id": paper.get("doi"),
            "title": paper.get("title"),
            "authors": paper.get("authors", "Unknown"),
            "year": paper.get("date", "")[:4] if paper.get("date") else "",
            "doi": doi,
            "url": paper.get("url") or (f"https://doi.org/{doi}" if doi else ""),
            "abstract": paper.get("abstract"),
            "citations": 0,
            "journal": "bioRxiv",
            "open_access": True,
            "pdf_url": paper.get("jatsxml"),
        }, source=self.source)


DATABASES = {
    "openalex": OpenAlexSearcher,
    "semantic_scholar": SemanticScholarSearcher,
    "pubmed": PubMedSearcher,
    "arxiv": ArXivSearcher,
    "biorxiv": BioRxivSearcher,
}


def run_search(databases: List[str], query: str, max_results: int,
               year_start: Optional[int], year_end: Optional[int],
               api_key: Optional[str], email: Optional[str]) -> List[Dict]:
    """Run searches across selected databases in parallel."""
    all_results = []

    def search_one(source: str) -> List[Dict]:
        print(f"Searching {source}...", file=sys.stderr)
        searcher_cls = DATABASES[source]
        searcher = searcher_cls(api_key=api_key, email=email)
        return searcher.search(query, max_results=max_results,
                               year_start=year_start, year_end=year_end)

    with ThreadPoolExecutor(max_workers=min(len(databases), 5)) as executor:
        future_to_source = {executor.submit(search_one, s): s for s in databases}
        for future in as_completed(future_to_source):
            source = future_to_source[future]
            try:
                results = future.result()
                print(f"  {source}: {len(results)} results", file=sys.stderr)
                all_results.extend(results)
            except Exception as e:
                print(f"  {source} failed: {e}", file=sys.stderr)

    return all_results


def deduplicate_results(results: List[Dict]) -> List[Dict]:
    """Remove duplicates using DOI first, then normalized title."""
    seen_dois = set()
    seen_titles = set()
    unique = []

    for result in results:
        doi = clean_doi(result.get("doi", ""))
        title = clean_title(result.get("title", ""))

        if doi and doi in seen_dois:
            continue
        if not doi and title and title in seen_titles:
            continue

        if doi:
            seen_dois.add(doi)
        if title:
            seen_titles.add(title)

        unique.append(result)

    return unique


def rank_results(results: List[Dict], criteria: str = "citations") -> List[Dict]:
    """Rank results by citations, year, or relevance score."""
    if criteria == "citations":
        return sorted(results, key=lambda x: x.get("citations", 0), reverse=True)
    elif criteria == "year":
        return sorted(results, key=lambda x: x.get("year", ""), reverse=True)
    elif criteria == "relevance":
        return sorted(results, key=lambda x: x.get("relevance_score", 0), reverse=True)
    return results


def filter_by_year(results: List[Dict], start_year: Optional[int] = None,
                   end_year: Optional[int] = None) -> List[Dict]:
    """Filter results by publication year range."""
    filtered = []
    for result in results:
        try:
            year = int(result.get("year", 0))
            if start_year and year < start_year:
                continue
            if end_year and year > end_year:
                continue
            filtered.append(result)
        except (ValueError, TypeError):
            filtered.append(result)
    return filtered


def generate_search_summary(results: List[Dict]) -> Dict:
    """Generate summary statistics for search results."""
    summary = {
        "total_results": len(results),
        "sources": {},
        "year_distribution": {},
        "open_access_count": 0,
        "avg_citations": 0.0,
        "total_citations": 0,
    }
    citations = []

    for result in results:
        source = result.get("source", "Unknown")
        summary["sources"][source] = summary["sources"].get(source, 0) + 1

        year = result.get("year", "Unknown") or "Unknown"
        summary["year_distribution"][year] = summary["year_distribution"].get(year, 0) + 1

        if result.get("open_access"):
            summary["open_access_count"] += 1

        citations.append(result.get("citations", 0))

    if citations:
        summary["avg_citations"] = sum(citations) / len(citations)
        summary["total_citations"] = sum(citations)

    return summary


def format_search_results(results: List[Dict], output_format: str = "json",
                          query: str = "", databases: List[str] = None) -> str:
    """Format search results for output."""
    if output_format == "json":
        return json.dumps({
            "query": query,
            "databases": databases or [],
            "search_date": datetime.now().isoformat(),
            "total_results": len(results),
            "results": results,
        }, indent=2, ensure_ascii=False)

    elif output_format == "markdown":
        md = "---\n"
        md += f"title: \"Literature Search Results: {query}\"\n"
        md += f"research_question: \"{query}\"\n"
        md += "target_journal: \"\"\n"
        md += "stage: \"literature\"\n"
        md += "agent_skills_used:\n  - \"scientific-literature-review\"\n"
        md += f"generated_by: \"scientific-literature-review\"\n"
        md += f"date: \"{datetime.now().strftime('%Y-%m-%d')}\"\n"
        md += "version: \"1.0\"\n"
        md += "status: \"draft\"\n"
        md += "---\n\n"
        md += f"# Literature Search Results\n\n"
        md += f"**Search Date**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        md += f"**Query**: {query}\n"
        md += f"**Databases**: {', '.join(databases) if databases else 'N/A'}\n"
        md += f"**Total Results**: {len(results)}\n\n"

        for i, result in enumerate(results, 1):
            md += f"## {i}. {result.get('title', 'Untitled')}\n\n"
            md += f"**Authors**: {result.get('authors', 'Unknown')}\n\n"
            md += f"**Year**: {result.get('year', 'N/A')}\n\n"
            md += f"**Source**: {result.get('source', 'Unknown')}\n\n"

            if result.get("journal"):
                md += f"**Journal**: {result['journal']}\n\n"

            if result.get("abstract"):
                abstract = result["abstract"][:800]
                if len(result["abstract"]) > 800:
                    abstract += "..."
                md += f"**Abstract**: {abstract}\n\n"

            if result.get("doi"):
                md += f"**DOI**: [{result['doi']}](https://doi.org/{result['doi']})\n\n"

            if result.get("url"):
                md += f"**URL**: {result['url']}\n\n"

            if result.get("citations"):
                md += f"**Citations**: {result['citations']}\n\n"

            if result.get("open_access"):
                md += "**Open Access**: Yes\n\n"

            if result.get("pdf_url"):
                md += f"**PDF**: {result['pdf_url']}\n\n"

            md += "---\n\n"

        return md

    elif output_format == "bibtex":
        bibtex = ""
        for result in results:
            entry_type = "article" if result.get("doi") else "misc"
            first_author = "unknown"
            if result.get("authors"):
                first_author = result["authors"].split(",")[0].split()[-1].lower()
            cite_key = f"{first_author}{result.get('year', '0000')}{result.get('source', 'unknown')}"
            cite_key = re.sub(r"[^a-z0-9]", "", cite_key) or "unknown"

            bibtex += f"@{entry_type}{{{cite_key},\n"
            bibtex += f"  title = {{{result.get('title', '')}}},\n"
            bibtex += f"  author = {{{result.get('authors', '')}}},\n"
            bibtex += f"  year = {{{result.get('year', '')}}},\n"
            if result.get("journal"):
                bibtex += f"  journal = {{{result['journal']}}},\n"
            if result.get("doi"):
                bibtex += f"  doi = {{{result['doi']}}},\n"
            if result.get("url"):
                bibtex += f"  url = {{{result['url']}}},\n"
            bibtex += "}\n\n"
        return bibtex

    else:
        raise ValueError(f"Unknown format: {output_format}")


def parse_databases(value: str) -> List[str]:
    """Parse a comma-separated database list."""
    if not value:
        return ["openalex"]
    parts = [p.strip().lower() for p in value.split(",")]
    if "all" in parts:
        return list(DATABASES.keys())
    valid = [p for p in parts if p in DATABASES]
    invalid = set(parts) - set(valid) - {"all"}
    if invalid:
        print(f"Warning: ignoring unknown databases: {', '.join(invalid)}", file=sys.stderr)
    return valid or ["openalex"]


def main():
    """Command-line interface for search result processing and live search."""
    parser = argparse.ArgumentParser(
        description="Unified literature database search and result processing",
        epilog=(
            "Examples:\n"
            "  python search_databases.py --live \"CRISPR gene editing\" --databases openalex,pubmed\n"
            "  python search_databases.py results.json --deduplicate --format markdown\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("input", nargs="?",
                        help="Query string (with --live) or JSON results file")
    parser.add_argument("--live", action="store_true",
                        help="Perform a live search across databases")
    parser.add_argument("--databases", default="openalex,pubmed,arxiv",
                        help="Comma-separated databases (openalex,semantic_scholar,pubmed,arxiv,biorxiv,all)")
    parser.add_argument("--max-results", type=int, default=50,
                        help="Maximum results per database (default: 50)")
    parser.add_argument("--format", choices=["json", "markdown", "bibtex"],
                        default="markdown", help="Output format (default: markdown)")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--rank", choices=["citations", "year", "relevance"],
                        help="Rank results by criteria")
    parser.add_argument("--year-start", type=int, help="Filter by start year (inclusive)")
    parser.add_argument("--year-end", type=int, help="Filter by end year (inclusive)")
    parser.add_argument("--deduplicate", action="store_true",
                        help="Remove duplicate results")
    parser.add_argument("--summary", action="store_true",
                        help="Show summary statistics")
    parser.add_argument("--api-key", help="Optional API key (Semantic Scholar)")
    parser.add_argument("--email", help="Optional email for polite API pools (OpenAlex/PubMed)")

    args = parser.parse_args()

    # Validate input
    if not args.input:
        parser.print_help()
        sys.exit(1)

    results = []
    query = ""
    databases = []

    # Determine mode: live search vs file processing
    if args.live:
        query = args.input
        databases = parse_databases(args.databases)
        results = run_search(
            databases=databases,
            query=query,
            max_results=args.max_results,
            year_start=args.year_start,
            year_end=args.year_end,
            api_key=args.api_key,
            email=args.email,
        )
    else:
        # Try to load as JSON file
        if not os.path.isfile(args.input):
            print(f"File not found: {args.input}. Use --live to search.", file=sys.stderr)
            sys.exit(1)
        try:
            with open(args.input, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "results" in data:
                results = data["results"]
                query = data.get("query", "")
                databases = data.get("databases", [])
            elif isinstance(data, list):
                results = data
            else:
                print("JSON file must contain a list of results or an object with a 'results' key.",
                      file=sys.stderr)
                sys.exit(1)
        except (json.JSONDecodeError, OSError) as e:
            print(f"Error loading results file: {e}", file=sys.stderr)
            sys.exit(1)

    # Post-processing
    if args.deduplicate:
        before = len(results)
        results = deduplicate_results(results)
        print(f"After deduplication: {len(results)} results (removed {before - len(results)})",
              file=sys.stderr)

    results = filter_by_year(results, args.year_start, args.year_end)

    if args.rank:
        results = rank_results(results, args.rank)
        print(f"Ranked by: {args.rank}", file=sys.stderr)

    # Summary
    if args.summary:
        summary = generate_search_summary(results)
        print("\n" + "=" * 60, file=sys.stderr)
        print("SEARCH SUMMARY", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print(json.dumps(summary, indent=2), file=sys.stderr)
        print(file=sys.stderr)

    # Format and output
    output = format_search_results(results, args.format, query=query, databases=databases)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Results saved to: {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
