import os

import httpx
import pytest
from sqlalchemy import select, text

from app.db.models import Caption, CaptionRun, CharacterVersion, ModelConfig
from app.db.session import Session, engine
from app.main import app

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL"),
    reason="Set TEST_DATABASE_URL to an isolated PostgreSQL database, migrated to head",
)


@pytest.fixture
async def client():
    # Never truncate an arbitrary DATABASE_URL. TEST_DATABASE_URL must be explicitly opted in.
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE caption_reviews, captions, caption_runs, character_versions, characters, model_api_configs CASCADE"
            )
        )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client
    await engine.dispose()


async def setup_config(client, provider):
    config, _ = provider
    response = await client.post(
        "/api/v1/model-configs", json={**config, "name": "Integration", "api_key": "test-secret"}
    )
    assert response.status_code == 201, response.text
    saved = response.json()
    assert "test-secret" not in response.text and saved["has_api_key"]
    payload = {"revision": saved["revision"]}
    assert (
        await client.post(f"/api/v1/model-configs/{saved['id']}/activate", json=payload)
    ).status_code == 409
    probe = await client.post(f"/api/v1/model-configs/{saved['id']}/test", json=payload)
    assert probe.json()["status"] == "passed", probe.text
    active = await client.post(f"/api/v1/model-configs/{saved['id']}/activate", json=payload)
    assert active.json()["is_active"], active.text
    return saved


async def test_full_run_persisted_and_role_version_isolated(client, provider, profile):
    config = await setup_config(client, provider)
    payload = {"character": profile.model_dump(), "topic": "Christmas greetings"}
    result = await client.post("/api/v1/caption-runs", json=payload)
    assert result.status_code == 200, result.text
    run = result.json()
    assert len(run["results"]) == 3
    assert run["results"][2]["review"]["status"] == "off_character"
    assert run["results"][2]["review"]["issues"][0]["rule_id"] == "B1"
    assert (await client.get(f"/api/v1/caption-runs/{run['run_id']}")).json() == run
    assert "test-secret" not in result.text
    payload["character"]["name"] = "Oliver II"
    changed = (await client.post("/api/v1/caption-runs", json=payload)).json()
    assert changed["request_snapshot"]["character"]["version"] == 2
    assert (await client.get(f"/api/v1/caption-runs/{run['run_id']}")).json()["request_snapshot"][
        "character"
    ]["name"] == "Oliver"
    async with Session() as session:
        encrypted = await session.scalar(select(ModelConfig.key_ciphertext))
        assert "test-secret" not in encrypted
        assert len((await session.scalars(select(CharacterVersion))).all()) == 2
        assert len((await session.scalars(select(Caption))).all()) == 6
    updated = await client.patch(
        f"/api/v1/model-configs/{config['id']}",
        json={**provider[0], "name": "Changed", "api_key": "", "revision": 1},
    )
    assert updated.json()["test_status"] == "untested"
    assert not updated.json()["is_active"]
    assert (
        await client.post(f"/api/v1/model-configs/{config['id']}/activate", json={"revision": 1})
    ).status_code == 409


async def test_partial_review_failure_and_no_configuration(client, provider, profile):
    payload = {"character": profile.model_dump(), "topic": "Greetings"}
    assert (await client.post("/api/v1/caption-runs", json=payload)).status_code == 409
    await setup_config(client, provider)
    provider[1]["fail_reviews"] = True
    response = await client.post("/api/v1/caption-runs", json=payload)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "partial_failed"
    assert all(r["review"]["status"] == "unknown" for r in response.json()["results"])
    assert len(response.json()["results"]) == 3


async def test_result_transaction_rolls_back(client, provider, profile, monkeypatch):
    await setup_config(client, provider)
    from sqlalchemy import event
    from sqlalchemy.exc import SQLAlchemyError

    def fail_insert(*args):
        raise SQLAlchemyError("simulated storage failure")

    event.listen(Caption, "after_insert", fail_insert)
    try:
        result = await client.post(
            "/api/v1/caption-runs", json={"character": profile.model_dump(), "topic": "Greetings"}
        )
        assert result.status_code == 503
        assert result.json()["run_id"]
    finally:
        event.remove(Caption, "after_insert", fail_insert)
    async with Session() as session:
        assert not (await session.scalars(select(Caption))).all()
        assert (await session.scalar(select(CaptionRun))).status == "running"


async def test_inflight_run_freezes_config_and_switch_has_one_active(
    client, provider, profile, monkeypatch
):
    import asyncio

    from app.services import run_service

    first = await setup_config(client, provider)
    started, resume = asyncio.Event(), asyncio.Event()
    original_execute = run_service.execute

    async def paused_execute(request, gateway):
        started.set()
        await resume.wait()
        return await original_execute(request, gateway)

    monkeypatch.setattr(run_service, "execute", paused_execute)
    pending = asyncio.create_task(
        client.post(
            "/api/v1/caption-runs", json={"character": profile.model_dump(), "topic": "Greetings"}
        )
    )
    await asyncio.wait_for(started.wait(), 5)
    try:
        second = await client.post(
            "/api/v1/model-configs",
            json={
                **provider[0],
                "model_name": "second-model",
                "name": "Second",
                "api_key": "second-secret",
            },
        )
        config = second.json()
        url = f"/api/v1/model-configs/{config['id']}"
        assert (await client.post(url + "/test", json={"revision": 1})).json()["status"] == "passed"
        assert (await client.post(url + "/activate", json={"revision": 1})).json()["is_active"]
        all_configs = (await client.get("/api/v1/model-configs")).json()
        assert sum(item["is_active"] for item in all_configs) == 1
    finally:
        resume.set()
    response = await pending
    assert response.status_code == 200, response.text
    assert response.json()["model_config_snapshot"]["id"] == first["id"]
    assert response.json()["model_config_snapshot"]["model_name"] == "fixture-model"
    assert provider[1]["models"][-2:] == ["fixture-model", "fixture-model"]


async def test_auth_failure_persisted_without_secret_and_without_retry(client, provider, profile):
    await setup_config(client, provider)
    previous_calls = provider[1]["calls"]
    provider[1]["bad_auth"] = True
    response = await client.post(
        "/api/v1/caption-runs", json={"character": profile.model_dump(), "topic": "Greetings"}
    )
    assert response.status_code == 502
    assert provider[1]["calls"] == previous_calls + 1
    assert "test-secret" not in response.text
    assert response.json()["code"] == "MODEL_AUTH_FAILED"
    run = (await client.get(f"/api/v1/caption-runs/{response.json()['run_id']}")).json()
    assert run["status"] == "failed"
    assert not run["results"]
