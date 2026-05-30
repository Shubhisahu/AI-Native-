import os
import json
import logging
from typing import Any, Dict, Optional, Type
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel

logger = logging.getLogger("agent_llm")

def get_llm(temperature: float = 0.2) -> BaseChatModel:
    """Instantiate the ChatOpenAI model or fallback if key is missing."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key.startswith("gAAAAA") or "DUMMY" in api_key:
        logger.info("No valid OpenAI API key detected. Agents will execute via high-fidelity local simulator.")
        return None
        
    return ChatOpenAI(
        model="gpt-4o",
        temperature=temperature,
        api_key=api_key,
        max_tokens=2048
    )

async def call_structured_llm(
    prompt: str, 
    system_prompt: str, 
    response_model: Type[BaseModel],
    simulator_fallback: Any,
    temperature: float = 0.2
) -> tuple[Any, int]:
    """
    Executes a structured LLM call using LangChain's structured output.
    Returns the parsed output object and the estimated token count.
    """
    llm = get_llm(temperature)
    
    if not llm:
        # Fallback to local simulator
        logger.info("Executing structured LLM fallback...")
        return simulator_fallback, 150

    try:
        structured_llm = llm.with_structured_output(response_model)
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=prompt)
        ]
        result = await structured_llm.ainvoke(messages)
        
        # Estimate token usage
        # Average prompt length + output length in tokens
        token_estimate = len(prompt.split()) + len(system_prompt.split()) + 300
        
        return result, token_estimate
    except Exception as e:
        logger.error(f"Error calling structured OpenAI LLM: {e}. Falling back to simulator.")
        return simulator_fallback, 150
