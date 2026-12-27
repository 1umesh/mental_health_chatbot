from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate,MessagesPlaceholder

import os 
from dotenv import load_dotenv
load_dotenv()

summary_llm=ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",

    google_api_key=os.getenv("GEMINI_API_KEY"),
    thinking_budget=0, 
    temperature=0.7,
    max_output_tokens=1000,
    max_retries=2

)

SUMMARY_SYSTEM = """You keep a rolling summary of one user's conversations with a \
supportive chat companion. The companion reads the summary before it replies.

Rules:
- Merge the new conversation into the current summary. Keep what is still important, \
drop what is outdated or trivial.
- Under 150 words, plain neutral sentences about "the user".
- Cover: their situation and the people in their life, what has been worrying them, \
how they have been feeling over time, what helps or doesn't help them.
- Never invent anything that is not in the text.
- If they mentioned self-harm or a crisis, note only that they went through a very \
hard time and roughly when. No methods or details.
- Return only the summary text."""

summary_prompt = ChatPromptTemplate.from_messages([
    ("system", SUMMARY_SYSTEM),
    ("user", "Current summary:\n{summary}\n\nNew conversation:\n{conversation}"),
])
summary_chain = summary_prompt | summary_llm

async def make_summary(summary:str,conversation:str):
    response= await summary_chain.ainvoke({"summary":summary or "(none yet)","conversation":conversation})
    return response.content[0]["text"]