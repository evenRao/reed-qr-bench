import asyncio

from aiohttp.test_utils import TestClient, TestServer

from reed_bench.server import SUPERVISOR, create_app


def test_delete_run_requires_host_token_and_clears_latest_status(tmp_path):
    async def scenario():
        app = create_app(root=tmp_path, data_dir=tmp_path / "runs")
        supervisor = app[SUPERVISOR]
        run = {
            "id": "a" * 24,
            "created": "2026-11-27",
            "status": "completed",
            "config": {"source": "image", "suite": "smoke"},
        }
        supervisor.store.save(run)
        supervisor.active = run
        supervisor.live = {"state": "completed"}
        supervisor.series = [{"t": 1}]
        async with TestClient(TestServer(app)) as client:
            path = f"/api/runs/{run['id']}"
            bootstrap = await (await client.get("/api/bootstrap")).json()
            headers = {"X-REED-Bench": bootstrap["token"]}
            denied = await client.delete(path)
            assert denied.status == 403
            assert supervisor.store.get(run["id"]) == run
            denied = await client.delete(path, headers={**headers, "Origin": "https://example.com"})
            assert denied.status == 403
            # A terminal label alone is insufficient while its task still owns evidence.
            supervisor.task = asyncio.get_running_loop().create_future()
            rejected = await client.delete(path, headers=headers)
            assert rejected.status == 400
            supervisor.task.set_result(None)
            deleted = await client.delete(path, headers=headers)
            assert deleted.status == 200
            assert (await deleted.json())["status"] == "deleted"
            assert await (await client.get("/api/runs")).json() == []
            status = await (await client.get("/api/status")).json()
            assert status["run"] is None
            assert status["live"] is None
            assert status["series"] == []
            assert (await client.get(path)).status == 400
            assert (await client.delete(path, headers=headers)).status == 400
            assert not (tmp_path / "runs" / run["id"]).exists()

    asyncio.run(scenario())
