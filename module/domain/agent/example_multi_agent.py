"""
Test script for Multi-Agent System
"""
import asyncio
from module.domain.agent.multi_agent import MultiAgentOrchestrator


async def test():
    """Test case 1: Relevant message - AI responds with streaming"""
    print("\n" + "=" * 70)
    print("TEST 1: RELEVANT MESSAGE (Streaming Response)")
    print("=" * 70)
    
    orchestrator = MultiAgentOrchestrator()
    
    # Scenario configuration
    scenario_title = "Phỏng vấn Backend Engineer"
    ai_role = "Nhà tuyển dụng"
    user_role = "Ứng viên"
    extra_info = [
        "Công ty đang tìm kiếm backend engineer với kinh nghiệm Node.js, NestJS",
        "Vị trí yêu cầu 2-3 năm kinh nghiệm",
        "Cần có kiến thức về microservices và Docker"
    ]
    conversation_history = [
        {"role": "ai", "content": "Hello! Can you tell me a little about yourself?"},
        {"role": "user", "content": "My name is John. I'm a backend developer with 3 years of experience."}
    ]
    
    user_message = "I've worked with Node.js and NestJS for 2 years. I also have experience with Docker."
    print(f"\n👤 User: {user_message}")
    print(f"\n🤖 AI Response (streaming):")
    print("-" * 50)
    
    full_response = ""
    suggestion = ""
    
    # Sử dụng async for để lặp qua các event từ streaming
    async for event in orchestrator.process_streaming(
        user_message=user_message,
        scenario_title=scenario_title,
        ai_role=ai_role,
        user_role=user_role,
        extra_info=extra_info,
        conversation_history=conversation_history
    ):
        if event["type"] == "token":
            # In từng token realtime
            print(event["content"], end="", flush=True)
            full_response += event["content"]
            
        elif event["type"] == "suggestion":
            print("\n" + "-" * 50)
            print(f"\n💡 Suggestion for User:\n{event['content']}")
            suggestion = event["content"]
            
        elif event["type"] == "not_relevant":
            print(f"\n⚠️ Message Not Relevant!")
            print(f"Explanation: {event['data'].get('explanation', 'N/A')}")
            print(f"Guidance: {event['data'].get('guidance', 'N/A')}")
            
        elif event["type"] == "done":
            print("\n" + "-" * 50)
            print(f"\n✅ Test 1 Completed")

async def main():
    """Run all tests"""
    print("\n" + "🚀 " * 20)
    print("MULTI-AGENT ORCHESTRATOR TEST SUITE")
    print("🚀 " * 20)
    
    # Run tests
    await test()
    
    print("\n" + "=" * 70)
    print("✅ ALL TESTS COMPLETED")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

