import uuid
import redis.asyncio as redis

lock_ttl=60
r = redis.from_url("redis://localhost:6379", decode_responses=True)

def _lock(user_id:int):
    return f"lock:{user_id}"

async def acquire_lock(user_id:int)-> str|None:
    token=uuid.uuid4().hex
    # NX = only set if it doesn't exist, EX = auto-expire
    ok = await r.set(_lock(user_id),token,nx=True,ex=lock_ttl)
    return token if ok else None

async def remove_lock(user_id:int,token:str):
    # only delete if the lock is still ours (it may have expired and been retaken)
    script = """
    if redis.call('get', KEYS[1]) == ARGV[1] then
        return redis.call('del', KEYS[1])
    end
    return 0
    """
    await r.eval(script, 1, _lock(user_id), token)