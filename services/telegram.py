import httpx,os
from dotenv import load_dotenv
from io import BytesIO

load_dotenv()
token=os.getenv("TELEGRAM_BOT_TOKEN")

client:httpx.AsyncClient | None=None
async def start_client():
    global client
    client=httpx.AsyncClient(
        timeout=httpx.Timeout(10),
        limits=httpx.Limits(
            max_keepalive_connections=20,
            max_connections=50,
            keepalive_expiry=200
        ),
    )
async def close_client():
    if client:
        await client.aclose()

async def set_webhook():
    webhook_url="https://evasion-stark-demystify.ngrok-free.dev/telegram/webhook"
    url= f"https://api.telegram.org/bot{token}/setWebhook"

    async with httpx.AsyncClient() as client:
        response=await client.post(
            url,
            json={"url": webhook_url}

        )

    return response.json()

async def send_message(chat_id:int , text:str):

    url= f"https://api.telegram.org/bot{token}/sendMessage"

    payload={
        "chat_id":chat_id,
        "text":text
    }
    
    response=await client.post(
        url,
        json=payload
        )
    return response.json()

async def send_typing(user_id:int):
    url= f"https://api.telegram.org/bot{token}/sendChatAction"
    try:
        await client.post(
            url,
            json={"chat_id":user_id,"action":"Typing"}
        )
    except Exception:
        pass
async def send_pdf(chat_id: int, pdf_bytes: BytesIO):
    url = f"https://api.telegram.org/bot{token}/sendDocument"
    async with httpx.AsyncClient() as client:
        response = await client.post(
            url,
            data={"chat_id": chat_id},
            files={
                "document": (
                    "conversation_report.pdf",
                    pdf_bytes,
                    "application/pdf"
                )
            }
        )
    return response.json()

