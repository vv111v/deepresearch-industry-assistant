"""
DeepResearch V3.0 - Agent 基类

所有专家Agent的基类，提供通用的 LLM 调用、结构化输出、日志记录等功能。
"""

import asyncio
import json
import logging
import os
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Type, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from ..state import AgentLog, ResearchState

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s')

ResponseModelT = TypeVar("ResponseModelT", bound=BaseModel)


class BaseAgent(ABC):
    """Agent 基类。"""

    def __init__(
        self,
        name: str,
        role: str,
        llm_api_key: str,
        llm_base_url: str,
        model: str = "qwen-max",
        use_pydantic_output: Optional[bool] = None,
        structured_retry_count: int = 3,
    ):
        self.name = name
        self.role = role
        self.model = model
        self.client = OpenAI(api_key=llm_api_key, base_url=llm_base_url)
        self.logger = logging.getLogger(f"Agent.{name}")
        self.use_pydantic_output = use_pydantic_output
        self.structured_retry_count = max(1, structured_retry_count)

    @abstractmethod
    async def process(self, state: ResearchState) -> ResearchState:
        pass

    async def call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = True,
        temperature: float = 0.3,
        max_tokens: int = 8000,
    ) -> str:
        """调用 LLM。"""
        start_time = time.time()

        try:
            kwargs = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }

            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = await asyncio.to_thread(self.client.chat.completions.create, **kwargs)
            content = self._normalize_message_content(response.choices[0].message.content)
            duration = int((time.time() - start_time) * 1000)
            self.logger.info("LLM call completed in %sms, response length: %s", duration, len(content))
            return content
        except Exception as e:
            self.logger.error("LLM call failed: %s", e)
            raise

    def structured_output_enabled(self) -> bool:
        if self.use_pydantic_output is not None:
            return self.use_pydantic_output
        return os.getenv("USE_PYDANTIC_OUTPUT", "").strip().lower() in {"1", "true", "yes", "on"}

    async def call_json(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Optional[Type[ResponseModelT]] = None,
        temperature: float = 0.3,
        max_tokens: int = 8000,
        max_retries: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Unified JSON call entrypoint for legacy and structured modes."""
        if not self.structured_output_enabled() or response_model is None:
            response = await self.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                json_mode=True,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return self.parse_json_response(response)

        return await self._call_structured_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=response_model,
            temperature=temperature,
            max_tokens=max_tokens,
            max_retries=max_retries or self.structured_retry_count,
        )

    async def _call_structured_json(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[ResponseModelT],
        temperature: float,
        max_tokens: int,
        max_retries: int,
    ) -> Dict[str, Any]:
        attempt_prompt = user_prompt
        schema_json = json.dumps(response_model.model_json_schema(), ensure_ascii=False, indent=2)
        native_structured_supported = True
        last_error = ""

        for attempt in range(1, max_retries + 1):
            if attempt > 1 and last_error:
                attempt_prompt = (
                    f"{user_prompt}\n\n"
                    f"上一次输出未通过校验，错误如下：\n{last_error}\n\n"
                    "请修正后仅返回符合要求的 JSON。"
                )

            try:
                candidate: Any
                raw_content = ""

                if native_structured_supported:
                    raw_content, candidate = await self._call_llm_native_structured(
                        system_prompt=system_prompt,
                        user_prompt=attempt_prompt,
                        response_model=response_model,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                else:
                    fallback_prompt = (
                        f"{attempt_prompt}\n\n"
                        "请严格遵守以下 JSON Schema，仅输出 JSON，不要输出 Markdown：\n"
                        f"{schema_json}"
                    )
                    raw_content = await self.call_llm(
                        system_prompt=system_prompt,
                        user_prompt=fallback_prompt,
                        json_mode=True,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                    candidate = self.parse_json_response(raw_content)

                if candidate is None:
                    if not raw_content:
                        raise ValueError("Structured output returned neither parsed content nor raw JSON text.")
                    candidate = self.parse_json_response(raw_content)

                validated = response_model.model_validate(candidate)
                validated_data = validated.model_dump(mode="json")
                return self._fix_escaped_values(validated_data)
            except ValidationError as e:
                last_error = str(e)
                self.logger.warning(
                    "Structured JSON validation failed for %s (attempt %s/%s): %s",
                    self.name,
                    attempt,
                    max_retries,
                    e,
                )
            except Exception as e:
                last_error = str(e)
                self.logger.warning(
                    "Structured JSON call failed for %s (attempt %s/%s): %s",
                    self.name,
                    attempt,
                    max_retries,
                    e,
                )
                if native_structured_supported:
                    native_structured_supported = False
                    continue

        self.logger.error("Structured JSON failed after %s attempts for %s", max_retries, self.name)
        return {}

    async def _call_llm_native_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[ResponseModelT],
        temperature: float,
        max_tokens: int,
    ) -> tuple[str, Any]:
        start_time = time.time()
        response = await asyncio.to_thread(
            self.client.beta.chat.completions.parse,
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format=response_model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        message = response.choices[0].message
        raw_content = self._normalize_message_content(getattr(message, "content", ""))
        parsed = getattr(message, "parsed", None)
        refusal = getattr(message, "refusal", None)
        duration = int((time.time() - start_time) * 1000)

        self.logger.info(
            "Structured LLM call completed in %sms, parsed=%s, response length=%s",
            duration,
            parsed is not None,
            len(raw_content),
        )

        if refusal:
            raise ValueError(f"Model refusal: {refusal}")

        if isinstance(parsed, BaseModel):
            return raw_content, parsed.model_dump(mode="json")
        return raw_content, parsed

    def _normalize_message_content(self, content: Any) -> str:
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, dict):
                    text = item.get("text")
                    if text:
                        parts.append(str(text))
                else:
                    text = getattr(item, "text", None)
                    if text:
                        parts.append(str(text))
            return "".join(parts)
        return str(content)

    def parse_json_response(self, response: str) -> Dict[str, Any]:
        """安全解析JSON响应，处理markdown代码块和格式问题。"""
        import re

        def try_parse(s: str) -> Optional[Dict]:
            s = s.strip()
            if s.startswith("\ufeff"):
                s = s[1:]

            try:
                result = json.loads(s)
                return self._fix_escaped_values(result)
            except json.JSONDecodeError:
                pass

            try:
                s = re.sub(r'(?<!\\)\\(?!["\\/bfnrtu])', '', s)
                s = re.sub(r'//.*?$', '', s, flags=re.MULTILINE)
                s = re.sub(r'/\*.*?\*/', '', s, flags=re.DOTALL)
                s = re.sub(r',(\s*[}\]])', r'\1', s)
                s = re.sub(r'([}\]])(\s*)([{\[])', r'\1,\2\3', s)
                s = re.sub(r'(\{|\,)\s*(\w+)\s*:', r'\1"\2":', s)
                result = json.loads(s)
                return self._fix_escaped_values(result)
            except json.JSONDecodeError:
                pass

            return None

        result = try_parse(response)
        if result:
            self.logger.debug("Direct JSON parse succeeded")
            return result

        code_block_pattern = r'```(?:json)?\s*([\s\S]*?)\s*```'
        match = re.search(code_block_pattern, response)
        if match:
            result = try_parse(match.group(1))
            if result:
                self.logger.debug("Extracted JSON from code block")
                return result

        start = response.find('{')
        end = response.rfind('}')
        if start != -1 and end != -1 and end > start:
            result = try_parse(response[start:end + 1])
            if result:
                self.logger.debug("Extracted JSON from braces")
                return result

        try:
            import ast

            s = response
            s = re.sub(r'\btrue\b', 'True', s)
            s = re.sub(r'\bfalse\b', 'False', s)
            s = re.sub(r'\bnull\b', 'None', s)
            start = s.find('{')
            end = s.rfind('}')
            if start != -1 and end != -1:
                result = ast.literal_eval(s[start:end + 1])
                if isinstance(result, dict):
                    self.logger.debug("Parsed using ast.literal_eval")
                    return result
        except Exception:
            pass

        self.logger.error("JSON parse error, could not extract valid JSON")
        self.logger.warning("Raw response (first 800 chars): %s", response[:800])
        return {}

    def _fix_escaped_values(self, obj: Any, key: str = None) -> Any:
        if isinstance(obj, dict):
            return {k: self._fix_escaped_values(v, key=k) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._fix_escaped_values(item, key=key) for item in obj]
        if isinstance(obj, str):
            if key in ("code", "fixed_code", "revised_content"):
                return obj
            result = obj
            result = result.replace("\\\\n", "\n")
            result = result.replace("\\n", "\n")
            result = result.replace("\\\\r", "\r")
            result = result.replace("\\r", "\r")
            result = result.replace("\\\\t", "\t")
            result = result.replace("\\t", "\t")
            return result
        return obj

    def add_message(self, state: ResearchState, event_type: str, content: Any) -> None:
        message = {
            "type": event_type,
            "agent": self.name,
            "timestamp": datetime.now().isoformat(),
            "content": content,
        }
        state["messages"].append(message)

        if "_message_queue" in state and state["_message_queue"] is not None:
            try:
                state["_message_queue"].put_nowait(message)
                self.logger.info(
                    "[SSE] Queued event: %s (queue size: %s)",
                    event_type,
                    state["_message_queue"].qsize(),
                )
            except Exception as e:
                self.logger.warning("Failed to push message to queue: %s", e)
        else:
            self.logger.warning("[SSE] No queue available for event: %s", event_type)

    def add_log(
        self,
        state: ResearchState,
        action: str,
        input_summary: str,
        output_summary: str,
        duration_ms: int,
        tokens_used: int = 0,
    ) -> None:
        log = {
            "timestamp": datetime.now().isoformat(),
            "agent": self.name,
            "action": action,
            "input_summary": input_summary,
            "output_summary": output_summary,
            "duration_ms": duration_ms,
            "tokens_used": tokens_used,
        }
        state["logs"].append(log)


class AgentRegistry:
    """Agent 注册表"""

    _agents: Dict[str, BaseAgent] = {}

    @classmethod
    def register(cls, agent: BaseAgent) -> None:
        cls._agents[agent.name] = agent

    @classmethod
    def get(cls, name: str) -> Optional[BaseAgent]:
        return cls._agents.get(name)

    @classmethod
    def all(cls) -> Dict[str, BaseAgent]:
        return cls._agents.copy()
