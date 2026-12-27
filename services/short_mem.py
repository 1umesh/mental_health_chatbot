import redis.asyncio as redis
import json
from typing import Literal
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage

import os
from dotenv import load_dotenv
load_dotenv()
url=os.getenv("REDIS")

r = redis.from_url(url, decode_responses=True)

ttl=60*60*24*30
max_msg=20

class ChatMessage(BaseModel):
    role:Literal["user","bot"]
    text:str

def to_lc(history: list[ChatMessage]):
    return [
        HumanMessage(content=m.text) if m.role == "user" else AIMessage(content=m.text)
        for m in history
    ]


def _key(user_id:int) -> str:
    return f"chat:{user_id}"

async def add_msg(user_id:int , msg: ChatMessage):
    async with r.pipeline(transaction=True) as p:
        p.rpush(_key(user_id),msg.model_dump_json())
        p.ltrim(_key(user_id),-max_msg,-1)
        p.expire(_key(user_id),ttl)
        await p.execute()

async def get_msg(user_id:int)->list[ChatMessage]:
    items = await r.lrange(_key(user_id), 0, -1)
    return [ChatMessage.model_validate_json(i) for i in items]

async def clear(user_id:int):
    await r.delete(_key(user_id))

