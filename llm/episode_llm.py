from typing import Literal
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate,MessagesPlaceholder

import os 
from dotenv import load_dotenv
load_dotenv()

llm=ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",

    google_api_key=os.getenv("GEMINI_API_KEY"),
    thinking_budget=0, 
    temperature=0.5,
    max_output_tokens=500,
    max_retries=2

)

Status = Literal["present", "absent", "not_mentioned"]

class Areas(BaseModel):
    sleep: Status
    appetite: Status
    energy: Status
    social_contact: Status
    worry: Status
    low_mood: Status
    self_worth: Status

class EpisodeDigest(BaseModel):
    digest: str = Field(description="3-5 factual sentences about the user, under 120 words")
    mood_estimate: int | None = Field(description="1 (very low) to 5 (good), null if unclear")
    themes: list[str]
    areas: Areas
    quotes: list[str] = Field(description="0-3 short verbatim quotes, each under 25 words")
    risk_flag: bool = Field(description="true if hopelessness or self-harm thoughts were expressed")



EPISODE_SYSTEM = """You turn one stretch of a user's chat with a wellbeing companion \
into a structured record. Use only what the user actually said.
- digest: neutral, factual, about "the user".
- mood_estimate is your estimate from their words, not a measurement. null if unclear.
- areas: mark "present" only if they clearly said it; "absent" only if they said it is \
fine; otherwise "not_mentioned". Never guess.
- quotes: exact words from the user, short, chosen to show how they were feeling. \
Skip anything identifying (full names, phone numbers, addresses).
- risk_flag: true only for clear hopelessness or thoughts of self-harm. Never write \
methods or details anywhere."""

episode_prompt = ChatPromptTemplate.from_messages([
    ("system", EPISODE_SYSTEM),
    ("user", "{conversation}"),
])

episode_chain = episode_prompt | llm.with_structured_output(EpisodeDigest)

async def make_episode(conversation:str):
    response= await episode_chain.ainvoke({"conversation":conversation})
    return response