#!/usr/bin/env python3
"""Монітор нових проєктів Freelancehunt → Telegram.

Бере нові проєкти за нашими спеціалізаціями з публічного API Freelancehunt
(токен не потрібен), відсіює вже надіслані (seen.json) і шле в Telegram.
Перший запуск лише запам'ятовує наявні проєкти (без спаму).

Змінні оточення: TG_TOKEN (токен бота), TG_CHAT (chat_id Діми).
Ключі: --dry (не слати, лише показати), --getchat (показати chat_id з getUpdates).
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEN = HERE / "seen.json"
API = "https://api.freelancehunt.com/v2/projects"

# id спеціалізацій Freelancehunt (з /v2/skills, 2026-12-08)
SKILLS = {
    86: "Бази даних та SQL", 99: "Веб-програмування", 169: "Парсинг даних",
    180: "Розробка ботів", 124: "HTML та CSS", 28: "JS/TS", 22: "Python",
    178: "Обробка даних", 37: "Переклад текстів", 190: "AI-автоматизація",
    175: "ML та AI-моделі", 199: "BI та аналітика", 96: "Створення сайтів",
    170: "Збір інформації", 150: "CRM", 79: "Англійська", 195: "Польська",
}

# Мої межі (див. Ставки.md → Фільтр): позначаю, але не ховаю
RED = re.compile(r"капч|captcha|zenno|pocket ?option|бинар|бінар|otc|восстанов\w* аккаунт|відновлен\w* акаунт|"
                 r"удален\w* аккаунт|видален\w* акаунт|фейков|накрут|брут|взлом|злам|"
                 r"баз\w* (контакт|номер)|придбати (цю )?базу|купить базу|personal assistant|now hiring|retyping", re.I)
# Наш «хліб» — підсвічую
HOT = re.compile(r"google ?sheets|гугл ?табл|excel|ексель|эксель|таблиц|apps ?script|парс|telegram|телеграм|"
                 r"бот|лендинг|landing|перевод|переклад|claude|chatgpt|gpt|openai|ai[- ]агент|автоматиз", re.I)


def get_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "fh-monitor/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_projects(pages=2):
    q = urllib.parse.urlencode({"filter[skill_id]": ",".join(map(str, SKILLS))})
    out = []
    for p in range(1, pages + 1):
        data = get_json(f"{API}?{q}&page[number]={p}")
        out += data.get("data", [])
        if not data.get("links", {}).get("next"):
            break
    return out


def fmt_budget(b):
    if not b:
        return "не вказано"
    return f"{b['amount']:,}".replace(",", " ") + f" {b['currency']}"


def build_message(p):
    a = p["attributes"]
    name = a["name"]
    desc = re.sub(r"\s+", " ", a.get("description") or "").strip()
    text_all = f"{name} {desc} " + " ".join(t["name"] for t in a.get("tags") or [])
    mark = "⛔️ " if RED.search(text_all) else ("🔥 " if HOT.search(text_all) else "")
    skills = ", ".join(s["name"] for s in a.get("skills") or [])
    if len(desc) > 600:
        desc = desc[:600].rsplit(" ", 1)[0] + "…"
    safe = " · 🛡 Сейф" if a.get("safe_type") and a["safe_type"] != "none" else ""
    pa = a.get("published_at") or ""
    when = f"{pa[8:10]}.{pa[5:7]} {pa[11:16]}" if pa else "?"
    url = p["links"]["self"]["web"]
    return (
        f"{mark}<b>{html.escape(name)}</b>\n"
        f"💰 {fmt_budget(a.get('budget'))} · ✋ ставок: {a.get('bid_count', 0)}{safe} · 🕒 {when}\n"
        f"🏷 {html.escape(skills)}\n\n"
        f"{html.escape(desc)}\n\n"
        f"<a href=\"{url}\">Відкрити проєкт</a>"
    )


def tg(method, **params):
    token = os.environ["TG_TOKEN"]
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    args = sys.argv[1:]
    if "--getchat" in args:
        for u in tg("getUpdates").get("result", []):
            m = u.get("message") or {}
            if m.get("chat"):
                print("chat_id:", m["chat"]["id"], "| від:", m["chat"].get("first_name"))
        return
    dry = "--dry" in args

    seen = json.loads(SEEN.read_text()) if SEEN.exists() else None
    projects = fetch_projects()
    ids = [p["id"] for p in projects]

    if seen is None:  # перший запуск — лише запам'ятати
        SEEN.write_text(json.dumps(ids))
        print(f"Перший запуск: запам'ятав {len(ids)} проєктів, нічого не надсилаю.")
        return

    seen_set = set(seen)
    new = [p for p in projects if p["id"] not in seen_set]
    new.sort(key=lambda p: p["attributes"].get("published_at") or "")
    print(f"Нових: {len(new)}")
    sent = []
    for p in new:
        msg = build_message(p)
        if dry:
            print("-" * 40 + "\n" + msg)
            sent.append(p["id"])
            continue
        try:
            tg("sendMessage", chat_id=os.environ["TG_CHAT"], text=msg, parse_mode="HTML",
               disable_web_page_preview="true")
            sent.append(p["id"])
        except Exception as e:  # не губимо проєкт — спробуємо наступного разу
            print("Помилка відправки:", p["id"], e)
    if not dry:
        SEEN.write_text(json.dumps((sent + seen)[:1000]))


if __name__ == "__main__":
    main()
