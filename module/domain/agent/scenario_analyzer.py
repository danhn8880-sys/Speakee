import uuid
from typing import Optional
from module.ai.agent.client_langchain import LangChainClient
from module.ai.agent.prompt import analyzer_system_prompt, analyzer_user_prompt
from api.schema.scenario import ScenarioAnalysis
from module.utils.log import setup_logger

logger = setup_logger(__name__)

class ScenarioAnalyzer:
    def __init__(self):
        self.llm_client = LangChainClient(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.7,  # Creative but controlled
            max_completion_tokens=3000
        )
    
    async def analyze_scenario(
        self,
        content: str,
        language: str = "vi",
        user_id: Optional[str] = None
    ) -> ScenarioAnalysis:
        """
        Phân tích scenario và generate suggestions
        """
        try:
            # Validation
            self._validate_input(content, language)
            
            # Build prompts
            system_prompt = analyzer_system_prompt.format(language=language)
            user_prompt = analyzer_user_prompt.format(content=content)
            
            # Call LLM với structured output
            logger.info(f"Analyzing scenario: {content[:50]}...")
            response = await self.llm_client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=ScenarioAnalysis
            )
            logger.info(f"Analyzer Response: {response}")
            # Post-process
            if not response.scenario_id:
                response.scenario_id = str(uuid.uuid4())
            
            logger.info(f"Analysis complete: {response.scenario_id}")
            return response
            
        except ValueError as e:
            logger.error(f"Validation error: {e}", exc_info=True)
            raise
        except Exception as e:
            logger.error(f"Analysis failed: {e}", exc_info=True)
            raise RuntimeError("Failed to analyze scenario")
    
    def _validate_input(self, content: str, language: str):
        """Validate input parameters"""
        if not content or len(content.strip()) < 10:
            raise ValueError("Content too short (minimum 10 characters)")
        if len(content) > 1000:
            raise ValueError("Content too long (maximum 1000 characters)")
        if language not in ['vi', 'en']:
            raise ValueError("Language must be 'vi' or 'en'")
    
if __name__ == "__main__":
    analyzer = ScenarioAnalyzer()
    response = analyzer.analyze_scenario("Ngày mai em cần thuyết trình dự án marketing cho Vinamilk", "vi")
    print(response)
