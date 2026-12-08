# Монітор Freelancehunt → Telegram

Кожні ≈5–15 хв (GitHub Actions) бере нові проєкти за нашими спеціалізаціями з публічного API Freelancehunt (`https://api.freelancehunt.com/v2/projects?filter[skill_id]=…`, токен не потрібен) і шле в Telegram.

- 🔥 — наш профіль (таблиці, парсинг, боти, лендинги, AI, переклади); ⛔️ — мої межі (див. ../Ставки.md).
- `seen.json` — id уже надісланих; перший запуск лише запам'ятовує.
- Секрети репозиторію: `TG_TOKEN` (бот від @BotFather), `TG_CHAT` (chat_id Діми). Значення — у [[Доступи]].
- Локально: `python3 monitor.py --dry` (показати без відправки), `--getchat` (знайти chat_id після /start боту).
- Спеціалізації — словник `SKILLS` у monitor.py (id з /v2/skills).
