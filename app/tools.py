from bs4 import BeautifulSoup
import httpx
from playwright.async_api import async_playwright

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

accessible_tools = [
    {
        "type": "function",
        "function": {
            "name": "get_content",
            "description": "Fetch the text content of a specific webpage URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL of the page to scrape (e.g., https://site.com/about)"
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_header",
            "description": "Fetch all header links from a specific webpage URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL of the page to scrape (e.g., https://site.com/about)"
                    }
                },
                "required": ["url"]
            }
        }
    }
]


async def get_header(url):
    url = normalize_url(url)
    links = []
    try:
        async with httpx.AsyncClient(
            timeout=20.0,
            headers=REQUEST_HEADERS,
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            header = soup.find('header')
            if header:
                for link in header.find_all('a', href=True):
                    links.append(link['href'])
            if not links:
                for link in soup.find_all('a', href=True)[:20]:
                    links.append(link['href'])
            return links         
            
    except httpx.RequestError as e:
        print(f"An error occurred while requesting {url}: {e}")
        return []
    except httpx.HTTPStatusError as e:
        print(f"HTTP error occurred with direct fetch, retrying via browser: {e}")
        javascript_content = await fetch_javascript_content(url)
        if not javascript_content:
            return []
        soup = BeautifulSoup(javascript_content, 'html.parser')
        header = soup.find('header')
        if not header:
            return []
        for link in header.find_all('a', href=True):
            links.append(link['href'])
        return links
    
async def get_content(url):
    url = normalize_url(url)
    garbage_tags = ["style", "nav", "footer", "header", "aside", "svg", "form"]
    try:
        async with httpx.AsyncClient(
            timeout=20.0,
            headers=REQUEST_HEADERS,
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            soup_length = len(soup.get_text())
            if soup_length < 500:
                javascript_content = await fetch_javascript_content(url)
                if javascript_content:
                    soup = BeautifulSoup(javascript_content, 'html.parser')
                else:
                    print(f"Failed to fetch JavaScript content for {url}")
                    return ""    

            for element in soup.find_all(garbage_tags):
                element.decompose()
    
            clean_text = soup.get_text(separator=' ', strip=True)
            return " ".join(clean_text.split())
        
    except httpx.RequestError as e:
        print(f"An error occurred while requesting {url}: {e}")
        return ""
    except httpx.HTTPStatusError as e:
        print(f"HTTP error occurred with direct fetch, retrying via browser: {e}")
        javascript_content = await fetch_javascript_content(url)
        if not javascript_content:
            return ""

        soup = BeautifulSoup(javascript_content, 'html.parser')
        for element in soup.find_all(garbage_tags):
            element.decompose()

        clean_text = soup.get_text(separator=' ', strip=True)
        return " ".join(clean_text.split())


def normalize_url(url: str) -> str:
    candidate = url.strip()
    if candidate.startswith("http://") or candidate.startswith("https://"):
        return candidate
    return f"https://{candidate}"

async def fetch_javascript_content(url):
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(user_agent=REQUEST_HEADERS["User-Agent"])
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await page.wait_for_timeout(1500)
            content = await page.content()
            await browser.close()
            return content
    except Exception as e:
        print(f"An error occurred while fetching JavaScript content from {url}: {e}")
        return None   


