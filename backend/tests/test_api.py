import httpx

from app.main import app


async def test_health_and_profile():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        assert (await client.get("/api/v1/health")).json() == {"status": "ok"}
        assert (await client.get("/api/v1/characters/demo")).json()["name"] == "Oliver"


async def test_untrusted_origin_and_validation_do_not_leak_key():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        denied = await client.post(
            "/api/v1/model-configs", headers={"Origin": "https://evil.example"}, json={}
        )
        assert denied.status_code == 403
        invalid = await client.post("/api/v1/model-configs", json={"api_key": "super-secret"})
        assert invalid.status_code == 422
        assert "super-secret" not in invalid.text
