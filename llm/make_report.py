import asyncio
from io import BytesIO
from xml.sax.saxutils import escape

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import ListFlowable, Paragraph, SimpleDocTemplate, Spacer

from services.episode import build_report_context   # your episode helper
from services.summary import get_summary


# ---------- 1. Schema ----------

class Change(BaseModel):
    what: str = Field(description="What needs to change, one sentence")
    how: str = Field(description="Concrete way to do it this week, one or two sentences")

class Report(BaseModel):
    overview: str = Field(description="3-4 blunt sentences on where this person stands")
    score: int = Field(description="Wellbeing score from 0 to 100, see rubric")
    score_reason: str = Field(description="2 sentences explaining the score using the data")
    problems: list[str] = Field(description="3-5 main problems the user is facing")
    pulling_you_down: list[str] = Field(description="2-4 habits, thoughts or situations dragging them down")
    where_youre_right: list[str] = Field(description="2-4 things they are right about or doing well")
    where_youre_wrong: list[str] = Field(description="2-4 specific beliefs or behaviours they have wrong")
    what_to_change: list[Change] = Field(description="3-5 changes, most important first")
    growth_score: int = Field(description="0-100, how much room and potential to improve")
    growth_note: str = Field(description="2-3 sentences on what could realistically change")
    evidence: str = Field(description="One of: thin, moderate, solid")


# ---------- 2. Prompt ----------

SYSTEM = """You write a blunt, honest assessment of one person from their chat history \
with a wellbeing companion. Be direct. No flattery, no padding, no softening phrases.

Rules:
- Use only the material given. Cite specifics and roughly when ("in early November you...").
- Call out contradictions between what they say and what they do.
- Where they are wrong, say so plainly and say why. Where they are right, say that too.
- Be harsh on behaviours, habits and thinking. Never insult the person or attack their worth.
- No diagnoses and no disorder names. Describe what you see in plain words.
- Never mention methods or details of self-harm.
- If the data is thin, say so and set evidence to "thin" and keep claims modest.
- Write to the user as "you".

Score rubric (0-100): 80+ doing well, 60-79 okay with real issues, 40-59 struggling, \
20-39 struggling badly, below 20 severe distress. Base it on mood estimates, how often \
sleep, worry, low mood and self-worth problems appear, and the trend."""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    ("user",
     "Rolling summary:\n{summary}\n\n"
     "Timeline of conversation digests (oldest to newest):\n{snapshots}\n\n"
     "How often wellbeing areas came up:\n{area_counts}\n\n"
     "Quotes from the user:\n{quotes}"),
])

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.4, max_output_tokens=4096)
chain = prompt | llm.with_structured_output(Report)


# ---------- 3. Generate ----------

async def generate_report(telegram_id: int) -> tuple[Report | None, bool]:
    ctx = await asyncio.to_thread(build_report_context, telegram_id)
    # if ctx["any_risk_flag"]:
    #     return None, True                      # skip the harsh report
    summary = await get_summary(telegram_id)

    rep = await chain.ainvoke({
        "summary": summary or "(none)",
        "snapshots": ctx["snapshots"] or "(none)",
        "area_counts": ctx["area_counts"] or "(none)",
        "quotes": ctx["quotes"] or "(none)",
    })
    rep.score = max(0, min(100, rep.score))
    rep.growth_score = max(0, min(100, rep.growth_score))
    return rep, False


# ---------- 4. PDF ----------

def build_pdf(name: str, r: Report) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Your Report",
                            leftMargin=50, rightMargin=50, topMargin=50, bottomMargin=50)
    s = getSampleStyleSheet()
    body = s["BodyText"]; body.leading = 15
    h = ParagraphStyle("h", parent=s["Heading2"], textColor=colors.HexColor("#3B6EA5"), spaceBefore=14)
    big = ParagraphStyle("big", parent=s["Title"], fontSize=42, textColor=colors.HexColor("#3B6EA5"))

    def P(text, style=body): return Paragraph(escape(str(text)), style)
    def bullets(items): return ListFlowable([P(i) for i in items], bulletType="bullet", leftIndent=14)

    story = [
        P(f"Your Report, {name}", s["Title"]),
        P(r.overview), Spacer(1, 10),
        P("Wellbeing score (estimate)", h),
        P(f"{r.score} / 100", big),
        P(r.score_reason),
        P("Problems you are facing", h), bullets(r.problems),
        P("What is pulling you down", h), bullets(r.pulling_you_down),
        P("Where you are right", h), bullets(r.where_youre_right),
        P("Where you are wrong", h), bullets(r.where_youre_wrong),
        P("What to change, and how", h),
        ListFlowable([P(f"{c.what} {c.how}") for c in r.what_to_change], bulletType="1"),
        P(f"Room to grow: {r.growth_score} / 100", h),
        P(r.growth_note),
        Spacer(1, 16),
        P(f"Based on {r.evidence} evidence from your chats. This is an AI's reading of your "
          "conversations, not a diagnosis or medical advice.", s["Italic"]),
    ]
    doc.build(story)
    buf.seek(0)
    return buf


# ---------- 5. Run it ----------

async def build_and_send_report(telegram_id: int, name: str):
    rep, risky = await generate_report(telegram_id)
    # if risky:
    #     await send_message(chat_id, "I've been thinking about how rough things have been for you "
    #                                 "lately, and I'd rather talk with you about that than hand you a report. "
    #                                 "How are you doing today?")
    #     return
    pdf = await asyncio.to_thread(build_pdf, name, rep)
    # await send_document(chat_id, pdf, "Here is your report.")
    return pdf