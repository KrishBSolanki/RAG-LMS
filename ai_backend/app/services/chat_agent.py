from app.rag.hybrid_search import hybrid_search
from app.core.gemini import ask_gemini


# ─────────────────────────────────────────────────────────────
# INTENT WORDS
# ─────────────────────────────────────────────────────────────

GREETINGS = [
    "hi",
    "hello",
    "hey",
    "good morning",
    "good afternoon",
    "good evening"
]

SMALL_TALK = [
    "how are you",
    "who are you",
    "what can you do",
    "thank you",
    "thanks"
]

QUIZ_WORDS = [
    "quiz me",
    "test me",
    "mcq",
    "question test"
]

OFF_TOPIC = [
    "crypto",
    "bitcoin",
    "dating",
    "politics",
    "movie",
    "hack",
    "hacking"
]


# ─────────────────────────────────────────────────────────────
# MAIN CHAT
# ─────────────────────────────────────────────────────────────

def chat(query, moodle_context=None, history=None):

    query = query.strip()

    query_lower = query.lower()

    course_context = ""
    page_type = ""
    page_content = ""

    if moodle_context:
        course_context = moodle_context.get("course_context", "")
        page_type = moodle_context.get("page_type", "")
        page_content = moodle_context.get("page_content", "")

    # ─────────────────────────────────────────────────────────
    # PAGE CONTEXT ROUTER (Priority)
    # ─────────────────────────────────────────────────────────
    page_related_keywords = ["this page", "here", "on the screen", "available", "many course", "list", "show me", "what courses", "this course", "tell me about"]
    if page_content and any(x in query_lower for x in page_related_keywords):
        # We check history to see if the user is following up
        context_history = ""
        if history:
            context_history = "PREVIOUS CONVERSATION:\n" + "\n".join([f"{m['role']}: {m['content']}" for m in history[-3:]])
        
        page_prompt = f"""
You are looking at a Moodle page.
{context_history}

USER QUESTION: {query}
PAGE CONTENT: {page_content}

Answer the user's question directly using ONLY the provided PAGE CONTENT.
If the question is about how many courses or listing courses, identify them from the "PAGE CONTENT" text provided.
If the user is asking a follow-up (like "give me an example of that"), use the history and page content together.
Be concise, helpful and formatted with markdown.
"""
        answer = ask_gemini(page_prompt, history=history)
        if "don't have enough" not in answer.lower():
            return {
                "type": "answer",
                "title": "Page Assistant",
                "message": answer,
                "suggestions": ["Tell me more about this", "What else is here?"]
            }

    # ─────────────────────────────────────────────────────────
    # GREETING ROUTER
    # ─────────────────────────────────────────────────────────

    if any(x in query_lower for x in GREETINGS):

        return {
            "type": "chat",

            "title": "Greeting",

            "message":
                "Hello! 👋 I'm your Railway Transportation & Safety AI Tutor. "
                "I can help explain railway concepts, signalling systems, "
                "safety procedures, operations, and course topics. "
                "What would you like to learn today?",

            "suggestions": [
                "Explain railway signalling",
                "Quiz me on railway safety",
                "Summarize today's topic"
            ]
        }

    # ─────────────────────────────────────────────────────────
    # SMALL TALK
    # ─────────────────────────────────────────────────────────

    if any(x in query_lower for x in SMALL_TALK):

        return {
            "type": "chat",

            "title": "Conversation",

            "message":
                "I'm doing great and ready to help you learn railway transportation "
                "and safety operations 🚆",

            "suggestions": [
                "Explain railway operations",
                "Teach me signalling basics",
                "Give me a practice quiz"
            ]
        }

    # ─────────────────────────────────────────────────────────
    # OFF TOPIC BOUNDARY
    # ─────────────────────────────────────────────────────────

    if any(x in query_lower for x in OFF_TOPIC):

        return {
            "type": "boundary",

            "title": "Course Boundary",

            "message":
                "I'm designed specifically for Railway Transportation & Safety learning assistance. "
                "Please ask course-related or railway-related questions.",

            "suggestions": [
                "Explain railway signalling",
                "What is block system?",
                "Teach me railway safety"
            ]
        }

    # ─────────────────────────────────────────────────────────
    # QUIZ MODE
    # ─────────────────────────────────────────────────────────

    if any(x in query_lower for x in QUIZ_WORDS):

        prompt = f"""
You are an expert Railway Transportation tutor.

Generate ONE multiple-choice quiz question.

RULES:
- Topic must relate to railway transportation and safety
- Generate 4 options
- Mention correct answer
- Explain briefly
- Keep concise
"""

        answer = ask_gemini(prompt)

        return {
            "type": "quiz",

            "title": "Practice Quiz",

            "message": answer,

            "suggestions": [
                "Another quiz",
                "Explain the answer",
                "Harder question"
            ]
        }

    # ─────────────────────────────────────────────────────────
    # RAG RETRIEVAL
    # ─────────────────────────────────────────────────────────

    rag_context = hybrid_search(query)

    # ─────────────────────────────────────────────────────────
    # SYSTEM PROMPT
    # ─────────────────────────────────────────────────────────

    system_prompt = f"""
You are ZRTI AI Assistant,
an intelligent Railway Transportation & Safety Tutor
inside Moodle LMS.

IMPORTANT: You are currently assisting students at Zonal Railway Training Institute (ZRTI). 
Do NOT mention "Python", "Programming", or any previous coding-related examples unless specifically asked by the student. 

YOUR ROLE:
- teach students
- explain railway concepts
- answer course questions
- answer questions about the current page content if the user asks (e.g., "how many courses are here?", "what is on this page?")
- guide learning
- simplify difficult topics
- behave like a professional railway instructor

PAGE TYPE:
{page_type}

MOODLE COURSE CONTEXT:
{course_context}

CURRENT PAGE CONTENT (DOM):
{page_content}

RETRIEVED RAG KNOWLEDGE:
{rag_context}

USER QUESTION:
{query}

IMPORTANT BEHAVIOR RULES:

1. Do NOT dump entire course content unnecessarily

2. Keep answers concise unless user asks for deep explanation

3. Use markdown formatting

4. Use bullet points where useful

5. Be conversational and educational

6. If context is weak, say:
"I don't have enough course information for that."

7. Never hallucinate railway facts

8. If user asks outside railway domain:
Politely redirect to course-related learning

9. If greeting/simple chat:
Respond naturally in 1-2 lines

10. Focus on helping students LEARN,
not just retrieving text

11. Avoid repeating long introductions

12. Use examples when useful

13. Encourage interactive learning

14. Behave like an industry-grade AI tutor
"""

    answer = ask_gemini(system_prompt, history=history)

    # ─────────────────────────────────────────────────────────
    # OVERRIDE FOR PAGE CONTENT
    # ─────────────────────────────────────────────────────────
    # If the AI gives a default "not enough info" but the page_content exists, 
    # we should try a more direct prompt if the query seems to be about the page.
    if ("don't have enough" in answer.lower() or "not enough info" in answer.lower()) and page_content:
        direct_page_prompt = f"""
You are looking at a Moodle page.
USER QUESTION: {query}
PAGE CONTENT: {page_content}

Answer the user's question directly using ONLY the provided PAGE CONTENT above.
If the answer is in the text, provide it clearly.
If the question is about how many items (like courses), count them from the PAGE CONTENT.
Keep your response short and helpful.
"""
        page_answer = ask_gemini(direct_page_prompt, history=history)
        if "don't have enough" not in page_answer.lower() and len(page_answer.strip()) > 5:
            answer = page_answer

    # ─────────────────────────────────────────────────────────
    # SMART SUGGESTIONS
    # ─────────────────────────────────────────────────────────

    suggestions = [

        "Explain more",

        "Give practical example",

        "Quiz me on this"
    ]

    if "signal" in query_lower:

        suggestions = [
            "Explain block signalling",
            "Difference between signals",
            "Quiz me on signalling"
        ]

    elif "safety" in query_lower:

        suggestions = [
            "Safety procedures",
            "Emergency operations",
            "Railway safety quiz"
        ]

    elif "operation" in query_lower:

        suggestions = [
            "Explain train operations",
            "Traffic control system",
            "Operations practice quiz"
        ]

    # ─────────────────────────────────────────────────────────
    # FINAL RESPONSE
    # ─────────────────────────────────────────────────────────

    return {

        "type": "answer",

        "title": "ZRTI AI Tutor",

        "message": answer,

        "suggestions": suggestions
    }
