import pytest
from starlette.testclient import TestClient

from app.db.base import Base
from app.main import create_app
from app.services.providers import (
    ProviderUnavailableError,
    RealAIProvider,
    RealKnowledgeProvider,
    _ensure_import_paths,
)
from tests.conftest import auth_headers


DEFAULT_MIX = {
    "single_choice": 5,
    "true_false": 5,
    "multiple_choice": 2,
    "short_answer": 3,
}


def test_material_parsing_succeeds_when_optional_indexing_fails(tmp_path):
    class FailingIndex:
        def index_material(self, material):
            raise OSError("index is read-only")

    source = tmp_path / "pitch.txt"
    source.write_text("产品定位、目标用户和商业模式", encoding="utf-8")
    provider = object.__new__(RealKnowledgeProvider)
    provider.service = FailingIndex()

    contexts = provider.parse_material(source, "business_plan")

    assert contexts[0]["source_type"] == "business_plan"
    assert "商业模式" in contexts[0]["text"]


def test_real_ai_provider_translates_missing_llm_config(monkeypatch, tmp_path):
    _ensure_import_paths()
    from agents import llm_client

    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(llm_client, "ENV_PATH", tmp_path / "missing.env")
    provider = object.__new__(RealAIProvider)

    with pytest.raises(ProviderUnavailableError, match="缺少大模型配置"):
        provider.generate_question({"session_id": "test", "mode": "job"})


def test_real_interview_missing_llm_config_returns_503(settings, monkeypatch, tmp_path):
    _ensure_import_paths()
    from agents import llm_client

    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(llm_client, "ENV_PATH", tmp_path / "missing.env")
    real_settings = settings.model_copy(update={"provider_mode": "real"})
    application = create_app(settings=real_settings)
    Base.metadata.create_all(application.state.engine)

    with TestClient(application) as client:
        login = client.post(
            "/api/auth/login",
            json={"account": "demo@test.local", "password": "Demo123!"},
        )
        headers = auth_headers(login.json()["access_token"])
        session_id = client.post(
            "/api/training-sessions",
            headers=headers,
            json={"mode": "job"},
        ).json()["session_id"]
        response = client.post(
            "/api/interviews/message",
            headers=headers,
            json={"session_id": session_id},
        )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "ai_provider_unavailable"
    assert "缺少大模型配置" in response.json()["detail"]["message"]


class RecordingQuestionBank:
    def __init__(self, questions):
        self.questions = questions
        self.calls = []

    def search_questions(self, query, **kwargs):
        self.calls.append({"query": query, **kwargs})
        return {"questions": self.questions}


def test_company_exam_search_is_limited_to_company_and_position():
    bank = RecordingQuestionBank(
        [
            {
                "question_id": "alibaba-engineering-1",
                "question_type": "single_choice",
                "content": "示例题目",
                "options": [{"key": "A", "text": "选项 A"}],
                "correct_answer": "A",
                "difficulty": "medium",
            }
        ]
    )
    provider = object.__new__(RealAIProvider)
    provider.knowledge = bank

    selected = provider._search_question_bank(
        {
            "company": "alibaba",
            "position": "engineering",
            "difficulty": "medium",
            "learning_module": "company_exam",
            "learning_module_title": "研发岗",
            "question_mix": {
                "single_choice": 1,
                "multiple_choice": 0,
                "true_false": 0,
                "short_answer": 0,
            },
        }
    )

    assert [item["question_id"] for item in selected] == ["alibaba-engineering-1"]
    assert len(bank.calls) == 2
    assert all(call["company"] == "alibaba" for call in bank.calls)
    assert all(call["position"] == "engineering" for call in bank.calls)


def test_company_exam_does_not_fall_back_to_the_global_bank():
    bank = RecordingQuestionBank([])
    provider = object.__new__(RealAIProvider)
    provider.knowledge = bank

    try:
        provider._search_question_bank(
            {
                "company": "alibaba",
                "position": "algorithm",
                "difficulty": "medium",
                "learning_module": "company_exam",
                "learning_module_title": "算法岗",
                "question_mix": {"single_choice": 1},
            }
        )
    except ValueError as exc:
        assert "算法岗暂无可用题目" in str(exc)
    else:
        raise AssertionError("企业岗位题库为空时不应回退到全局题库")

    assert len(bank.calls) == 2
    assert all(call["company"] == "alibaba" for call in bank.calls)


def test_real_question_shuffle_varies_between_draws():
    questions = [{"question_id": f"q-{index}"} for index in range(10)]
    draws = {
        tuple(item["question_id"] for item in RealAIProvider._shuffled(questions))
        for _ in range(6)
    }
    assert len(draws) > 1


def test_real_mode_connects_c_and_d_providers(settings):
    real_settings = settings.model_copy(update={"provider_mode": "real"})
    application = create_app(settings=real_settings)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as client:
        login = client.post(
            "/api/auth/login",
            json={"account": "demo@test.local", "password": "Demo123!"},
        )
        headers = auth_headers(login.json()["access_token"])
        session_id = client.post(
            "/api/training-sessions",
            headers=headers,
            json={"mode": "technical"},
        ).json()["session_id"]

        upload = client.post(
            "/api/materials/upload",
            headers=headers,
            data={"session_id": session_id, "material_type": "resume"},
            files={"file": ("resume.txt", "后端开发，熟悉 Redis 和 Java。", "text/plain")},
        )
        assert upload.status_code == 201
        assert upload.json()["parse_status"] == "parsed"

        exam = client.post(
            "/api/exams/generate",
            headers=headers,
            json={"session_id": session_id, "position": "Java 后端工程师", "question_count": 1},
        )
        assert exam.status_code == 200
        serialized = str(exam.json()).lower()
        assert "correct_answer" not in serialized
        assert "explanation" not in serialized


def test_real_mode_generates_unique_questions_with_difficulty_fallback(settings):
    real_settings = settings.model_copy(update={"provider_mode": "real"})
    application = create_app(settings=real_settings)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as client:
        login = client.post(
            "/api/auth/login",
            json={"account": "demo@test.local", "password": "Demo123!"},
        )
        headers = auth_headers(login.json()["access_token"])
        session_id = client.post(
            "/api/training-sessions",
            headers=headers,
            json={
                "mode": "technical",
                "position": "Java 后端工程师",
                "learning_module": "java_backend",
                "learning_module_title": "Java 后端",
                "question_mix": DEFAULT_MIX,
            },
        ).json()["session_id"]

        response = client.post(
            "/api/exams/generate",
            headers=headers,
            json={
                "session_id": session_id,
                "position": "Java 后端工程师",
                "difficulty": "medium",
                "learning_module": "java_backend",
                "learning_module_title": "Java 后端",
                "question_mix": DEFAULT_MIX,
            },
        )

        assert response.status_code == 200
        questions = response.json()["questions"]
        assert len(questions) == sum(DEFAULT_MIX.values())
        assert len({item["question_id"] for item in questions}) == len(questions)
        assert len({item["content"] for item in questions}) == len(questions)
        assert [item["question_type"] for item in questions] == (
            ["single_choice"] * 5
            + ["multiple_choice"] * 2
            + ["true_false"] * 5
            + ["short_answer"] * 3
        )
        assert {
            question_type: sum(item["question_type"] == question_type for item in questions)
            for question_type in DEFAULT_MIX
        } == DEFAULT_MIX
