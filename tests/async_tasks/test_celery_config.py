from pathlib import Path

from services.celery_app import celery_app, result_backend_url


ROOT = Path(__file__).resolve().parents[2]


def test_celery_runtime_configuration():
    assert celery_app.conf.task_track_started is True
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.task_reject_on_worker_lost is True
    assert celery_app.conf.task_soft_time_limit == 300
    assert celery_app.conf.task_time_limit == 600


def test_celery_redis_urls():
    assert celery_app.conf.broker_url.startswith("redis://")
    assert celery_app.conf.result_backend.startswith("redis://")
    assert result_backend_url("redis://redis:6379/0") == "redis://redis:6379/1"
    assert result_backend_url("redis://redis:6379/2") == "redis://redis:6379/2"


def test_compose_has_redis_worker_and_flower():
    compose = (ROOT / "docker-compose.yml").read_text()

    assert "  redis:" in compose
    assert "image: redis:7-alpine" in compose
    assert "- \"127.0.0.1:6379:6379\"" in compose
    assert "noeviction" in compose
    assert "redis_data:" in compose
    assert "  worker:" in compose
    assert "PYTHONPATH: /app" in compose
    assert "  flower:" in compose
    assert "5555:5555" in compose
    assert compose.count("REDIS_URL: ${REDIS_URL:-redis://redis:6379/0}") == 3
    assert "--pool=solo" not in compose
    assert "--broker=redis://redis:6379/0" not in compose


def test_env_example_has_shared_redis_url():
    env_example = (ROOT / ".env.example").read_text()
    assert "REDIS_URL=redis://redis:6379/0" in env_example


def test_required_runtime_dependencies_are_declared():
    requirements = (ROOT / "services/requirements.txt").read_text()
    pyproject = (ROOT / "pyproject.toml").read_text()

    assert "celery" in requirements.lower()
    assert "redis" in requirements.lower()
    assert "flower" in requirements.lower()
    assert "prefect" in requirements.lower()

    assert "celery" in pyproject.lower()
    assert "redis" in pyproject.lower()
    assert "flower" in pyproject.lower()
