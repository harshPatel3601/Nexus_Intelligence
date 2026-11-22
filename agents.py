import os
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tool import web_search, scrape_url, get_weather 
from dotenv import load_dotenv

load_dotenv()

# Select model with configurable fallback
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    temperature=0,
    max_retries=3
)

# Search Agent (Equipped with Web Search & Live Weather Retrieval)
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search, get_weather]
    )

# Reader Agent
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url]
    )
    
# Writer Chain
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured, comprehensive and insightful reports in Markdown format."),
    ("human", """Write a detailed research report on the topic below based on the gathered research.

Topic: {topic}

Research Gathered:
{research}

Structure the report with the following Markdown headings:
# {topic}

## Executive Summary
(A concise, high-impact summary of the subject and main takeaways)

## Key Findings & Insights
(Provide at least 3-4 thoroughly analyzed findings with bullet points and bold highlights)

## Strategic Analysis & Implications
(Provide deep context, trends, future outlook, and real-world impact)

## Conclusion
(A strong synthesis wrapping up the analysis)

## Verified Sources & References
(List all URLs discovered during research with clean Markdown links: [Title or Domain](URL))

Maintain an authoritative, objective, and professional tone."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()
writer_chian = writer_chain  # Backwards compatibility alias

# Critic Chain
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a sharp, rigorous, and constructive research peer-reviewer. Evaluate strictly and objectively."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact structured format:

Score: <number between 1 and 10>/10

Strengths:
- <specific strength 1>
- <specific strength 2>
- <specific strength 3>

Areas to Improve:
- <specific area for improvement 1>
- <specific area for improvement 2>

One line verdict:
<Concise, impactful one-line summary verdict on the quality and reliability of this report>"""),
])

critic_chain = critic_prompt | llm | StrOutputParser()
