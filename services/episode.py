from llm.episode_llm import make_episode,EpisodeDigest

from database import sessionlocal

# from sqlalchemy.dialects.postgresql import insert
from models import Episode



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

def build_report_context(telegram_id: int) -> dict:
    with sessionlocal() as db:
        eps = (db.query(Episode)
                 .filter(Episode.telegram_id == telegram_id)
                 .order_by(Episode.created_at.desc()).limit(30).all())
        eps.reverse()                                   # oldest to newest

        timeline = "\n".join(
            f"[{e.created_at:%d %b}] mood~{e.mood_estimate} | themes: {', '.join(e.themes)} | "
            f"{e.digest}" for e in eps)

        # evidence: risk-flagged and lowest-mood episodes first
        ranked = sorted(eps, key=lambda e: (not e.risk_flag, e.mood_estimate or 3))
        quotes = [q for e in ranked for q in e.quotes][:15]

        # how often each area showed up, as plain counts
        areas = {}
        for e in eps:
            for k, v in e.areas.items():
                if v == "present":
                    areas[k] = areas.get(k, 0) + 1

        return {
            "snapshots": timeline,
            "quotes": "\n".join(f'- "{q}"' for q in quotes),
            "area_counts": ", ".join(f"{k}: {n}/{len(eps)}" for k, n in areas.items()),
            "any_risk_flag": any(e.risk_flag for e in eps),
        }