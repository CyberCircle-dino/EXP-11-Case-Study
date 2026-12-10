from contextlib import asynccontextmanager

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from app.core.endpoint_policy import guarded_client
from app.core.errors import AppError


class ModelGateway:
    def __init__(self, model: ChatOpenAI, method: str):
        self.model, self.method = model, method
        self.usage: dict[str, int] = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

    async def structured(self, schema: type[BaseModel], prompt: str, payload: str):
        self.usage["calls"] += 1
        result = await self.model.with_structured_output(
            schema,
            method=self.method,
            include_raw=True,
        ).ainvoke([SystemMessage(content=prompt), HumanMessage(content=payload)])
        usage = getattr(result.get("raw"), "usage_metadata", None) or {}
        for field in ("input_tokens", "output_tokens"):
            self.usage[field] += usage.get(field, 0)
        if result.get("parsing_error") or result.get("parsed") is None:
            raise AppError(
                "MODEL_OUTPUT_INVALID",
                "The model did not return valid structured output.",
                502,
                True,
            )
        return result["parsed"]


@asynccontextmanager
async def open_gateway(config: dict, api_key: str):
    async with guarded_client(config["base_url"], config["timeout_seconds"]) as client:
        model = ChatOpenAI(
            model=config["model_name"],
            base_url=config["base_url"],
            api_key=api_key,
            timeout=config["timeout_seconds"],
            max_retries=0,
            http_async_client=client,
            use_responses_api=False,
        )
        yield ModelGateway(model, config["output_method"])
