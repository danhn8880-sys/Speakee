"""
Test: RolePlayAgent với expected_result (goals)
Scenario: Coffee meeting với 3 goals từ screenshots
"""

import asyncio
from module.domain.agent.role_play_agent import RolePlayAgent


async def test_roleplay_with_goals():
    """Test RolePlayAgent với expected_result để đảm bảo AI dẫn dắt theo goals"""
    
    agent = RolePlayAgent()
    
    # Scenario từ screenshots
    scenario_title = "Meeting for Coffee"
    ai_role = "Friend"
    user_role = "Friend"
    extra_info = ["Two old friends who haven't met in a long time"]
    
    # Goals mà user cần hoàn thành (từ screenshots)
    expected_result = [
        "Recommend a specific cafe (Gợi ý tên quán cà phê)",
        "Describe the atmosphere (Mô tả không gian: yên tĩnh/đẹp...)",
        "Suggest a meeting time (Đề xuất giờ gặp mặt)",
    ]
    
    completed_tasks = []  # Chưa hoàn thành goal nào
    
    # Simulate conversation history (giống screenshots)
    conversation_history = [
        {"role": "ai", "content": "Hey! It's been a long time! Let's meet for coffee soon. What cafe do you like?"},
        {"role": "user", "content": "Highland Coffee, please."},
    ]
    
    print("=" * 60)
    print("🧪 TEST: RolePlayAgent với Goals")
    print("=" * 60)
    print(f"\n📋 Scenario: {scenario_title}")
    print(f"🎯 Goals cần hoàn thành:")
    for i, goal in enumerate(expected_result, 1):
        status = "✅" if goal in completed_tasks else "⬜"
        print(f"   {status} {i}. {goal}")
    
    print(f"\n💬 User vừa nói: 'Highland Coffee, please.'")
    print("-" * 60)
    
    # Test 1: Opening message
    print("\n📤 Test 1: AI response với goals...")
    full_response = ""
    async for token in agent.stream_response(
        user_message="Highland Coffee, please.",
        scenario_title=scenario_title,
        ai_role=ai_role,
        user_role=user_role,
        extra_info=extra_info,
        expected_result=expected_result,
        completed_tasks=completed_tasks,
        conversation_history=conversation_history,
        is_opening=False,
        is_streaming=True,
    ):
        full_response += token
        print(token, end="", flush=True)
    
    print("\n" + "-" * 60)
    print(f"\n🤖 AI Response: {full_response}")
    
    # Validate: AI nên đề cập đến atmosphere hoặc meeting time (goal 2 hoặc 3)
    # vì goal 1 (recommend cafe) đã được user thực hiện
    print("\n" + "=" * 60)
    print("🔍 VALIDATION:")
    
    keywords_goal2 = ["atmosphere", "place", "quiet", "nice", "cozy", "how is", "what is it like"]
    keywords_goal3 = ["time", "when", "meet", "day", "morning", "afternoon", "evening"]
    
    response_lower = full_response.lower()
    
    mentions_atmosphere = any(kw in response_lower for kw in keywords_goal2)
    mentions_time = any(kw in response_lower for kw in keywords_goal3)
    
    if mentions_atmosphere or mentions_time:
        print("✅ AI đã dẫn dắt user đến goal tiếp theo!")
        if mentions_atmosphere:
            print("   → Đề cập đến ATMOSPHERE (Goal 2)")
        if mentions_time:
            print("   → Đề cập đến MEETING TIME (Goal 3)")
    else:
        print("⚠️  AI có thể chưa dẫn dắt đúng goal. Kiểm tra lại response.")
        print("   (Có thể AI đang acknowledge goal 1 trước khi chuyển goal)")
    
    print("=" * 60)


async def test_opening_with_goals():
    """Test câu mở đầu có dẫn dắt đến goal đầu tiên không"""
    
    agent = RolePlayAgent()
    
    scenario_title = "Meeting for Coffee"
    ai_role = "Friend"
    user_role = "Friend"
    extra_info = ["Two old friends who haven't met in a long time"]
    
    expected_result = [
        "Recommend a specific cafe (Gợi ý tên quán cà phê)",
        "Describe the atmosphere (Mô tả không gian: yên tĩnh/đẹp...)",
        "Suggest a meeting time (Đề xuất giờ gặp mặt)",
    ]
    
    print("\n" + "=" * 60)
    print("🧪 TEST: Opening message với Goals")
    print("=" * 60)
    
    print("\n📤 Generating opening message...")
    full_response = ""
    async for token in agent.stream_response(
        user_message="",
        scenario_title=scenario_title,
        ai_role=ai_role,
        user_role=user_role,
        extra_info=extra_info,
        expected_result=expected_result,
        completed_tasks=[],
        conversation_history=[],
        is_opening=True,
        is_streaming=True,
    ):
        full_response += token
        print(token, end="", flush=True)
    
    print("\n" + "-" * 60)
    print(f"\n🤖 Opening: {full_response}")
    
    # Validate: Opening nên dẫn dắt đến goal 1 (recommend cafe)
    keywords_goal1 = ["cafe", "coffee", "place", "where", "meet"]
    response_lower = full_response.lower()
    mentions_cafe = any(kw in response_lower for kw in keywords_goal1)
    
    print("\n🔍 VALIDATION:")
    if mentions_cafe:
        print("✅ Opening message dẫn dắt đến Goal 1 (Recommend cafe)")
    else:
        print("⚠️  Opening có thể chưa dẫn dắt đúng goal 1")
    
    print("=" * 60)


if __name__ == "__main__":
    print("\n🚀 Starting RolePlayAgent Tests with Goals...\n")
    
    # Run tests
    asyncio.run(test_opening_with_goals())
    asyncio.run(test_roleplay_with_goals())
    
    print("\n✅ Tests completed!")
