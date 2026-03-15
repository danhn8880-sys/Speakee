import json
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from api.schema.api_response_schema import MessageResponse
from api.service import scenario_service

router = APIRouter(tags=["Scenario"])


@router.post("", response_model=MessageResponse)
async def create_scenario(
    request: Request,
    image: Optional[UploadFile] = File(None),
    title: str = Form(...),
    ai_role: str = Form(...),
    user_role: str = Form(...),
    extra_description: Optional[str] = Form(None),
    expected_result: Optional[List[str]] = Form(None),  # JSON string of list
):
    """
    Create a new scenario with image upload.

    - **image**: Image file for the scenario cover
    - **title**: Scenario title
    - **ai_role**: AI character role
    - **user_role**: User character role
    - **extra_description**: Additional context/description
    - **expected_result**: JSON string of expected outcomes list, e.g. '["Goal 1", "Goal 2"]'
    """

    return await scenario_service.create_scenario(
        request=request,
        auth_id=request.state.auth_id,
        image_file=image,
        title=title,
        ai_role=ai_role,
        user_role=user_role,
        extra_description=extra_description,
        expected_result=expected_result,
    )


# get user
@router.get("/byuser", response_model=MessageResponse)
def get_user_scenarios(request: Request, offset: int = 1, limit: int = 10):
    return scenario_service.get_user_scenarios(request.state.auth_id, offset, limit)


@router.get("/bysystem", response_model=MessageResponse)
def get_system_scenarios(
    request: Request, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    return scenario_service.get_system_scenarios(auth_id=request.state.auth_id, offset=offset, limit=limit, search=search)


@router.get("/byall", response_model=MessageResponse)
def get_all_scenarios(request: Request, offset: int = 1, limit: int = 10):
    return scenario_service.get_all_scenarios(request.state.auth_id, offset, limit)


@router.get("/types", response_model=MessageResponse)
def get_all_types():
    return scenario_service.get_all_scenario_types()


@router.get("/done", response_model=MessageResponse)
def get_done_scenarios(
    request: Request, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    """Get scenarios that the user has practiced at least once."""
    return scenario_service.get_done_scenarios(auth_id=request.state.auth_id, offset=offset, limit=limit, search=search)


@router.get("/notdone", response_model=MessageResponse)
def get_notdone_scenarios(
    request: Request, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    """Get system scenarios that the user has NOT practiced yet."""
    return scenario_service.get_notdone_scenarios(auth_id=request.state.auth_id, offset=offset, limit=limit, search=search)


@router.get("/{id}", response_model=MessageResponse)
def get_scenario(id: int, request: Request):
    return scenario_service.get_scenario(id, request.state.auth_id)


@router.get("/bytype/{type_id}", response_model=MessageResponse)
def get_scenarios_by_type(
    type_id: int, request: Request, offset: int = 1, limit: int = 10, search: Optional[str] = None
):
    return scenario_service.get_scenarios_by_type(type_id=type_id, auth_id=request.state.auth_id, offset=offset, limit=limit, search=search)


@router.put("/{id}", response_model=MessageResponse)
async def update_scenario(
    id: int,
    request: Request,
    image: Optional[UploadFile] = File(None),
    title: Optional[str] = Form(None),
    ai_role: Optional[str] = Form(None),
    user_role: Optional[str] = Form(None),
    extra_description: Optional[str] = Form(None),
    expected_result: Optional[str] = Form(None),
):
    """
    Update an existing scenario. Only provided fields will be updated.
    """
    # Parse expected_result from JSON string if provided
    parsed_expected_result = None
    if expected_result:
        try:
            parsed_expected_result = json.loads(expected_result)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=400, detail="expected_result must be a valid JSON array"
            )

    return await scenario_service.update_scenario(
        id=id,
        auth_id=request.state.auth_id,
        image_file=image,
        title=title,
        ai_role=ai_role,
        user_role=user_role,
        extra_description=extra_description,
        expected_result=parsed_expected_result,
    )


@router.delete("/{id}", response_model=MessageResponse)
def delete_scenario(id: int, request: Request):
    return scenario_service.delete_scenario(id, request.state.auth_id)
