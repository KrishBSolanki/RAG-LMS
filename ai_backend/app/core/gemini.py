import os

from dotenv import load_dotenv

from groq import Groq


load_dotenv()

client = Groq(
    api_key=os.getenv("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")
)


def ask_gemini(prompt, history=None):
    messages = []
    
    if history:
        for msg in history:
            role = msg.get("role", "user")
            # Groq/Llama uses 'assistant' not 'bot'
            if role == "bot": role = "assistant"
            messages.append({
                "role": role,
                "content": msg.get("content", "")
            })
    
    # Add current system prompt/query
    messages.append({
        "role": "user",
        "content": prompt
    })

    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.3,
        max_tokens=1000
    )

    return completion.choices[0].message.content
