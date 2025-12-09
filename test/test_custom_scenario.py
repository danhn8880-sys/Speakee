from api.service.scenario_service import custom_senario
from api.schema.scenario_schema import ScenarioRequest
import asyncio
data = ScenarioRequest(
    user_id=1,
    title="Phỏng vấn Backend Engineer",
    ai_role="Nhà tuyển dụng",
    user_role="Ứng viên",
    extra_description=None,
    expected_result=None
)

response = asyncio.run(custom_senario(data))
print(response)