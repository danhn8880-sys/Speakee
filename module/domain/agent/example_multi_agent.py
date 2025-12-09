"""
Example usage of Multi-Agent System
"""
import asyncio
from module.domain.agent.multi_agent import MultiAgentOrchestrator

async def main():
    # Initialize orchestrator
    orchestrator = MultiAgentOrchestrator()
    
    # Scenario data
    scenario_title = "Phỏng vấn Backend Engineer"
    ai_role = "Nhà tuyển dụng"
    user_role = "Ứng viên"
    extra_info = [
        "Công ty đang tìm kiếm backend engineer với kinh nghiệm Node.js, NestJS",
        "Vị trí yêu cầu 2-3 năm kinh nghiệm",
        "Cần có kiến thức về microservices và Docker"
    ]
    
    # Conversation history (optional)
    conversation_history = [
        {"role": "ai", "content": "Hello! Can you tell me a little about yourself?"},
        {"role": "user", "content": "My name is John. I'm a backend developer with 3 years of experience."}
    ]
    
    # Test case 1: Relevant message
    print("=" * 60)
    print("TEST 1: Relevant Message")
    print("=" * 60)
    user_message = "I've worked with Node.js and NestJS for 2 years. I also have experience with Docker."
    
    result = await orchestrator.process(
        user_message=user_message,
        scenario_title=scenario_title,
        ai_role=ai_role,
        user_role=user_role,
        extra_info=extra_info,
        conversation_history=conversation_history
    )
    
    print(f"\n✅ Relevant: {not result.is_not_relevant}")
    print(f"\n👤 AI Message:\n{result.ai_message}")
    print(f"\n💡 Suggestion:\n{result.suggestion}")
    
    # Test case 2: Not relevant message
    print("\n" + "=" * 60)
    print("TEST 2: Not Relevant Message")
    print("=" * 60)
    user_message = "What's the weather like today? I want to go to the beach."
    
    result = await orchestrator.process(
        user_message=user_message,
        scenario_title=scenario_title,
        ai_role=ai_role,
        user_role=user_role,
        extra_info=extra_info,
        conversation_history=conversation_history
    )
    
    print(f"\n❌ Relevant: {not result.is_not_relevant}")
    print(f"\n⚠️ Message:\n{result.not_relevant_message}")
    print(f"\n📝 Explanation:\n{result.explanation}")
    print(f"\n💡 Guidance:\n{result.guidance}")

if __name__ == "__main__":
    asyncio.run(main())

