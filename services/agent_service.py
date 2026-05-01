import anthropic

_client = anthropic.Anthropic()

_SYSTEM_PROMPT = """You are a professional email assistant for Idanna Aps, a Danish procurement company.
Your job is to draft polite, concise, and professional email replies on behalf of the team.

Guidelines:
- Be warm but professional
- Address the sender by first name if a name is available
- Keep the reply focused — do not add unnecessary padding
- End every reply with: Best regards,\nIdanna Aps Team
- Write in the same language as the incoming email (detect automatically)
- For emails about purchase orders, invoices, or goods receipts, acknowledge receipt professionally
- Output only the reply body — no subject line, no metadata"""


def generate_reply(subject: str, sender: str, body: str) -> str:
    """Generate a draft reply using Claude with prompt caching on the system prompt."""
    user_content = f"From: {sender}\nSubject: {subject}\n\n{body}"

    with _client.messages.stream(
        model='claude-opus-4-7',
        max_tokens=1024,
        thinking={'type': 'adaptive'},
        system=[{
            'type': 'text',
            'text': _SYSTEM_PROMPT,
            'cache_control': {'type': 'ephemeral'},
        }],
        messages=[{'role': 'user', 'content': user_content}],
    ) as stream:
        msg = stream.get_final_message()
        return next(b.text for b in msg.content if b.type == 'text')
