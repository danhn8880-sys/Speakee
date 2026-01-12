from module.domain.agent.agent import Agent
import asyncio

# async def main():
#     client = Agent()

#     res = await client.generate(
#         system_prompt="Bạn là một trợ lý tư vấn viên hữu ích và chính xác.",
#         user_prompt="Bây giờ là mấy giờ và ngày mấy?",
#     )
#     print(res)


# if __name__ == "__main__":
#     asyncio.run(main())

llm = Agent()
res = asyncio.run(llm.generate(
        system_prompt="Bạn là một trợ lý tư vấn viên hữu ích và chính xác.",
        user_prompt="Bây giờ là mấy giờ và ngày mấy?",
    ))

print(res)