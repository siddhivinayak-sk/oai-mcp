import os
import logging
from openai import AzureOpenAI
from openai.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam

def search_context(
        query, 
        openai_model,
        openai_version,
        openai_endpoint,
        openai_key,
        search_endpoint,
        search_key,
        search_index,
        search_top_n,
        system_prompt,
        ):
    try:
        client = AzureOpenAI(
            azure_endpoint=openai_endpoint,
            api_key=openai_key,
            api_version=openai_version,
        )
        messages = [
            ChatCompletionSystemMessageParam(role="system", content=system_prompt),
            ChatCompletionUserMessageParam(role="user", content=query)
        ]
        completion = client.chat.completions.create(
            model=openai_model,
            messages=messages,
            max_tokens=13107,
            temperature=0.1,
            top_p=0.95,
            frequency_penalty=0,
            presence_penalty=0,
            stop=None,
            extra_body={
                "data_sources": [{
                    "type": "azure_search",
                    "parameters": {
                        "endpoint": f"{search_endpoint}",
                        "index_name": f"{search_index}",
                        "semantic_configuration": "default",
                        "query_type": "semantic",
                        "fields_mapping": {},
                        "in_scope": True,
                        "filter": None,
                        "strictness": 3,
                        "top_n_documents": search_top_n,
                        "authentication": {
                            "type": "api_key",
                            "key": f"{search_key}"
                        }
                    }
                }]
            }
        )
        return completion
    except Exception as e:
        logging.exception("Error while getting context from Azure OpenAI")
        raise

def transform_context_to_text(response):
    content = response.choices[0].message.content if response and response.choices else ""
    context = response.choices[0].message.context if response and response.choices else ""
    return {
        "content": content,
        "context": context,
    }


async def handle_oai(query,
        openai_model,
        openai_version,
        openai_endpoint,
        openai_key,
        search_endpoint,
        search_key,
        search_index,
        search_top_n,
        system_prompt,
        ):
    try:
        context = search_context(query,
            openai_model,
            openai_version,
            openai_endpoint,
            openai_key,
            search_endpoint,
            search_key,
            search_index,
            search_top_n,
            system_prompt,
        )
        context_text = transform_context_to_text(context)
        return {"result": context_text}
    except Exception as e:
        return {"error": str(e)}
