from bs4 import BeautifulSoup
from .cleaner import clean_text


def extract_text_from_html(html_content: str) -> str:
    """Extract clean readable text from Moodle HTML content."""
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    # Preserve heading structure as text markers
    for h in soup.find_all(["h1", "h2", "h3", "h4"]):
        h.insert_before("\n## ")
        h.insert_after("\n")
    # Preserve list items
    for li in soup.find_all("li"):
        li.insert_before("\n- ")
    text = soup.get_text(separator=" ")
    return clean_text(text)


def extract_table_as_text(html_content: str) -> str:
    """Extract HTML tables as pipe-delimited text rows."""
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    rows = []
    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
            rows.append(" | ".join(cells))
    return "\n".join(rows)
