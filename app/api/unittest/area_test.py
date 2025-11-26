# test_area_services.py


from app.pydantic.area.areaPydantic import AreaCreate, AreaUpdate

# from app.pydantic.area.areaPydantic import AreaCreate, AreaUpdate


def mock_create_area_service(data: AreaCreate, modified_by: str):
    return {
        "message": "Area created successfully",
        "data": {
            "id": 1,
            "area_name": data.area_name,
            "kd_wilayah": data.kd_wilayah,
            "kd_areas": data.kd_areas,
        },
    }


def mock_get_all_area_service():
    return {
        "message": "Area retrieved successfully",
        "data": [
            {"id": 1, "area_name": "Area Test", "kd_wilayah": 1, "kd_areas": "A1"}
        ],
    }


def mock_get_area_by_id_service(area_id: int):
    if area_id == 1:
        return {
            "message": "Area retrieved successfully",
            "data": {
                "id": 1,
                "area_name": "Area Test",
                "kd_wilayah": 1,
                "kd_areas": "A1",
            },
        }
    return {"message": "Data not found", "data": None}


def mock_update_area_service(area_id: int, data: AreaUpdate, modified_by: str):
    if area_id == 1:
        return {
            "message": "Area updated successfully",
            "data": {
                "id": 1,
                "area_name": data.area_name,
                "kd_wilayah": data.kd_wilayah,
                "kd_areas": data.kd_areas,
            },
        }
    return {"message": "Data not found", "data": None}


def mock_delete_area_service(area_id: int, modified_by: str):
    if area_id == 1:
        return {
            "message": "Area soft deleted successfully",
            "data": {"id": 1, "deleted": True},
        }
    return {"message": "Data not found", "data": None}


# -------------------------
# Sync tests (pakai data dummy)
# -------------------------
def test_create_area():
    data = AreaCreate(area_name="Area Test", kd_wilayah=1, kd_areas="A1")
    result = mock_create_area_service(data, "test_user")
    assert result["message"] == "Area created successfully"
    assert result["data"]["area_name"] == "Area Test"


def test_get_all_areas():
    result = mock_get_all_area_service()
    assert isinstance(result["data"], list)
    assert result["data"][0]["area_name"] == "Area Test"


def test_get_area_by_id_success():
    result = mock_get_area_by_id_service(1)
    assert result["data"]["id"] == 1


def test_get_area_by_id_not_found():
    result = mock_get_area_by_id_service(999)
    assert result["data"] is None


def test_update_area_success():
    data = AreaUpdate(area_name="Area Updated", kd_wilayah=1, kd_areas="A2")
    result = mock_update_area_service(1, data, "test_user")
    assert result["data"]["area_name"] == "Area Updated"


def test_update_area_not_found():
    data = AreaUpdate(area_name="Area Updated", kd_wilayah=1, kd_areas="A2")
    result = mock_update_area_service(999, data, "test_user")
    assert result["data"] is None


def test_delete_area_success():
    result = mock_delete_area_service(1, "test_user")
    assert result["data"]["deleted"] is True


def test_delete_area_not_found():
    result = mock_delete_area_service(999, "test_user")
    assert result["data"] is None
