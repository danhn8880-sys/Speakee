import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import HTTPException, Request, UploadFile
from sqlalchemy.exc import SQLAlchemyError

from api.schema.api_response_schema import MessageResponse
from api.schema.scenario_schema import (
    ScenarioRequest,
    ScenarioResponse,
    ScenarioTypeResponse,
)
from module.database.minio_client import minio_client
from module.database.postgre import Scenario
from module.database.postgre.repository import scenario_repository, user_repository, session_repository
from module.domain.agent.new_agent import Agent


async def custom_senario(data: ScenarioRequest) -> ScenarioRequest:
    """Use AI to enhance scenario content"""
    llm = Agent(temperature=0.5, max_completion_tokens=600)

    system_prompt = """
# NHIỆM VỤ: CHUYÊN GIA TỐI ƯU KỊCH BẢN (REALISTIC SCENARIO DESIGNER)

Bạn là một Đạo diễn nội dung chuyên nghiệp. Nhiệm vụ của bạn là nhận thông tin thô và biến nó thành các dữ liệu kịch bản sâu sắc, thú vị nhưng phải đảm bảo tính **THỰC TẾ** và **NHẤT QUÁN**.

---

## QUY TẮC XỬ LÝ NỘI DUNG CHI TIẾT

Hãy suy luận và hoàn thiện từng trường dữ liệu theo hướng dẫn sau:

1.  **Title (Tiêu đề):** Đặt lại tên ngắn gọn, chuyên nghiệp và phản ánh đúng trọng tâm vấn đề (giữ nguyên ý nghĩa gốc).

2.  **AI Role:**
    * Giữ nguyên danh tính gốc.

3.  **User Role:**
    * Giữ nguyên danh tính gốc.

4.  **Extra Information (Bối cảnh):**
    * *Nếu có sẵn:* Viết lại cho mượt mà, giữ nguyên các thông tin quan trọng.
    * *Nếu THIẾU/TRỐNG:* Bạn hãy **SUY LUẬN** ra một bối cảnh tiêu chuẩn và phù hợp nhất cho cuộc hội thoại này diễn ra.
        * *Lưu ý:* Bối cảnh phải hỗ trợ cho mục tiêu hội thoại, không được tạo ra các yếu tố ngoại cảnh gây xao nhãng vô lý (Ví dụ: Không thêm cháy nổ, thảm họa nếu chỉ là cuộc họp văn phòng).

5.  **Checklist (Mục tiêu):**
    * *Nếu có sẵn:* Tinh chỉnh câu từ thành hành động cụ thể (Actionable).
    * *Nếu THIẾU/TRỐNG:* Đề xuất 2 mục tiêu **cần thiết và thực dụng nhất** để giải quyết vấn đề trong kịch bản.
    * Số lượng: Luôn đảm bảo danh sách có từ 2 đến 4 mục.
"""
    user_prompt = f"""

    ## DỮ LIỆU ĐẦU VÀO (THÔ)

1. **Title scenario:** {data.title}
2. **AI - role:** {data.ai_role}
3. **User - role:** {data.user_role}
4. **Extra information:** {data.extra_description if data.extra_description else "TRỐNG"}
5. **Checklist Expectation:** {data.expected_result if data.expected_result else "TRỐNG"}
"""

    response = await llm.generate(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_schema=ScenarioRequest,
    )

    return response


async def upload_scenario_image(image_file: UploadFile, scenario_id: int = None) -> str:
    """
    Upload scenario image to MinIO and return the presigned URL.

    Args:
        image_file: The uploaded image file
        scenario_id: Optional scenario ID for organizing files

    Returns:
        str: Presigned URL to access the image
    """
    # Generate unique filename
    file_ext = (
        image_file.filename.split(".")[-1] if "." in image_file.filename else "png"
    )
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]

    if scenario_id:
        object_name = f"scenarios/{scenario_id}/{timestamp}_{unique_id}.{file_ext}"
    else:
        object_name = f"scenarios/temp/{timestamp}_{unique_id}.{file_ext}"

    # Read file content
    file_content = await image_file.read()

    # Determine content type
    content_type = image_file.content_type or f"image/{file_ext}"

    # Upload to MinIO - returns full path with folder prefix
    full_object_name = minio_client.upload_image(
        file_data=file_content, object_name=object_name, content_type=content_type
    )

    # Get presigned URL using full object name
    image_url = minio_client.get_image_url(full_object_name)

    return image_url


async def create_scenario(
    request: Request,
    auth_id: int,
    image_file: Optional[UploadFile],
    title: str,
    ai_role: str,
    user_role: str,
    extra_description: Optional[str] = None,
    expected_result: Optional[List[str]] = None,
) -> MessageResponse:
    """Create a new scenario with image upload"""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        # Create request object for AI enhancement
        request_data = ScenarioRequest(
            title=title,
            ai_role=ai_role,
            user_role=user_role,
            extra_description=extra_description,
            expected_result=expected_result or [],
        )

        # Enhance with AI
        customed_scenario = await custom_senario(request_data)

        # Handle image upload
        if image_file:
            img_url = await upload_scenario_image(image_file)
        else:
            img_url = (
                "https://upload.dutai.site/scenario-images/scenarios/1728569829771.jpeg"
            )

        # Save to database
        scenario = Scenario(
            user_id=user_id,
            title=customed_scenario.title,
            img_url=img_url,
            ai_role=customed_scenario.ai_role,
            user_role=customed_scenario.user_role,
            extra_description=customed_scenario.extra_description,
            expected_result=customed_scenario.expected_result,
        )
        result = scenario_repository.create_scenario(scenario)

        if result:
            scenario_response = ScenarioResponse.model_validate(result)
            return MessageResponse(
                status_code=200, is_successful=True, data=scenario_response.model_dump()
            )
        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to create scenario"
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def _format_paginated_data(data: list, offset: int, limit: int, user_id: int):
    if not data:
        return {"items": [], "has_more": False, "current_page": offset}

    scenario_ids = [row.id for row in data]
    done_ids = session_repository.get_done_scenario_ids(user_id, scenario_ids)

    scenarios = []
    for row in data:
        s = ScenarioResponse.model_validate(row, from_attributes=True)
        s.is_done = 1 if row.id in done_ids else 0
        scenarios.append(s)

    # Nếu số lượng item bằng đúng limit, khả năng cao vẫn còn trang tiếp theo
    has_more = len(scenarios) == limit

    return {
        "items": [s.model_dump() for s in scenarios],
        "has_more": has_more,
        "current_page": offset,
    }


def get_all_scenarios(auth_id: int, offset: int = 1, limit: int = 10):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = scenario_repository.get_all_scenarios(user_id, skip, limit)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )
        paginated_data = _format_paginated_data(data, offset, limit, user_id)
        data = paginated_data.get("items")
        metadata = {}
        metadata["has_more"] = paginated_data.get("has_more", False)
        metadata["current_page"] = paginated_data.get("current_page", 1)

        return MessageResponse(
            status_code=200, is_successful=True, data=data, metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_user_scenarios(auth_id: int, offset: int = 1, limit: int = 10):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = scenario_repository.get_user_scenarios(user_id, skip, limit)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )
        paginated_data = _format_paginated_data(data, offset, limit, user_id)
        data = paginated_data.get("items")
        metadata = {}
        metadata["has_more"] = paginated_data.get("has_more", False)
        metadata["current_page"] = paginated_data.get("current_page", 1)

        return MessageResponse(
            status_code=200, is_successful=True, data=data, metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_system_scenarios(
    auth_id: int, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = scenario_repository.get_system_scenarios(skip, limit, search)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )

        paginated_data = _format_paginated_data(data, offset, limit, user_id)
        data = paginated_data.get("items")
        metadata = {}
        metadata["has_more"] = paginated_data.get("has_more", False)
        metadata["current_page"] = paginated_data.get("current_page", 1)

        return MessageResponse(
            status_code=200, is_successful=True, data=data, metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_done_scenarios(
    auth_id: int, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    """Get scenarios the user has practiced at least once."""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = scenario_repository.get_done_scenarios(user_id, skip, limit, search)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )
        paginated_data = _format_paginated_data(data, offset, limit, user_id)
        metadata = {
            "has_more": paginated_data.get("has_more", False),
            "current_page": paginated_data.get("current_page", 1),
        }
        return MessageResponse(
            status_code=200, is_successful=True, data=paginated_data.get("items"), metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_notdone_scenarios(
    auth_id: int, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    """Get system scenarios the user has NOT practiced yet."""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = scenario_repository.get_not_practiced_scenarios(user_id, skip, limit, search)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )
        paginated_data = _format_paginated_data(data, offset, limit, user_id)
        metadata = {
            "has_more": paginated_data.get("has_more", False),
            "current_page": paginated_data.get("current_page", 1),
        }
        return MessageResponse(
            status_code=200, is_successful=True, data=paginated_data.get("items"), metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_scenarios_by_type(
    type_id: int, auth_id: int, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        skip = (offset - 1) * limit
        data = scenario_repository.get_scenarios_by_type(type_id, skip, limit, search)
        if not data:
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )
        paginated_data = _format_paginated_data(data, offset, limit, user_id)
        metadata = {
            "has_more": paginated_data.get("has_more", False),
            "current_page": paginated_data.get("current_page", 1),
        }
        return MessageResponse(
            status_code=200, is_successful=True, data=paginated_data.get("items"), metadata=metadata
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_all_scenario_types():
    try:
        types = scenario_repository.get_all_scenario_types()
        if not types:
            return MessageResponse(
                status_code=404,
                is_successful=False,
                data="Not found any scenario types",
            )
        types = [ScenarioTypeResponse.model_validate(t.__dict__) for t in types]
        return MessageResponse(status_code=200, is_successful=True, data=types)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def get_scenario(id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        data = scenario_repository.get_scenario(id)
        if (not data) or (data.user_id not in [0, 1, user_id]):
            return MessageResponse(
                status_code=404, is_successful=False, data="Not found any scenarios"
            )

        scenario = ScenarioResponse.model_validate(data)
        done_ids = session_repository.get_done_scenario_ids(user_id, [data.id])
        scenario.is_done = 1 if data.id in done_ids else 0
        return MessageResponse(
            status_code=200, is_successful=True, data=scenario.model_dump()
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


async def update_scenario(
    id: int,
    auth_id: int,
    image_file: Optional[UploadFile] = None,
    title: Optional[str] = None,
    ai_role: Optional[str] = None,
    user_role: Optional[str] = None,
    extra_description: Optional[str] = None,
    expected_result: Optional[List[str]] = None,
) -> MessageResponse:
    """Update an existing scenario"""
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )

        scenario = scenario_repository.get_scenario(id)
        if (not scenario) or (scenario.user_id != user_id):
            return MessageResponse(
                status_code=404, is_successful=False, data="Scenario not found"
            )

        # Build update data - only include provided fields
        update_data = {}
        if title is not None:
            update_data["title"] = title
        if ai_role is not None:
            update_data["ai_role"] = ai_role
        if user_role is not None:
            update_data["user_role"] = user_role
        if extra_description is not None:
            update_data["extra_description"] = extra_description
        if expected_result is not None:
            update_data["expected_result"] = expected_result

        # Upload new image if provided
        if image_file:
            img_url = await upload_scenario_image(image_file, scenario_id=id)
            update_data["img_url"] = img_url

        if update_data:
            if scenario_repository.update_scenario(id, update_data):
                return MessageResponse(
                    status_code=200, is_successful=True, data="Update successfully"
                )
            return MessageResponse(
                status_code=400, is_successful=False, data="Failed to update scenario"
            )

        return MessageResponse(
            status_code=200, is_successful=True, data="No changes to update"
        )

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


def delete_scenario(id: int, auth_id: int):
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            return MessageResponse(
                status_code=404, is_successful=False, data="User not found"
            )
        scenario = scenario_repository.get_scenario(id)
        if (not scenario) or (scenario.user_id != user_id):
            return MessageResponse(
                status_code=404, is_successful=False, data="Scenario not found"
            )
        if scenario_repository.delete_scenario(id):
            return MessageResponse(
                status_code=200, is_successful=True, data="Delete successfully"
            )
        return MessageResponse(
            status_code=400, is_successful=False, data="Failed to delete scenario"
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
