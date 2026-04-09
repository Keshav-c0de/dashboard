from bs4 import BeautifulSoup
import httpx
import asyncio
from playwright.async_api import async_playwright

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
    links = []
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            header = soup.find('header')
            if header:
                for link in header.find_all('a', href=True):
                    links.append(link['href'])
            return links         
            
    except httpx.RequestError as e:
        print(f"An error occurred while requesting {url}: {e}")
        return None
    except httpx.HTTPStatusError as e:
        print(f"HTTP error occurred: {e}")
        return None
    
async def get_content(url):
    garbage_tags = ["script", "style", "nav", "footer", "header", "aside", "svg", "form"]
    try:
        async with httpx.AsyncClient() as client:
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
                    return None    

            for element in soup.find_all(garbage_tags):
                element.decompose()
    
            clean_text = soup.get_text(separator=' ', strip=True)
            return " ".join(clean_text.split())
        
    except httpx.RequestError as e:
        print(f"An error occurred while requesting {url}: {e}")
        return None
    except httpx.HTTPStatusError as e:
        print(f"HTTP error occurred: {e}")
        return None

async def fetch_javascript_content(url):
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until='networkidle')
            content = await page.content()
            await browser.close()
            return content
    except Exception as e:
        print(f"An error occurred while fetching JavaScript content from {url}: {e}")
        return None   


