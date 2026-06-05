from fastapi.testclient import TestClient

import app.main as main


client = TestClient(main.app)


def reset_chat_state():
    main.chat_state["messages"] = []
    main.chat_state["dialog_state"] = "primary"
    main.chat_state["pending_action"] = None
    main.chat_state["requires_confirmation"] = False


def test_ping():
    response = client.get("/ping")

    assert response.status_code == 200
    assert response.json() == {"message": "pong"}


def test_search_flights():
    response = client.get(
        "/search/flights",
        params={
            "from_city": "上海",
            "to_city": "北京",
            "date": "2026-05-22",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["flights"]) == 2
    assert data["flights"][0]["flight_number"] == "CA1234"


def test_search_hotels():
    response = client.get("/search/hotels", params={"city": "北京"})

    assert response.status_code == 200
    data = response.json()
    assert len(data["hotels"]) == 2
    assert data["hotels"][0]["name"] == "北京中心酒店"


def test_chat_uses_agent_result(monkeypatch):
    reset_chat_state()

    def fake_run_agent(message: str, provider: str):
        return "高德地图返回的景点结果", "amap", ["高德地图 Web服务 API"]

    monkeypatch.setattr(main, "run_agent", fake_run_agent)

    response = client.post(
        "/chat",
        json={
            "message": "北京有哪些景点",
            "provider": "deepseek",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["reply"] == "高德地图返回的景点结果"
    assert data["intent"] == "amap"
    assert data["module"] == "高德地图工具"
    assert data["sources"] == ["高德地图 Web服务 API"]


def test_sensitive_action_confirmation_flow():
    reset_chat_state()

    first_response = client.post(
        "/chat",
        json={
            "message": "我想预订北京中心酒店",
            "provider": "deepseek",
        },
    )

    assert first_response.status_code == 200
    first_data = first_response.json()
    assert first_data["intent"] == "confirmation"
    assert first_data["module"] == "敏感操作确认"
    assert main.chat_state["requires_confirmation"] is True

    second_response = client.post(
        "/chat",
        json={
            "message": "确认",
            "provider": "deepseek",
        },
    )

    assert second_response.status_code == 200
    second_data = second_response.json()
    assert second_data["intent"] == "confirmation"
    assert "已为你完成预定" in second_data["reply"]
    assert main.chat_state["requires_confirmation"] is False
