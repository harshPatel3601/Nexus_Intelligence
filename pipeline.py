import asyncio
import re
import json
from typing import AsyncGenerator, Dict, Any, List
from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

def to_clean_string(content: Any) -> str:
    """
    Safely converts any LangChain message content (string, list of dicts, list of strings, etc.)
    into a clean string. Prevents 'expected string or bytes-like object, got list' errors.
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if "text" in item and item["text"]:
                    parts.append(str(item["text"]))
                elif "content" in item and item["content"]:
                    parts.append(to_clean_string(item["content"]))
                else:
                    parts.append(json.dumps(item))
            elif hasattr(item, "text"):
                parts.append(str(item.text))
            elif hasattr(item, "content"):
                parts.append(to_clean_string(item.content))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    if isinstance(content, dict):
        if "text" in content:
            return str(content["text"])
        return json.dumps(content)
    return str(content)

def extract_agent_output(agent_result: Any) -> str:
    """
    Extracts text content from an agent result, aggregating text from tool responses and final AI message.
    """
    if not isinstance(agent_result, dict):
        return to_clean_string(agent_result)

    messages = agent_result.get("messages", [])
    if not messages:
        return ""

    # Extract final message content
    last_msg = messages[-1]
    final_content = to_clean_string(getattr(last_msg, "content", ""))

    # Also collect tool outputs (e.g. from Tavily search or web scraper)
    tool_contents = []
    for msg in messages:
        msg_type = getattr(msg, "type", "")
        type_name = type(msg).__name__
        if msg_type == "tool" or type_name == "ToolMessage" or getattr(msg, "tool_call_id", None):
            t_content = to_clean_string(getattr(msg, "content", ""))
            if t_content:
                tool_contents.append(t_content)

    # If tool outputs exist, combine them so downstream writer has access to full data and URLs
    if tool_contents:
        combined_tools = "\n\n".join(tool_contents)
        if len(final_content.strip()) < 100:
            return combined_tools + "\n\n" + final_content
        return final_content + "\n\n--- TOOL GATHERED DATA ---\n" + combined_tools

    return final_content

def parse_critic_feedback(feedback_text: Any) -> Dict[str, Any]:
    """Parses raw text from Critic into structured fields for rich UI rendering."""
    text = to_clean_string(feedback_text)
    result = {
        "score": 8.5,
        "score_max": 10,
        "strengths": [],
        "improvements": [],
        "verdict": ""
    }
    if not text:
        return result

    # Extract score
    score_match = re.search(r"Score:\s*([0-9]+(?:\.[0-9]+)?)\s*/\s*10", text, re.IGNORECASE)
    if score_match:
        try:
            result["score"] = float(score_match.group(1))
        except ValueError:
            pass

    # Extract Strengths
    strengths_match = re.search(r"Strengths:\s*\n(.*?)(?=\n\s*(?:Areas to Improve|One line verdict|$))", text, re.DOTALL | re.IGNORECASE)
    if strengths_match:
        raw_items = strengths_match.group(1).strip().split("\n")
        result["strengths"] = [re.sub(r"^[-*•\d.]\s*", "", line).strip() for line in raw_items if line.strip()]

    # Extract Areas to Improve
    improve_match = re.search(r"Areas to Improve:\s*\n(.*?)(?=\n\s*(?:One line verdict|$))", text, re.DOTALL | re.IGNORECASE)
    if improve_match:
        raw_items = improve_match.group(1).strip().split("\n")
        result["improvements"] = [re.sub(r"^[-*•\d.]\s*", "", line).strip() for line in raw_items if line.strip()]

    # Extract Verdict
    verdict_match = re.search(r"One line verdict:\s*\n?(.*)", text, re.DOTALL | re.IGNORECASE)
    if verdict_match:
        result["verdict"] = verdict_match.group(1).strip()
    elif not result["verdict"] and text:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines:
            result["verdict"] = lines[-1]

    return result

def extract_source_links(text: Any) -> List[Dict[str, str]]:
    """Extracts URLs and titles from search results and research text."""
    clean_text = to_clean_string(text)
    sources = []
    seen_urls = set()

    if not clean_text:
        return sources

    # Pattern for Title: ... URL: ...
    tavily_matches = re.findall(r"Title:\s*(.+?)\nURL:\s*(https?://[^\s\n]+)", clean_text)
    for title, url in tavily_matches:
        url_clean = url.strip()
        if url_clean not in seen_urls:
            seen_urls.add(url_clean)
            sources.append({"title": title.strip(), "url": url_clean})

    # Generic URLs if not caught
    generic_urls = re.findall(r"https?://[^\s\)\]\"']+", clean_text)
    for url in generic_urls:
        url_clean = url.rstrip(".,;)")
        if url_clean not in seen_urls and not url_clean.endswith(".png") and not url_clean.endswith(".jpg"):
            seen_urls.add(url_clean)
            domain = re.sub(r"^https?://(?:www\.)?", "", url_clean).split("/")[0]
            sources.append({"title": domain, "url": url_clean})

    return sources

def run_research_pipeline(topic: str) -> dict:
    """Synchronous pipeline execution for CLI compatibility."""
    state = {}
    print("\n" + "=" * 50)
    print("Step 1 - Search Agent is working...")
    print("=" * 50)
    
    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })
    
    search_content = extract_agent_output(search_result)
    state['search_result'] = search_content
    state['search_results'] = search_content
    print("\nSearch Result:\n", state['search_result'][:500])
    
    print("\n" + "=" * 50)
    print("Step 2 - Reader Agent is scraping top resources...")
    print("=" * 50)

    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [("user",
            f"Based on the following search results about '{topic}', "
            f"pick the most relevant URL and scrape it for deeper content.\n\n"
            f"Search Results:\n{state['search_result'][:1000]}"
        )]
    })
    
    scraped_content = extract_agent_output(reader_result)
    state['scraped_content'] = scraped_content
    print("\nScraped Content:\n", state['scraped_content'][:500])
    
    print("\n" + "=" * 50)
    print("Step 3 - Writer is drafting the report...")
    print("=" * 50)

    research_combined = (
        f"SEARCH RESULTS:\n{state['search_result']}\n\n"
        f"DETAILED SCRAPED CONTENT:\n{state['scraped_content']}"
    )
 
    report = writer_chain.invoke({
        "topic": topic,
        "research": research_combined
    })
    state["report"] = to_clean_string(report)
    print("\nFinal Report:\n", state['report'][:500])

    print("\n" + "=" * 50)
    print("Step 4 - Critic is reviewing the report...")
    print("=" * 50)

    feedback = critic_chain.invoke({
        "report": state['report']
    })
    state["feedback"] = to_clean_string(feedback)
    print("\nCritic Report:\n", state['feedback'][:500])

    state["parsed_critic"] = parse_critic_feedback(state["feedback"])
    state["sources"] = extract_source_links(state["search_result"])
    return state

async def run_research_pipeline_stream(topic: str) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Asynchronous streaming pipeline yielding real-time events at every stage.
    Emits events compatible with Server-Sent Events (SSE).
    """
    state = {}
    
    try:
        # STEP 1: Search Agent
        yield {
            "event": "step_start",
            "step": 1,
            "agent": "Search Agent",
            "title": "Searching the Web",
            "detail": f"Querying search indexes via Tavily for high-authority sources on '{topic}'..."
        }
        
        loop = asyncio.get_event_loop()
        search_agent = build_search_agent()
        search_result = await loop.run_in_executor(
            None,
            lambda: search_agent.invoke({
                "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
            })
        )
        search_content = extract_agent_output(search_result)
        state['search_result'] = search_content
        state['search_results'] = search_content
        sources = extract_source_links(search_content)
        state['sources'] = sources

        yield {
            "event": "step_complete",
            "step": 1,
            "agent": "Search Agent",
            "title": "Search Completed",
            "detail": f"Discovered {len(sources)} candidate sources and relevant excerpts.",
            "data": search_content,
            "sources": sources
        }

        # STEP 2: Reader Agent
        yield {
            "event": "step_start",
            "step": 2,
            "agent": "Reader Agent",
            "title": "Analyzing & Scraping Deep Content",
            "detail": "Filtering candidate URLs and scraping target webpage for in-depth insights..."
        }

        reader_agent = build_reader_agent()
        reader_result = await loop.run_in_executor(
            None,
            lambda: reader_agent.invoke({
                "messages": [("user",
                    f"Based on the following search results about '{topic}', "
                    f"pick the most relevant URL and scrape it for deeper content.\n\n"
                    f"Search Results:\n{state['search_result'][:1000]}"
                )]
            })
        )
        scraped_content = extract_agent_output(reader_result)
        state['scraped_content'] = scraped_content

        yield {
            "event": "step_complete",
            "step": 2,
            "agent": "Reader Agent",
            "title": "Deep Scraping Completed",
            "detail": "Extracted key article text and domain data for synthesis.",
            "data": scraped_content
        }

        # STEP 3: Writer Chain
        yield {
            "event": "step_start",
            "step": 3,
            "agent": "Writer Agent",
            "title": "Synthesizing Research Report",
            "detail": "Structuring comprehensive report: Executive Summary, Key Findings, Strategic Impact, and Citations..."
        }

        research_combined = (
            f"SEARCH RESULTS:\n{state['search_result']}\n\n"
            f"DETAILED SCRAPED CONTENT:\n{state['scraped_content']}"
        )

        report = await loop.run_in_executor(
            None,
            lambda: writer_chain.invoke({
                "topic": topic,
                "research": research_combined
            })
        )
        state['report'] = to_clean_string(report)

        yield {
            "event": "step_complete",
            "step": 3,
            "agent": "Writer Agent",
            "title": "Report Drafted",
            "detail": "Generated complete research document with Markdown styling.",
            "data": state['report']
        }

        # STEP 4: Critic Chain
        yield {
            "event": "step_start",
            "step": 4,
            "agent": "Critic Agent",
            "title": "Evaluating & Quality Review",
            "detail": "Rigorous evaluation for factuality, depth, clarity, strengths, and areas to improve..."
        }

        feedback = await loop.run_in_executor(
            None,
            lambda: critic_chain.invoke({
                "report": state['report']
            })
        )
        state['feedback'] = to_clean_string(feedback)
        parsed_critic = parse_critic_feedback(state['feedback'])
        state['parsed_critic'] = parsed_critic

        yield {
            "event": "step_complete",
            "step": 4,
            "agent": "Critic Agent",
            "title": "Evaluation Completed",
            "detail": f"Assigned score of {parsed_critic.get('score', 8)}/10 with detailed analysis.",
            "data": state['feedback'],
            "parsed_critic": parsed_critic
        }

        # FINAL COMPLETE EVENT
        yield {
            "event": "pipeline_complete",
            "step": 5,
            "agent": "System",
            "title": "Research Mission Completed",
            "detail": "All agents have finished successfully.",
            "state": state
        }

    except Exception as e:
        yield {
            "event": "error",
            "error": str(e),
            "detail": f"An error occurred during pipeline execution: {str(e)}"
        }

if __name__ == "__main__":
    topic_input = input("\nEnter a research topic: ")
    if topic_input.strip():
        run_research_pipeline(topic_input.strip())
