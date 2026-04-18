import os
import sys
import json
import logging
from typing import List, Literal

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "backend")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "backend/app")))

from pydantic import BaseModel, Field, ValidationError
from openai import OpenAI

from dotenv import load_dotenv
load_dotenv("backend/.env", override=True)

from backend.app.config.llm_config import get_config, reload_config

logging.basicConfig(level=logging.INFO, format='%(message)s')

class DataPoint(BaseModel):
    name: str = Field(..., description="指标名称，如'渗透率'")
    value: float = Field(..., description="具体的数值，必须是数字格式")
    unit: str = Field(..., description="单位，如'%'或'万辆'")

class ExtractedFact(BaseModel):
    content: str = Field(..., description="提取出的核心内容事实陈述")
    source_name: str = Field(..., description="信源名称（从给定的上下文推断）")
    source_type: Literal["official", "news", "report", "self_media"] = Field(
        ..., description="信源的类型，只能是 official, news, report 或 self_media"
    )
    credibility_score: float = Field(..., ge=0.0, le=1.0, description="你对这条信息的可信度打分，范围0.0到1.0")
    data_points: List[DataPoint] = Field(default_factory=list, description="提取出的任何具体数值指标")

class ScoutAnalysis(BaseModel):
    extracted_facts: List[ExtractedFact]
    key_insights: List[str] = Field(..., description="基于这些事实，你提炼的核心观点 (1到2句)")

class RealIndustrialScoutAgent:
    def __init__(self):
        reload_config()
        self.config = get_config()
        self.client = OpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url
        )
        self.model = "gpt-4o-2024-08-06" # 这个模型是目前唯一支持 parse() 的，确保你有权限访问它！
        logging.info(f"✅ 成功初始化真实 LLM。Base_URL: {self.config.base_url}, Agent Model: {self.model}\n")

    def call_llm_native(self, sys_prompt: str, user_prompt: str) -> ScoutAnalysis:
        logging.info("🌐 [Native] 正在利用模型底层的原生的 parse() 进行结构化调用（非拼接 Prompt）...")
        
        # ⚠️ 看这里：调用的是 parse()！
        # 这个方法会在底层将 Pydantic Schema 转换为 JSON Schema 传给 OpenAI 的 response_format 参数。
        response = self.client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            response_format=ScoutAnalysis # 直接把 Pydantic 类传进去！
        )
        
        return response.choices[0].message.parsed # 返回的就是 Pydantic 对象

    def process_with_retry(self, input_text: str, max_retries: int = 3) -> ScoutAnalysis:
        # Prompt 里再也不需要写要求生成 JSON 了！
        sys_prompt = "你是一个高级 Scout 分析师。你的任务是分析用户的文本，并提取出事实和核心观点。"
        user_prompt = f"请分析以下文章段落并提取信息：\n\n{input_text}"
        
        for attempt in range(1, max_retries + 1):
            logging.info(f"🔍 [第 {attempt} 次] 发起原生 API 结构化请求...")
            try:
                validated_data = self.call_llm_native(sys_prompt, user_prompt)
                logging.info(f"🎯 引擎级别原生校验通过！")
                return validated_data
                
            except Exception as err:
                error_msg = f"LLM底层返回的数据不符合预期的参数：{err}"
                logging.warning(f"⚠️ 拦截到底层 API 报错:\n{err}\n准备发起重试...")
            
            if attempt == max_retries:
                raise Exception(f"经过 {max_retries} 次自我重试还是无法生成合规的数据格式！最终错误：{error_msg}")

            user_prompt = (
                f"在上一轮你的输出中，由于参数合规限制，从而遇到了下面的错误：\n"
                f"---- 错误栈起始 ----\n{error_msg}\n---- 错误栈结束 ----\n\n"
                f"你需要反思并修正在上一轮输出。请再次通过提供的 Schema 工具调用输出绝对合规的内容！\n\n"
                f"原始输入是：\n{input_text}"
            )

if __name__ == "__main__":
    messy_user_input = (
        "我今儿下午看了一个微信大V发的文章，那个号叫『车圈百晓生』。他里面提到说，"
        "2023年的上半年，咱们国家的插电式混动电车的销量直接到了43.5万辆，"
        "同比增长了80%。但是纯电就稍微拉跨一点，增长只有30%。"
    )
    print("-" * 60)
    print("🚀 启动 [Native API] 的工业级结构化测试......")
    print("-" * 60)
    try:
        agent = RealIndustrialScoutAgent()
        result = agent.process_with_retry(messy_user_input)
        print("\n" + "=" * 60)
        print("✅ 这是我们确保在后台得到 100% Type-Safe (类型安全) 的结果层:")
        print("=" * 60)
        print(result.model_dump_json(indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"\n❌ 执行失败：(这通常意味着你代理的这个模型不支持 parse 方法) => ", e)
