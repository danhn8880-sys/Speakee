from settings import settings

print(f"MODEL: '{settings.BK_LLM_MODEL}'")
print(f"BASE_URL: '{settings.BK_LLM_BASE_URL}'")
print(f"API_KEY: '{settings.BK_API_KEY[:5]}...'")
