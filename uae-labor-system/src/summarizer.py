from transformers import pipeline


# Initialize summarization pipeline (lazy loaded)
_summarizer = None


def get_summarizer():
    global _summarizer
    if _summarizer is None:
        _summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
    return _summarizer


def summarize(conversation):
    """
    Summarize conversation into permanent facts.
    Keep only policy-relevant information.
    """
    # Convert conversation to text
    if isinstance(conversation, list):
        conv_text = "\n".join([f"{msg.get('role', 'user')}: {msg.get('content', '')}" 
                               for msg in conversation])
    else:
        conv_text = str(conversation)
    
    # Limit text length for summarization
    max_length = 1024
    if len(conv_text) > max_length:
        conv_text = conv_text[:max_length]
    
    try:
        summarizer = get_summarizer()
        result = summarizer(conv_text, max_length=150, min_length=30, do_sample=False)
        return result[0]['summary_text']
    except Exception as e:
        # Fallback to simple truncation if summarization fails
        return f"Conversation summary: {conv_text[:200]}..."
