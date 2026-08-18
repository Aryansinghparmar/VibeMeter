import os
from openai import OpenAI

def get_llm_client() -> tuple[OpenAI, str]:
    """
    Returns a configured OpenAI-compatible client and the target model name.
    """
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    api_key = os.getenv("LLM_API_KEY")
    model_name = os.getenv("LLM_MODEL", "gpt-4o-mini")
    
    client = OpenAI(
        base_url=base_url,
        api_key=api_key
    )
    return client, model_name

def generate_chat_completion(messages: list[dict], response_format_json: bool = False) -> str:
    """
    Wrapper to generate chat completions using the OpenAI-compatible SDK.
    `messages` should be in the format: [{"role": "system", "content": "..."}]
    """
    client, model = get_llm_client()
    
    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "top_p": 0.7,
        "max_tokens": 4096,
    }
    
    if response_format_json:
        kwargs["response_format"] = {"type": "json_object"}
        
    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content
