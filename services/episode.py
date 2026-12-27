from llm.episode_llm import make_episode,EpisodeDigest,Areas

from database import sessionlocal
from services.short_mem import r, get_msg, ttl 
from sqlalchemy.dialects.postgresql import insert
from models import Episode
from datetime import datetime,timezone

import asyncio
import traceback


def save_episode_db(telegram_id: int, ep: EpisodeDigest):
    with sessionlocal() as db:
        db.add(Episode(
            telegram_id=telegram_id,
            digest=ep.digest,
            mood_estimate=ep.mood_estimate,
            themes=ep.themes,
            areas=ep.areas.model_dump(),
            quotes=ep.quotes[:3],
            risk_flag=ep.risk_flag,
        ))
        db.commit()