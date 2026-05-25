import os
import logging
from openai import AzureOpenAI
from dotenv import load_dotenv

logger = logging.getLogger("app.llm")

# Load environment variables
load_dotenv(".env.example")

def generate_response(prompt: str) -> str:
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION")
    deployment_name = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME")
    
    if not api_key or not endpoint:
        raise ValueError(
            "Azure OpenAI API key or endpoint not found. "
            "Please ensure they are set in .env.example."
        )
    
    # Strip any inline comments if they exist
    api_key = api_key.split("#")[0].strip().strip('"').strip("'")
    endpoint = endpoint.split("#")[0].strip().strip('"').strip("'")
    api_version = api_version.split("#")[0].strip().strip('"').strip("'")
    deployment_name = deployment_name.split("#")[0].strip().strip('"').strip("'")

    logger.info(f"Sending request to Azure OpenAI at endpoint: {endpoint}")
    
    client = AzureOpenAI(
        api_key=api_key,
        api_version=api_version,
        azure_endpoint=endpoint
    )
    
    response = client.chat.completions.create(
        model=deployment_name,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
    )
    
    return response.choices[0].message.content
