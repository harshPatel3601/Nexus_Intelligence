from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
import os
from dotenv import load_dotenv

load_dotenv()

tavily_key = os.getenv("TAVILY_API_KEY")
tavily = TavilyClient(api_key=tavily_key) if tavily_key else None

@tool
def web_search(query: str) -> str:
    """Search the web for recent and reliable information on a topic. Returns Titles, URLs and snippets."""
    if not tavily:
        return "Tavily API key is not configured. Please set TAVILY_API_KEY in your .env file."
    try:
        result = tavily.search(query=query, max_results=5)
        out = []
        for r in result.get('results', []):
            title = r.get('title', 'No Title')
            url = r.get('url', '')
            content = r.get('content', '')[:350]
            out.append(f"Title: {title}\nURL: {url}\nSnippet: {content}\n")
        
        if not out:
            return "No web search results found for the query."
        return "\n----\n".join(out)
    except Exception as e:
        return f"Error executing web search: {str(e)}"
        
@tool
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a given URL for deeper reading."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, timeout=12, headers=headers)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        
        # Strip noisy elements
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "svg", "noscript"]):
            tag.decompose()
            
        clean_text = soup.get_text(separator=" ", strip=True)
        if not clean_text:
            return "URL was scraped successfully, but no readable body text was found."
        return clean_text[:3500]
    except Exception as e:
        return f"Could not scrape URL ({url}): {str(e)}"

@tool
def get_weather(location: str) -> str:
    """Fetch current live weather conditions, temperature, humidity, and wind speed for any city or location."""
    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        return "OpenWeather API key is not configured. Please set OPENWEATHER_API_KEY in your .env file."
    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "q": location,
            "appid": key,
            "units": "metric"
        }
        resp = requests.get(url, params=params, timeout=10)
        if resp.status_code == 404:
            return f"Location '{location}' not found in OpenWeather database."
        resp.raise_for_status()
        data = resp.json()
        
        city = data.get("name", location)
        country = data.get("sys", {}).get("country", "")
        weather_desc = data["weather"][0]["description"].title() if data.get("weather") else "N/A"
        temp = data.get("main", {}).get("temp", "N/A")
        feels_like = data.get("main", {}).get("feels_like", "N/A")
        humidity = data.get("main", {}).get("humidity", "N/A")
        wind_speed = data.get("wind", {}).get("speed", "N/A")
        
        return (
            f"Weather Report for {city}, {country}:\n"
            f"- Condition: {weather_desc}\n"
            f"- Temperature: {temp}°C (Feels like: {feels_like}°C)\n"
            f"- Humidity: {humidity}%\n"
            f"- Wind Speed: {wind_speed} m/s"
        )
    except Exception as e:
        return f"Error retrieving weather for '{location}': {str(e)}"

