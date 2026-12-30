from fastapi import APIRouter,Depends,HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import engine, base, get_db
import models
import schemas

import auth
from auth import hash_password,verify_password,create_token,verify_token
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError

from services.telegram import send_message,send_typing,send_pdf

from llm.chat import generate_response
from llm.intent import intent_check

from services.short_mem import add_msg,get_msg,ChatMessage,to_lc
from services.lock import acquire_lock,remove_lock

import time

from fastapi import BackgroundTasks
from services.memory import archive_task
from services.summary import summary_task,get_summary
from llm.make_report import build_and_send_report

import logging
logger=logging.getLogger(__name__)

router=APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

@router.get("/")
async def root():
    return {"hi"}

@router.get("/test-db")
async def testdb():
    with engine.connect() as connection:
        result=connection.execute(text("SELECT version()"))
        return {"database":result.scalar}

@router.post("/register", response_model=schemas.user_resp)
async def register(user:schemas.user_reg,db:Session=Depends(get_db)):
    #check if email already exists
    existing_user=db.query(models.User).filter(user.email==models.User.email).first()
    if existing_user:
        raise HTTPException(

            status_code=409,

            detail="Email already registered"

        )
    hashed=hash_password(user.password)
    # Create user

    new_user = models.User(

        username=user.username,

        email=user.email,

        hashed_password=hashed

    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/login")
def verify(user:schemas.user_login,db:Session=Depends(get_db)):
    # Find user by email

    db_user = db.query(models.User).filter(

        models.User.email == user.email

    ).first()

    if not db_user:

        raise HTTPException(

            status_code=401,

            detail="Invalid email or password"

        )

    # Verify password

    if not verify_password(

        user.password,

        db_user.hashed_password

    ):

        raise HTTPException(

            status_code=401,

            detail="Invalid email or password"

        )

    token=create_token({"sub":str(db_user.id)})
    return {"access+token":token,"access_type":"bearer"}




def get_current_user(token:str=Depends(oauth2_scheme),
                     db:Session=Depends(get_db)):
    try :
        payload=auth.verify_token(token)
        user_id=payload.get("sub")
        if user_id is None:

            raise InvalidTokenError("Invalid token")

    except InvalidTokenError:

        raise HTTPException(

            status_code=401,

            detail="Invalid or expired token",

            headers={"WWW-Authenticate": "Bearer"}

        )
    user = db.query(models.User).filter(models.User.id == user_id).first()

    if user is None:

        raise HTTPException(401, "User not found")

    return user
    

@router.get("/profile")
def get_profile(current_user:models.User=Depends(get_current_user)):
    return current_user


t0=time.perf_counter()
def lap(label):
    global t0
    now=time.perf_counter()
    print(f"{label} : {now-t0:.2f}s")
    t0=now


@router.post("/telegram/webhook")
async def tele_hook(request:Request,background: BackgroundTasks):
    data=await request.json()
    message=data.get("message",{})
    chat_id = message.get("chat", {}).get("id")
    user_id=message.get("from",{}).get("id")
    first_name = message.get("from",{}).get("first_name")
    user_text = message.get("text")
    lap("start")

    token=await acquire_lock(user_id); lap("lock")
    if not token:
        return {"ok":True}
    if user_text=="/report":
        try:
            pdf=await build_and_send_report(user_id,first_name); lap("get pdf")
            await send_pdf(chat_id=chat_id, pdf_bytes=pdf); lap("sending pdf")
        except Exception as e:
            return e
        return {"status": "received"}
    reply=None
    try:
        if chat_id and user_text:
            recent=await get_msg(user_id); lap("get message")
            await send_typing(chat_id)
            flag="yes"
            # await intent_check(user_text); lap("intent")
            if flag=="yes":
                summary=await get_summary(user_id)
                reply= await generate_response(summary,to_lc(recent),user_text); lap("reply")

                await add_msg(user_id,ChatMessage(role="user",text=user_text)); lap("add_msg")
                await add_msg(user_id,ChatMessage(role="bot",text=reply)); lap("addd_reply")

                await send_message(chat_id=chat_id,text=reply); lap("send_msg")
            else:
                reply=" sorry i can't help u with it "
                await send_message(chat_id=chat_id,text=reply)

    except Exception as e:
        logger.exception("telegram hook failed")
        try:
            if chat_id:
                await send_message(chat_id==chat_id,text="system is down currently , please try later")
        except:
            logger.exception("failed to send error notification")
           
    finally:
        await remove_lock(user_id,token); lap("release lock")

        background.add_task(archive_task, user_id, first_name, user_text, reply); lap("adding in db")
        background.add_task(summary_task, user_id)

    return {"status": "received"}
