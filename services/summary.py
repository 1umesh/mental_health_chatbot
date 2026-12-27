from llm.summary_llm import make_summary
from llm.episode_llm import make_episode

from services.episode import save_episode_db
from database import sessionlocal
from services.short_mem import r, get_msg, ttl 
from sqlalchemy.dialects.postgresql import insert
from models import Telegram_User
from datetime import datetime,timezone

import asyncio
import traceback

summary_every=20

def _count_key(tid: int) -> str:   return f"msgcount:{tid}"
def _cache_key(tid: int) -> str:   return f"summary:{tid}"

def read_summary_db(tid:int)-> str:
    with sessionlocal() as db:
        u=db.get(Telegram_User,tid)
        return u.summary if u and u.summary else ""

def save_summary_db(tid:int,summary:str):
    stmt = insert(Telegram_User).values(
        telegram_id=tid,
        summary=summary,
        summary_updated_at=datetime.now(timezone.utc),
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=["telegram_id"],
        set_={
            "summary": stmt.excluded.summary,
            "summary_updated_at": stmt.excluded.summary_updated_at,
        },
    )
    with sessionlocal() as db:
        db.execute(stmt)
        db.commit()


#redis task

async def get_summary(tid:int)-> str:
    cached=await r.get(_cache_key(tid))
    if cached is not None:
        return cached
    s= await asyncio.to_thread(read_summary_db,tid)
    await r.set(_cache_key(tid),s,ex=ttl)
    return s

async def summary_task(tid:int):
    async with r.pipeline(transaction=True) as p:
        p.incrby(_count_key(tid),2)
        p.expire(_count_key(tid),ttl)
        count ,_= await p.execute()
    if count<summary_every:
        return 
    
    lock=f"summary_lock:{tid}"
    if not await r.set(lock,1,nx=True,ex=60):
        return

    try:
        old_summary=await get_summary(tid)
        recent=await get_msg(tid)
        chunk = recent[-count:]               # messages since the last summary
        conversation = "\n".join(
            f"{'User' if m.role == 'user' else 'Bot'}: {m.text}" for m in chunk
        )

        resp , ep =await asyncio.gather( 
            make_summary(old_summary ,conversation),
            make_episode(conversation)
            )
        new_summary=resp
        if not new_summary:
            return
        
        await asyncio.to_thread(save_summary_db,tid,new_summary)
        await asyncio.to_thread(save_episode_db,tid,ep)

        await r.set(_cache_key(tid),new_summary,ex=ttl)
        await r.decrby(_count_key(tid),count)
    except Exception as e:
        print("summary failed:", repr(e))
        traceback.print_exc()
    finally:
        await r.delete(lock)
