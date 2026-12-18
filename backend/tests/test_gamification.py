from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.ai.service import AiService
from app.config import Settings
from app.content.seed import seed_all
from app.context import AppContext
from app.core.auth import AuthUser, DevTokenVerifier
from app.modules.gamification import service as gam
from app.modules.users.service import ensure_user
from app.store.memory import MemoryStore
from tests.conftest import answers_for_exercises, answers_for_lesson, auth_headers, enroll


def test_level_formula_and_xp_configuration():
    assert gam.xp_to_reach_level(1) == 0
    assert gam.xp_to_reach_level(2) == 100
    assert gam.xp_to_reach_level(3) == 300
    assert gam.xp_to_reach_level(4) == 600
    assert gam.level_from_xp(0) == 1
    assert gam.level_from_xp(99) == 1
    assert gam.level_from_xp(100) == 2
    assert gam.level_from_xp(299) == 2
    assert gam.level_from_xp(300) == 3
    info = gam.level_info(150)
    assert info["level"] == 2
    assert info["xpInLevel"] == 50
    assert info["xpForNextLevel"] == 150
    assert info["progressPercent"] == 25

    settings = Settings(_env_file=None, app_env="test", ai_provider="stub")
    assert settings.xp_exercise == 10
    assert settings.xp_lesson == 30
    assert settings.xp_review == 15
    assert settings.xp_daily_goal == 50
    assert settings.xp_weekly_challenge == 100
    assert settings.xp_conversation == 40
    assert settings.xp_reading == 20
    assert settings.xp_listening == 20
    assert settings.xp_writing == 20
    assert settings.default_daily_goal == 50


class MutableClock:
    def __init__(self, current: datetime) -> None:
        self.current = current

    def __call__(self) -> datetime:
        return self.current

    def advance(self, **kwargs) -> None:
        self.current = self.current + timedelta(**kwargs)


async def _build_ctx(clock: MutableClock) -> AppContext:
    settings = Settings(
        _env_file=None,
        app_env="test",
        data_backend="memory",
        auth_mode="dev",
        ai_provider="stub",
        timezone="UTC",
        log_level="ERROR",
    )
    store = MemoryStore()
    await seed_all(store)
    ai = AiService.build(settings, store)
    return AppContext(
        settings=settings,
        store=store,
        auth=DevTokenVerifier(),
        ai=ai,
        clock=clock,
    )


@pytest.mark.asyncio
async def test_record_activity_xp_bonuses_challenges_and_achievements():
    clock = MutableClock(datetime(2026, 12, 17, 12, 0, tzinfo=UTC))
    ctx = await _build_ctx(clock)
    user = await ensure_user(ctx, AuthUser(uid="g-1", email="g1@test.dev", name="Gamificado"))
    assert user["totalXP"] == 0

    first = await gam.record_activity(ctx, user, base_xp=300, language_id="en")
    # 300 base + 50 meta diária + 100 desafio semanal de XP
    assert first["baseXP"] == 300
    assert first["xpEarned"] == 450
    assert first["totalXP"] == 450
    assert first["level"] == 3
    assert first["leveledUp"] is True
    assert first["dailyGoalCompleted"] is True
    assert first["challengesCompleted"] == ["weekly-xp"]
    assert first["streak"] == 1

    stored = await ctx.store.get("users", "g-1")
    assert stored["weeklyXP"] == 450
    assert stored["monthlyXP"] == 450
    assert stored["dailyXP"] == 450
    challenges = {c["id"]: c for c in gam.weekly_challenges_progress(stored, ctx.current_week())}
    assert challenges["weekly-xp"]["completed"] is True
    assert challenges["weekly-xp"]["awarded"] is True
    assert challenges["weekly-xp"]["current"] == 300

    # Mesmo dia: bônus não repetem; 50 XP levam a 500 e desbloqueiam conquista de 500 XP
    second = await gam.record_activity(ctx, user, base_xp=50, language_id="en")
    assert second["dailyGoalCompleted"] is False
    assert second["challengesCompleted"] == []
    assert second["xpEarned"] == 80  # 50 + 30 da conquista xp-500
    assert second["totalXP"] == 530
    achievement_ids = {item["id"] for item in second["newAchievements"]}
    assert achievement_ids == {"xp-500"}
    assert second["level"] == 3
    assert second["leveledUp"] is False

    stored = await ctx.store.get("users", "g-1")
    assert stored["weeklyAwards"] == {"weekly-xp": ctx.current_week()}
    assert stored["totalXP"] == 530
    assert stored["longestStreak"] == 1

    unlocked = await gam.list_achievements(ctx, stored)
    assert next(a for a in unlocked if a["id"] == "xp-500")["unlocked"] is True
    assert next(a for a in unlocked if a["id"] == "first-lesson")["unlocked"] is False
    leaderboard = await ctx.store.get("leaderboard", "g-1")
    assert leaderboard["totalXP"] == 530
    assert leaderboard["weeklyXP"] == 530
    assert leaderboard["languageId"] == "en"


@pytest.mark.asyncio
async def test_streak_daily_reset_gap_and_week_complete():
    clock = MutableClock(datetime(2026, 12, 14, 12, 0, tzinfo=UTC))  # segunda-feira
    ctx = await _build_ctx(clock)
    user = await ensure_user(ctx, AuthUser(uid="streak", email="s@test.dev", name="Constante"))

    day_results = []
    for offset in range(7):
        clock.current = datetime(2026, 12, 14 + offset, 12, 0, tzinfo=UTC)
        result = await gam.record_activity(ctx, user, base_xp=0, language_id="en")
        day_results.append(result)
        assert result["streak"] == offset + 1

    assert day_results[2]["newAchievements"] and any(
        a["id"] == "streak-3" for a in day_results[2]["newAchievements"]
    )
    last_ids = {a["id"] for a in day_results[6]["newAchievements"]}
    assert {"streak-7", "week-complete"} <= last_ids
    assert day_results[-1]["dailyGoalCompleted"] is True  # bônus diário entra após conquistas
    stored = await ctx.store.get("users", "streak")
    assert stored["currentStreak"] == 7
    assert stored["longestStreak"] == 7
    assert len(stored["counters"]["activeDays"]) == 7
    achievements = {a["id"]: a for a in await gam.list_achievements(ctx, stored)}
    assert achievements["week-complete"]["unlocked"] is True
    assert achievements["week-complete"]["current"] == 7
    assert achievements["streak-7"]["unlocked"] is True

    # Novo dia mantém a sequência
    clock.current = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
    next_day = await gam.record_activity(ctx, user, base_xp=0)
    assert next_day["streak"] == 8
    assert user["counters"]["activeDays"] == ["2026-12-21"]

    # Pular um dia reinicia a sequência, mas mantém o recorde
    clock.current = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)
    broken = await gam.record_activity(ctx, user, base_xp=0)
    assert broken["streak"] == 1
    assert user["longestStreak"] == 8

    # Mesmo dia não incrementa duas vezes
    same_day = await gam.record_activity(ctx, user, base_xp=0)
    assert same_day["streak"] == 1


def test_ranking_endpoint_filters_period_language_level_and_privacy(client):
    a = auth_headers("rank-a", "Ana")
    b = auth_headers("rank-b", "Bruno")
    c = auth_headers("rank-c", "Carla")
    d = auth_headers("rank-d", "Diego")

    enroll(client, a, "en", "A1")
    enroll(client, b, "en", "A1")
    enroll(client, c, "es", "A2")
    enroll(client, d, "en", "A1")

    # A: lição completa = 4*10 + 30 + 50 (meta) + 20 (conquista) = 140
    start_a = client.post("/api/lessons/en-a1-introductions/start", headers=a).json()
    res_a = client.post(
        f"/api/sessions/{start_a['sessionId']}/submit",
        headers=a,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    ).json()
    assert res_a["xp"]["totalXP"] == 140

    # B: prática com 2 acertos = 20 XP (sem meta diária)
    practice_b = client.post(
        "/api/practice/generate", headers=b, json={"topic": "Simple Past", "count": 2, "level": "A2"}
    ).json()
    res_b = client.post(
        f"/api/sessions/{practice_b['sessionId']}/submit",
        headers=b,
        json={"answers": answers_for_exercises(practice_b["exercises"], correct=True)},
    ).json()
    assert res_b["xp"]["totalXP"] == 20

    # C: lição em espanhol (3 exercícios) = 30 + 30 + 50 + 20 = 130
    start_c = client.post("/api/lessons/es-a1-greetings/start", headers=c).json()
    res_c = client.post(
        f"/api/sessions/{start_c['sessionId']}/submit",
        headers=c,
        json={"answers": answers_for_lesson("es-a1-greetings", correct=True)},
    ).json()
    assert res_c["xp"]["totalXP"] == 130

    ranking = client.get("/api/ranking", headers=b)
    assert ranking.status_code == 200
    data = ranking.json()
    assert data["period"] == "total"
    assert data["totalParticipants"] == 3
    assert [entry["userId"] for entry in data["entries"]] == ["rank-a", "rank-c", "rank-b"]
    assert [entry["rank"] for entry in data["entries"]] == [1, 2, 3]
    assert data["currentUserRank"] == 3
    assert data["entries"][0]["score"] == 140
    assert data["entries"][0]["name"] == "Ana"
    assert data["entries"][0]["isCurrentUser"] is False
    assert data["entries"][2]["isCurrentUser"] is True
    allowed_keys = {"rank", "userId", "name", "languageId", "level", "score", "totalXP", "isCurrentUser"}
    assert all(set(entry.keys()) == allowed_keys for entry in data["entries"])
    assert "email" not in ranking.text and "@test.dev" not in ranking.text

    weekly = client.get("/api/ranking?period=weekly", headers=a).json()
    assert weekly["period"] == "weekly"
    assert [entry["userId"] for entry in weekly["entries"]] == ["rank-a", "rank-c", "rank-b"]
    monthly = client.get("/api/ranking?period=monthly", headers=a).json()
    assert [entry["score"] for entry in monthly["entries"]] == [140, 130, 20]

    by_language = client.get("/api/ranking?languageId=en", headers=b).json()
    assert [entry["userId"] for entry in by_language["entries"]] == ["rank-a", "rank-b"]
    assert by_language["currentUserRank"] == 2

    by_level = client.get("/api/ranking?level=A2", headers=b).json()
    assert [entry["userId"] for entry in by_level["entries"]] == ["rank-c"]
    assert by_level["currentUserRank"] is None

    by_other_language = client.get("/api/ranking?languageId=fr", headers=b).json()
    assert by_other_language["entries"] == []
    assert by_other_language["totalParticipants"] == 0

    # Usuário sem XP não aparece no ranking
    assert client.get("/api/ranking", headers=d).json()["currentUserRank"] is None

    invalid_period = client.get("/api/ranking?period=diario", headers=a)
    assert invalid_period.status_code == 422


def test_gamification_summary_and_achievements_endpoints(client, headers):
    enroll(client, headers, "en", "A1")
    summary = client.get("/api/gamification/summary", headers=headers)
    assert summary.status_code == 200
    data = summary.json()
    assert data["user"]["totalXP"] == 0
    assert len(data["weeklyChallenges"]) == 4
    assert all(c["target"] > 0 and c["progressPercent"] == 0 for c in data["weeklyChallenges"])
    assert len(data["achievements"]) == 11
    assert all(a["unlocked"] is False for a in data["achievements"])
    achievement_ids = {a["id"] for a in data["achievements"]}
    assert {
        "first-lesson",
        "words-100",
        "streak-7",
        "first-ai-chat",
        "week-complete",
        "exercises-100",
    } <= achievement_ids
    assert all("condition" in a and a["xpReward"] > 0 for a in data["achievements"])

    start = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    client.post(
        f"/api/sessions/{start['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    )
    summary = client.get("/api/gamification/summary", headers=headers).json()
    unlocked = {a["id"]: a for a in summary["achievements"] if a["unlocked"]}
    assert "first-lesson" in unlocked
    assert unlocked["first-lesson"]["unlockedAt"] is not None
    lessons_challenge = next(c for c in summary["weeklyChallenges"] if c["id"] == "weekly-lessons")
    assert lessons_challenge["current"] == 1
    assert lessons_challenge["target"] == 3
    assert lessons_challenge["completed"] is False

    achievements = client.get("/api/gamification/achievements", headers=headers).json()
    assert len(achievements["achievements"]) == 11
