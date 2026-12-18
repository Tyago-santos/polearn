from __future__ import annotations

from typing import Any

from app.config import Settings
from app.content.achievements import ACHIEVEMENTS, WEEKLY_CHALLENGES
from app.context import AppContext
from app.core.ids import pair_id
from app.core.time import is_yesterday

STREAK_ACHIEVEMENTS = ("streak-3", "streak-7")
XP_ACHIEVEMENT = "xp-500"


def xp_to_reach_level(level: int) -> int:
    """XP total necessário para alcançar um nível (nível 1 = 0 XP, nível 2 = 100 XP...)."""
    if level <= 1:
        return 0
    return 100 * (level - 1) * level // 2


def level_from_xp(total_xp: int) -> int:
    level = 1
    while total_xp >= xp_to_reach_level(level + 1):
        level += 1
    return level


def level_info(total_xp: int) -> dict[str, Any]:
    level = level_from_xp(total_xp)
    current_floor = xp_to_reach_level(level)
    next_floor = xp_to_reach_level(level + 1)
    span = max(1, next_floor - current_floor)
    in_level = max(0, total_xp - current_floor)
    return {
        "level": level,
        "currentXP": total_xp,
        "levelFloorXP": current_floor,
        "nextLevelXP": next_floor,
        "xpInLevel": in_level,
        "xpForNextLevel": next_floor - total_xp,
        "progressPercent": min(100, round(in_level / span * 100)),
    }


def empty_counters(week: str) -> dict[str, Any]:
    return {
        "weekKey": week,
        "xp": 0,
        "flashcards": 0,
        "lessons": 0,
        "conversations": 0,
        "activeDays": [],
    }


def _achievement_metric(
    condition_type: str, user: dict[str, Any], week: str, words_count: int
) -> int:
    if condition_type == "lessons_completed":
        return int(user.get("lessonsCompleted", 0))
    if condition_type == "ai_chats":
        return int(user.get("aiChatsCount", 0))
    if condition_type == "conversations_completed":
        return int(user.get("conversationsCompleted", 0))
    if condition_type == "words_learned":
        return words_count
    if condition_type == "streak":
        return int(user.get("currentStreak", 0))
    if condition_type == "flashcards_reviewed":
        return int(user.get("flashcardsReviewed", 0))
    if condition_type == "exercises_answered":
        return int(user.get("exercisesAnswered", 0))
    if condition_type == "weekly_active_days":
        counters = user.get("counters") or {}
        if counters.get("weekKey") != week:
            return 0
        return len(counters.get("activeDays") or [])
    if condition_type == "total_xp":
        return int(user.get("totalXP", 0))
    return 0


async def _words_count(ctx: AppContext, user_id: str) -> int:
    docs = await ctx.store.query("userVocabulary", where=[("userId", "==", user_id)])
    return len(docs)


def _sync_leaderboard_doc(ctx: AppContext, user: dict[str, Any]) -> dict[str, Any]:
    week = ctx.current_week()
    month = ctx.current_month()
    return {
        "userId": user["id"],
        "name": user.get("name") or "Estudante",
        "languageId": user.get("activeLanguageId"),
        "level": user.get("currentLevel"),
        "totalXP": int(user.get("totalXP", 0)),
        "weeklyXP": int(user.get("weeklyXP", 0)) if user.get("weekKey") == week else 0,
        "monthlyXP": int(user.get("monthlyXP", 0)) if user.get("monthKey") == month else 0,
        "weekKey": week,
        "monthKey": month,
        "updatedAt": ctx.now_iso(),
    }


async def sync_leaderboard(ctx: AppContext, user: dict[str, Any]) -> None:
    await ctx.store.set("leaderboard", user["id"], _sync_leaderboard_doc(ctx, user))


async def record_activity(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    base_xp: int = 0,
    counters: dict[str, int] | None = None,
    language_id: str | None = None,
) -> dict[str, Any]:
    """Registra atividade de estudo, XP, sequência, metas, desafios e conquistas.

    Toda a pontuação é calculada no servidor. A função atualiza `user` no local e persiste.
    """
    settings: Settings = ctx.settings
    today = ctx.today()
    week = ctx.current_week()
    month = ctx.current_month()
    counters = counters or {}
    previous_total = int(user.get("totalXP", 0))
    previous_level = level_from_xp(previous_total)

    # ---------------------------------------------------------------- streak
    last_day = user.get("lastActivityDate")
    if last_day == today:
        streak = int(user.get("currentStreak", 0)) or 1
    elif is_yesterday(last_day, today):
        streak = int(user.get("currentStreak", 0)) + 1
    else:
        streak = 1
    user["currentStreak"] = streak
    user["longestStreak"] = max(int(user.get("longestStreak", 0)), streak)
    user["lastActivityDate"] = today

    # ------------------------------------------------------------- períodos
    if user.get("weekKey") != week:
        user["weekKey"] = week
        user["weeklyXP"] = 0
        user["counters"] = empty_counters(week)
        user["weeklyAwards"] = {}
    week_counters: dict[str, Any] = user.get("counters") or empty_counters(week)
    if week_counters.get("weekKey") != week:
        week_counters = empty_counters(week)
    week_counters.setdefault("activeDays", [])
    if today not in week_counters["activeDays"]:
        week_counters["activeDays"].append(today)
    week_counters["activeDays"] = sorted(set(week_counters["activeDays"]))[-7:]

    if user.get("monthKey") != month:
        user["monthKey"] = month
        user["monthlyXP"] = 0
    if user.get("dailyXPDate") != today:
        user["dailyXPDate"] = today
        user["dailyXP"] = 0

    # --------------------------------------------------- contadores de atividade
    for key in ("flashcards", "lessons", "conversations"):
        increment = int(counters.get(key, 0))
        if increment:
            week_counters[key] = int(week_counters.get(key, 0)) + increment
    lifetime_map = {
        "lessons": "lessonsCompleted",
        "conversations": "conversationsCompleted",
        "flashcards": "flashcardsReviewed",
        "exercises": "exercisesAnswered",
        "aiChats": "aiChatsCount",
    }
    for counter_key, user_field in lifetime_map.items():
        increment = int(counters.get(counter_key, 0))
        if increment:
            user[user_field] = int(user.get(user_field, 0)) + increment
    user["counters"] = week_counters
    user["weeklyAwards"] = user.get("weeklyAwards") or {}

    # -------------------------------------------------------------- XP base
    awarded = max(0, int(base_xp))
    if awarded:
        user["totalXP"] = previous_total + awarded
        user["weeklyXP"] = int(user.get("weeklyXP", 0)) + awarded
        user["monthlyXP"] = int(user.get("monthlyXP", 0)) + awarded
        user["dailyXP"] = int(user.get("dailyXP", 0)) + awarded
        week_counters["xp"] = int(week_counters.get("xp", 0)) + awarded

    def _add_bonus(amount: int) -> None:
        nonlocal awarded
        if amount <= 0:
            return
        awarded += amount
        user["totalXP"] = int(user.get("totalXP", 0)) + amount
        user["weeklyXP"] = int(user.get("weeklyXP", 0)) + amount
        user["monthlyXP"] = int(user.get("monthlyXP", 0)) + amount
        user["dailyXP"] = int(user.get("dailyXP", 0)) + amount

    # ------------------------------------------------------- meta diária
    daily_goal = int(user.get("dailyGoalXP", settings.default_daily_goal))
    daily_goal_completed = False
    if (
        int(user.get("dailyXP", 0)) >= daily_goal
        and user.get("dailyGoalAwardedDate") != today
    ):
        user["dailyGoalAwardedDate"] = today
        _add_bonus(settings.xp_daily_goal)
        daily_goal_completed = True

    # ---------------------------------------------------- desafios semanais
    completed_challenges: list[str] = []
    total_before_challenges = int(user.get("totalXP", 0))
    for challenge in WEEKLY_CHALLENGES:
        metric = challenge["metric"]
        current = int(week_counters.get(metric, 0))
        already = user["weeklyAwards"].get(challenge["id"]) == week
        if current >= challenge["target"] and not already:
            user["weeklyAwards"][challenge["id"]] = week
            completed_challenges.append(challenge["id"])
    if completed_challenges:
        _add_bonus(settings.xp_weekly_challenge * len(completed_challenges))

    # --------------------------------------------------------- conquistas
    words_count = await _words_count(ctx, user["id"])
    unlocked_docs = await ctx.store.query(
        "userAchievements", where=[("userId", "==", user["id"])]
    )
    unlocked_ids = {doc["achievementId"] for doc in unlocked_docs}
    new_achievements: list[dict[str, Any]] = []
    achievement_bonus = 0
    for achievement in ACHIEVEMENTS:
        if achievement["id"] in unlocked_ids:
            continue
        condition = achievement["condition"]
        metric_value = _achievement_metric(condition["type"], user, week, words_count)
        if metric_value >= int(condition["target"]):
            await ctx.store.set(
                "userAchievements",
                pair_id(user["id"], achievement["id"]),
                {
                    "userId": user["id"],
                    "achievementId": achievement["id"],
                    "unlockedAt": ctx.now_iso(),
                },
            )
            achievement_bonus += int(achievement.get("xpReward", 0))
            new_achievements.append(
                {
                    "id": achievement["id"],
                    "title": achievement["title"],
                    "description": achievement["description"],
                    "icon": achievement["icon"],
                    "xpReward": achievement["xpReward"],
                }
            )
    if achievement_bonus:
        _add_bonus(achievement_bonus)

    # Reavalia a meta diária após bônus de desafios/conquistas
    if (
        int(user.get("dailyXP", 0)) >= daily_goal
        and user.get("dailyGoalAwardedDate") != today
    ):
        user["dailyGoalAwardedDate"] = today
        _add_bonus(settings.xp_daily_goal)
        daily_goal_completed = True

    # Se não houve XP, garante consistência dos totais
    user.setdefault("totalXP", 0)
    if not awarded and int(user.get("totalXP", 0)) == 0:
        user["totalXP"] = 0
    user["updatedAt"] = ctx.now_iso()
    if language_id:
        user["activeLanguageId"] = user.get("activeLanguageId") or language_id

    await ctx.store.set("users", user["id"], {k: v for k, v in user.items() if k != "id"})
    await sync_leaderboard(ctx, user)

    total_after = int(user.get("totalXP", 0))
    new_level = level_from_xp(total_after)
    return {
        "xpEarned": awarded,
        "baseXP": max(0, int(base_xp)),
        "bonusXP": awarded - max(0, int(base_xp)),
        "totalXP": total_after,
        "level": new_level,
        "leveledUp": new_level > previous_level,
        "streak": streak,
        "dailyGoalCompleted": daily_goal_completed,
        "challengesCompleted": completed_challenges,
        "newAchievements": new_achievements,
        "totalBeforeBonuses": total_before_challenges,
    }


def weekly_challenges_progress(user: dict[str, Any], week: str) -> list[dict[str, Any]]:
    counters = user.get("counters") or {}
    current_counters = counters if counters.get("weekKey") == week else empty_counters(week)
    awards = user.get("weeklyAwards") or {}
    result: list[dict[str, Any]] = []
    for challenge in WEEKLY_CHALLENGES:
        metric = challenge["metric"]
        current = int(current_counters.get(metric, 0))
        target = int(challenge["target"])
        result.append(
            {
                "id": challenge["id"],
                "title": challenge["title"],
                "description": challenge["description"],
                "icon": challenge["icon"],
                "metric": metric,
                "current": min(current, target),
                "target": target,
                "progressPercent": min(100, round(current / target * 100)),
                "completed": current >= target,
                "awarded": awards.get(challenge["id"]) == week,
            }
        )
    return result


async def list_achievements(ctx: AppContext, user: dict[str, Any]) -> list[dict[str, Any]]:
    docs = await ctx.store.query("userAchievements", where=[("userId", "==", user["id"])])
    unlocked = {doc["achievementId"]: doc.get("unlockedAt") for doc in docs}
    week = ctx.current_week()
    words_count = await _words_count(ctx, user["id"])
    result: list[dict[str, Any]] = []
    for achievement in sorted(ACHIEVEMENTS, key=lambda item: item.get("order", 0)):
        condition = achievement["condition"]
        current = min(
            _achievement_metric(condition["type"], user, week, words_count),
            int(condition["target"]),
        )
        result.append(
            {
                "id": achievement["id"],
                "title": achievement["title"],
                "description": achievement["description"],
                "icon": achievement["icon"],
                "xpReward": achievement["xpReward"],
                "condition": condition,
                "current": current,
                "target": int(condition["target"]),
                "progressPercent": min(100, round(current / int(condition["target"]) * 100)),
                "unlocked": achievement["id"] in unlocked,
                "unlockedAt": unlocked.get(achievement["id"]),
            }
        )
    return result


async def ranking(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    period: str = "total",
    language_id: str | None = None,
    level: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    week = ctx.current_week()
    month = ctx.current_month()
    docs = await ctx.store.query("leaderboard")
    entries: list[dict[str, Any]] = []
    for doc in docs:
        if language_id and doc.get("languageId") != language_id:
            continue
        if level and doc.get("level") != level:
            continue
        if period == "weekly":
            score = int(doc.get("weeklyXP", 0)) if doc.get("weekKey") == week else 0
        elif period == "monthly":
            score = int(doc.get("monthlyXP", 0)) if doc.get("monthKey") == month else 0
        else:
            score = int(doc.get("totalXP", 0))
        if score <= 0:
            continue
        entries.append(
            {
                "userId": doc["userId"],
                "name": doc.get("name") or "Estudante",
                "languageId": doc.get("languageId"),
                "level": doc.get("level"),
                "score": score,
                "totalXP": int(doc.get("totalXP", 0)),
                "isCurrentUser": doc["userId"] == user["id"],
            }
        )
    entries.sort(key=lambda item: (-item["score"], item["name"].lower()))
    current_rank = None
    for index, entry in enumerate(entries, start=1):
        entry["rank"] = index
        if entry["isCurrentUser"]:
            current_rank = index
    return {
        "period": period,
        "languageId": language_id,
        "level": level,
        "entries": entries[:limit],
        "totalParticipants": len(entries),
        "currentUserRank": current_rank,
    }


def serialize_user(ctx: AppContext, user: dict[str, Any]) -> dict[str, Any]:
    today = ctx.today()
    week = ctx.current_week()
    month = ctx.current_month()
    daily_xp = int(user.get("dailyXP", 0)) if user.get("dailyXPDate") == today else 0
    goal = int(user.get("dailyGoalXP", ctx.settings.default_daily_goal))
    total_xp = int(user.get("totalXP", 0))
    return {
        "id": user["id"],
        "name": user.get("name") or "Estudante",
        "email": user.get("email"),
        "photoURL": user.get("photoURL"),
        "createdAt": user.get("createdAt"),
        "updatedAt": user.get("updatedAt"),
        "totalXP": total_xp,
        "currentStreak": int(user.get("currentStreak", 0)),
        "longestStreak": int(user.get("longestStreak", 0)),
        "dailyGoalXP": goal,
        "activeLanguageId": user.get("activeLanguageId"),
        "currentLevel": user.get("currentLevel"),
        "onboardingCompleted": bool(user.get("onboardingCompleted", False)),
        "weeklyXP": int(user.get("weeklyXP", 0)) if user.get("weekKey") == week else 0,
        "monthlyXP": int(user.get("monthlyXP", 0)) if user.get("monthKey") == month else 0,
        "level": level_info(total_xp),
        "today": {
            "date": today,
            "xp": daily_xp,
            "goalXP": goal,
            "completed": daily_xp >= goal,
            "bonusAwarded": user.get("dailyGoalAwardedDate") == today,
            "percent": min(100, round(daily_xp / max(1, goal) * 100)),
        },
        "stats": {
            "lessonsCompleted": int(user.get("lessonsCompleted", 0)),
            "exercisesAnswered": int(user.get("exercisesAnswered", 0)),
            "flashcardsReviewed": int(user.get("flashcardsReviewed", 0)),
            "conversationsCompleted": int(user.get("conversationsCompleted", 0)),
            "aiChatsCount": int(user.get("aiChatsCount", 0)),
        },
    }
