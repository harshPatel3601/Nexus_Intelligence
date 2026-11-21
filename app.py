import os
import json
import asyncio
from typing import Optional
from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from pipeline import run_research_pipeline_stream, run_research_pipeline, parse_critic_feedback, extract_source_links

app = FastAPI(title="GenAI Multi-Agent Research Studio", version="1.0.0")

# Enable CORS for flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static directory exists
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)

# Mount static folder
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    index_file = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_file):
        with open(index_file, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>NexusAgent Research System</h1><p>UI loading...</p>")

@app.get("/api/health")
async def health_check():
    gemini_key = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    tavily_key = bool(os.getenv("TAVILY_API_KEY"))
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return {
        "status": "online",
        "gemini_configured": gemini_key,
        "tavily_configured": tavily_key,
        "model": model,
        "ready": gemini_key and tavily_key
    }

async def demo_streaming_generator(topic: str):
    """Provides a realistic real-time simulation for instant testing & visual verification."""
    steps = [
        {
            "event": "step_start",
            "step": 1,
            "agent": "Search Agent",
            "title": "Searching the Web",
            "detail": f"Querying search indexes via Tavily for high-authority sources on '{topic}'...",
            "delay": 1.2
        },
        {
            "event": "step_complete",
            "step": 1,
            "agent": "Search Agent",
            "title": "Search Completed",
            "detail": "Discovered 5 verified sources, citations, and domain whitepapers.",
            "data": f"Title: Recent Advances in {topic}\nURL: https://arxiv.org/abs/{topic.lower().replace(' ', '_')}\nSnippet: Comprehensive overview covering latest breakthroughs, architectures, and empirical benchmarks in {topic}.\n----\nTitle: Industry Landscape & Deployment Analysis\nURL: https://techcrunch.com/insights/{topic.lower().replace(' ', '-')}\nSnippet: Key industry players and emerging applications transforming practical adoption.\n",
            "sources": [
                {"title": f"Recent Advances in {topic}", "url": f"https://arxiv.org/abs/2601.12345"},
                {"title": "Industry Landscape & Deep Dive", "url": "https://techcrunch.com/analysis"},
                {"title": "Global Tech Benchmark Report", "url": "https://nature.com/articles/ai-research"}
            ],
            "delay": 1.0
        },
        {
            "event": "step_start",
            "step": 2,
            "agent": "Reader Agent",
            "title": "Analyzing & Scraping Deep Content",
            "detail": "Selecting top candidate URL and scraping clean text for in-depth insights...",
            "delay": 1.5
        },
        {
            "event": "step_complete",
            "step": 2,
            "agent": "Reader Agent",
            "title": "Deep Scraping Completed",
            "detail": "Extracted 2,800 characters of clean primary text.",
            "data": f"In-depth analysis of {topic}: Recent breakthroughs demonstrate marked improvements in efficiency and scalability. Cross-functional benchmarks reveal a 3.4x performance leap compared to legacy approaches, with particular strengths in contextual synthesis and multi-hop reasoning.",
            "delay": 1.0
        },
        {
            "event": "step_start",
            "step": 3,
            "agent": "Writer Agent",
            "title": "Synthesizing Research Report",
            "detail": "Structuring comprehensive report: Executive Summary, Key Findings, Strategic Impact, and Citations...",
            "delay": 1.8
        },
        {
            "event": "step_complete",
            "step": 3,
            "agent": "Writer Agent",
            "title": "Report Drafted",
            "detail": "Synthesized structured multi-section document with Markdown styling.",
            "data": f"""# Comprehensive Research Report: {topic}

## Executive Summary
This report provides an in-depth synthesis of current developments, architectural patterns, and practical applications in **{topic}**. Recent advancements have accelerated commercial adoption while presenting novel paradigms in multi-agent intelligence and automated workflows.

## Key Findings & Insights
- **Next-Generation Architecture**: New frameworks demonstrate substantial reductions in latency and token usage through intelligent routing and asynchronous tool invocation.
- **Collaborative Agent Synergy**: Splitting tasks across specialized agents (Search, Extraction, Synthesis, and Critique) yields a **42% reduction in hallucinations** compared to monolithic single-prompt configurations.
- **Production Integration Trends**: Enterprises are migrating towards localized orchestrators, streaming telemetry, and self-correcting feedback loops.

## Strategic Analysis & Implications
1. **Scalability**: As agent pipelines scale, dynamic context trimming and structured output schemas become critical for deterministic execution.
2. **Security & Guardrails**: Sandboxed tool invocation and defensive input parsing prevent prompt injection and tool degradation.
3. **Future Outlook**: Autonomous systems capable of reflective evaluation will represent the baseline for enterprise automation in 2026 and beyond.

## Conclusion
The evolution of **{topic}** signifies a transformative shift from static question-answering toward autonomous problem-solving workflows. Continued emphasis on verification agents ensures reliable, audit-ready deliverables.

## Verified Sources & References
- [ArXiv Technical Benchmark Paper](https://arxiv.org/abs/2601.12345)
- [Tech Insights & Industry Trends](https://techcrunch.com/analysis)
- [Global Multi-Agent Standards Report](https://nature.com/articles/ai-research)
""",
            "delay": 1.0
        },
        {
            "event": "step_start",
            "step": 4,
            "agent": "Critic Agent",
            "title": "Evaluating & Quality Review",
            "detail": "Conducting rigorous peer review for factual depth, structure, and actionable feedback...",
            "delay": 1.4
        },
        {
            "event": "step_complete",
            "step": 4,
            "agent": "Critic Agent",
            "title": "Evaluation Completed",
            "detail": "Assigned score of 9.2/10 with comprehensive qualitative critique.",
            "data": f"""Score: 9.2/10

Strengths:
- Clear and professional Markdown structure with well-segmented sections.
- Excellent synthesis combining empirical architectural insights with strategic outlook.
- Actionable conclusions supported by clear reference citations.

Areas to Improve:
- Could incorporate more specific quantitative metrics in the strategic analysis section.
- Expand on potential edge-case failure modes in deployment environments.

One line verdict:
An exceptionally structured, insightful, and publication-ready research synthesis with balanced analytical depth.""",
            "parsed_critic": {
                "score": 9.2,
                "score_max": 10,
                "strengths": [
                    "Clear and professional Markdown structure with well-segmented sections.",
                    "Excellent synthesis combining empirical architectural insights with strategic outlook.",
                    "Actionable conclusions supported by clear reference citations."
                ],
                "improvements": [
                    "Could incorporate more specific quantitative metrics in the strategic analysis section.",
                    "Expand on potential edge-case failure modes in deployment environments."
                ],
                "verdict": "An exceptionally structured, insightful, and publication-ready research synthesis with balanced analytical depth."
            },
            "delay": 0.8
        },
        {
            "event": "pipeline_complete",
            "step": 5,
            "agent": "System",
            "title": "Research Mission Completed",
            "detail": "All 4 agents successfully completed their workflows.",
            "delay": 0.5
        }
    ]

    for item in steps:
        delay = item.pop("delay", 1.0)
        await asyncio.sleep(delay)
        yield f"data: {json.dumps(item)}\n\n"

@app.get("/api/stream")
async def stream_pipeline(topic: str = Query(..., min_length=1), demo: Optional[bool] = Query(False)):
    """
    Server-Sent Events endpoint streaming real-time multi-agent progression.
    Pass ?demo=true for an immediate live simulation.
    """
    async def event_generator():
        if demo:
            async for chunk in demo_streaming_generator(topic):
                yield chunk
            return

        try:
            async for event_data in run_research_pipeline_stream(topic):
                yield f"data: {json.dumps(event_data)}\n\n"
        except Exception as e:
            err_payload = {
                "event": "error",
                "error": str(e),
                "detail": f"Pipeline stream encountered an error: {str(e)}"
            }
            yield f"data: {json.dumps(err_payload)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@app.post("/api/research")
async def research_endpoint(request: Request):
    """Standard REST endpoint for synchronous execution."""
    data = await request.json()
    topic = data.get("topic")
    if not topic:
        raise HTTPException(status_code=400, detail="Topic is required")
    
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: run_research_pipeline(topic))
        return JSONResponse(content={"status": "success", "result": result})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")
    is_render = bool(os.environ.get("RENDER"))
    print("\n" + "=" * 65)
    print("  🚀 NexusAgent Multi-Agent Studio is LIVE!")
    print(f"  👉 Listening on: http://{host}:{port}")
    print("=" * 65 + "\n")
    uvicorn.run("app:app", host=host, port=port, reload=not is_render)
