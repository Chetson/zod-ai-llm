from __future__ import annotations

from app.web import parse_duckduckgo_html


def test_parse_duckduckgo_results() -> None:
    html = """
    <html><body><table>
      <tr><td><a class="result-link"
        href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fzod-pydantic">
        Zod vs Pydantic</a></td></tr>
      <tr><td class="result-snippet">Pydantic is for Python, Zod is for TypeScript.</td></tr>
      <tr><td><a class="result-link" href="https://zod.dev">Zod</a></td></tr>
      <tr><td class="result-snippet">TypeScript-first schema validation.</td></tr>
    </table></body></html>
    """
    results = parse_duckduckgo_html(html, max_results=5)
    assert len(results) == 2
    assert results[0]["url"] == "https://example.com/zod-pydantic"
    assert "Python" in results[0]["snippet"]
    assert results[1]["url"] == "https://zod.dev"
