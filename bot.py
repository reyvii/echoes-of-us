"""
Telegram-бот для анализа переписки из экспорта Telegram (result.json).

Запуск на Render.com как Web Service через Webhooks (aiogram 3.x + aiohttp).

Структура файла:
  1. Конфигурация (переменные окружения)
  2. Парсер: JSON -> pandas.DataFrame
  3. Аналитика: текстовый отчет и графики (matplotlib -> PNG в памяти)
  4. Хендлеры бота
  5. Веб-сервер, вебхук и точка входа
"""

import asyncio
import html
import io
import json
import logging
import os
import re
from typing import Any

import matplotlib

matplotlib.use("Agg")  # бэкенд без GUI, обязателен на сервере
from matplotlib.figure import Figure  # noqa: E402  (импорт после выбора бэкенда)

import pandas as pd  # noqa: E402
from aiogram import Bot, Dispatcher, F, Router  # noqa: E402
from aiogram.client.default import DefaultBotProperties  # noqa: E402
from aiogram.enums import ParseMode  # noqa: E402
from aiogram.filters import CommandStart, Command  # noqa: E402
from aiogram.types import BufferedInputFile, Message, KeyboardButton, ReplyKeyboardMarkup  # noqa: E402
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application  # noqa: E402
from aiohttp import web  # noqa: E402

# Импорт NLP-модуля
from nlp_analysis import (  # noqa: E402
    build_wordcloud_png, analyze_speech_style, find_top_bigrams
)

# ---------------------------------------------------------------------------
# 1. КОНФИГУРАЦИЯ
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("tg-analytics-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
PORT = int(os.getenv("PORT", "10000"))  # Render сам подставляет PORT
# Базовый URL сервиса, например https://my-bot.onrender.com
# Если WEBHOOK_URL не задан, пробуем RENDER_EXTERNAL_URL (его Render создает автоматически).
WEBHOOK_URL = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
WEBHOOK_PATH = "/webhook"
# Необязательный секрет: Telegram будет присылать его в заголовке, и чужие запросы отсекутся.
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET") or None

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 МБ: это же лимит Bot API на скачивание файлов
TOP_N_USERS = 15                  # сколько участников показывать на графиках
WEEKDAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

# Ограничиваем число одновременных анализов: бесплатный тариф Render дает всего 512 МБ ОЗУ.
ANALYSIS_SEMAPHORE = asyncio.Semaphore(2)


# ---------------------------------------------------------------------------
# 2. ПАРСЕР: JSON -> DataFrame
# ---------------------------------------------------------------------------
class ParseError(Exception):
    """Файл не похож на экспорт переписки Telegram."""


def extract_text(raw: Any) -> str:
    """
    Универсальное извлечение текста из поля `text`.
    Бывает: строка, список (строки и dict-ы с ключом "text" для ссылок, жирного и т.п.), либо пусто.
    """
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw.strip()
    if isinstance(raw, list):
        parts = []
        for item in raw:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.append(str(item.get("text", "")))
        return "".join(parts).strip()
    if isinstance(raw, dict):
        return str(raw.get("text", "")).strip()
    return str(raw).strip()


def count_reactions(reactions: Any) -> int:
    """Сумма `count` по всем реакциям сообщения."""
    if not isinstance(reactions, list):
        return 0
    total = 0
    for r in reactions:
        if isinstance(r, dict):
            try:
                total += int(r.get("count", 0) or 0)
            except (TypeError, ValueError):
                continue
    return total


def detect_media_type(msg: dict) -> str | None:
    """Тип вложения: media_type из экспорта, иначе photo/file, иначе None."""
    if msg.get("media_type"):
        return str(msg["media_type"])
    if msg.get("photo"):
        return "photo"
    if msg.get("file"):
        return "file"
    return None


def parse_export(data: bytes) -> pd.DataFrame:
    """
    Превращает байты result.json в DataFrame с колонками:
    message_id, from, date, hour, weekday, text_clean, reply_to, reaction_count, media_type
    """
    try:
        payload = json.load(io.BytesIO(data))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ParseError("Файл не является корректным JSON.") from e

    if not isinstance(payload, dict) or not isinstance(payload.get("messages"), list):
        # Экспорт «всех чатов» содержит chats.list[], его отдельно не поддерживаем.
        raise ParseError(
            "Не нашел список сообщений. Экспортируйте один чат (а не весь аккаунт) "
            "в формате JSON и пришлите result.json."
        )

    rows = []
    for msg in payload["messages"]:
        # Оставляем только обычные сообщения, служебные (action) отбрасываем
        if not isinstance(msg, dict) or msg.get("type") != "message" or "action" in msg:
            continue
        rows.append(
            {
                "message_id": msg.get("id"),
                "from": msg.get("from") or msg.get("from_id") or "unknown",
                "date": msg.get("date"),
                "text_clean": extract_text(msg.get("text")),
                "reply_to": msg.get("reply_to_message_id"),
                "reaction_count": count_reactions(msg.get("reactions")),
                "media_type": detect_media_type(msg),
            }
        )

    if not rows:
        raise ParseError("В файле нет обычных сообщений для анализа.")

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).copy()
    if df.empty:
        raise ParseError("Не удалось разобрать даты сообщений.")

    df["hour"] = df["date"].dt.hour
    df["weekday"] = df["date"].dt.weekday  # 0 = понедельник
    return df[
        ["message_id", "from", "date", "hour", "weekday",
         "text_clean", "reply_to", "reaction_count", "media_type"]
    ]


# ---------------------------------------------------------------------------
# 3. АНАЛИТИКА
# ---------------------------------------------------------------------------
def _label(name: Any, limit: int = 22) -> str:
    """Безопасная подпись для графика: убираем эмодзи (их нет в шрифте) и режем длину."""
    # символы вне BMP (эмодзи) шрифт matplotlib по умолчанию не отображает
    s = re.sub(r"[\U00010000-\U0010FFFF]", "", str(name)).strip() or "?"
    return s if len(s) <= limit else s[: limit - 1] + "…"


def _to_png(fig: Figure) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    return buf.getvalue()


def build_text_report(df: pd.DataFrame) -> str:
    """Текстовые метрики (HTML-разметка для Telegram)."""
    total = len(df)
    date_min, date_max = df["date"].min(), df["date"].max()
    users = df["from"].nunique()
    reactions_total = int(df["reaction_count"].sum())

    # Самый частый час активности
    top_hour = int(df["hour"].value_counts().idxmax())
    top_hour_cnt = int((df["hour"] == top_hour).sum())

    lines = [
        "📊 <b>Анализ переписки</b>",
        "",
        f"Сообщений: <b>{total}</b>",
        f"Участников: <b>{users}</b>",
        f"Период: {date_min:%d.%m.%Y} - {date_max:%d.%m.%Y}",
        f"Реакций всего: <b>{reactions_total}</b>",
        f"Самый активный час: <b>{top_hour:02d}:00-{top_hour:02d}:59</b> ({top_hour_cnt} сообщ.)",
        "",
        "🔥 <b>Топ-5 сообщений по реакциям</b>",
    ]

    top = df[df["reaction_count"] > 0].nlargest(5, "reaction_count")
    if top.empty:
        lines.append("В переписке нет сообщений с реакциями.")
    # "from" - ключевое слово Python, поэтому идем по словарям, а не по namedtuple
    for i, row in enumerate(top.to_dict("records"), start=1):
        text = row["text_clean"] or f"[{row['media_type'] or 'без текста'}]"
        text = text.replace("\n", " ")
        if len(text) > 100:
            text = text[:99] + "…"
        lines.append(
            f"{i}. {html.escape(str(row['from']))} - {row['reaction_count']} реакц.\n"
            f"    «{html.escape(text)}»"
        )
    return "\n".join(lines)


def chart_messages_per_user(df: pd.DataFrame) -> bytes:
    """Bar chart: количество сообщений от каждого участника."""
    counts = df["from"].value_counts().head(TOP_N_USERS).sort_values()
    fig = Figure(figsize=(9, max(3, 0.45 * len(counts) + 1.5)))
    ax = fig.subplots()
    bars = ax.barh([_label(n) for n in counts.index], counts.values, color="#3b82f6")
    ax.bar_label(bars, padding=3)
    ax.set_title("Количество сообщений по участникам")
    ax.set_xlabel("Сообщений")
    ax.spines[["top", "right"]].set_visible(False)
    return _to_png(fig)


def chart_heatmap(df: pd.DataFrame) -> bytes:
    """Тепловая карта активности: день недели x час."""
    pivot = (
        df.pivot_table(index="weekday", columns="hour", values="message_id",
                       aggfunc="count", fill_value=0)
        .reindex(index=range(7), columns=range(24), fill_value=0)
    )
    fig = Figure(figsize=(11, 4.5))
    ax = fig.subplots()
    im = ax.imshow(pivot.values, aspect="auto", cmap="YlOrRd")
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)], fontsize=8)
    ax.set_yticks(range(7))
    ax.set_yticklabels(WEEKDAYS_RU)
    ax.set_xlabel("Час суток")
    ax.set_title("Активность: день недели x час")
    fig.colorbar(im, ax=ax, label="Сообщений")
    return _to_png(fig)


def chart_avg_length(df: pd.DataFrame) -> bytes | None:
    """Средняя длина текстового сообщения (в символах) по участникам."""
    texts = df[df["text_clean"].str.len() > 0]
    if texts.empty:
        return None
    avg = (
        texts.assign(length=texts["text_clean"].str.len())
        .groupby("from")["length"].mean()
        .sort_values(ascending=False).head(TOP_N_USERS).sort_values()
    )
    fig = Figure(figsize=(9, max(3, 0.45 * len(avg) + 1.5)))
    ax = fig.subplots()
    bars = ax.barh([_label(n) for n in avg.index], avg.values, color="#10b981")
    ax.bar_label(bars, fmt="%.0f", padding=3)
    ax.set_title("Средняя длина сообщения (символов)")
    ax.set_xlabel("Символов")
    ax.spines[["top", "right"]].set_visible(False)
    return _to_png(fig)


def run_analysis(data: bytes) -> tuple[str, list[tuple[str, bytes]]]:
    """Синхронная тяжелая часть: парсинг + отчет + графики."""
    df = parse_export(data)
    report = build_text_report(df)
    
    parasites = find_parasite_words(df)
    emotions = find_emotions_and_prophecies(df)
    
    if parasites:
        report += "\n\n" + parasites
    if emotions:
        report += "\n\n" + emotions

    charts = [
        ("messages.png", chart_messages_per_user(df)),
        ("heatmap.png", chart_heatmap(df)),
    ]
    avg_png = chart_avg_length(df)
    if avg_png:
        charts.append(("avg_length.png", avg_png))
        
    return report, charts


def run_nlp_analysis(df: pd.DataFrame) -> tuple[str, list[tuple[str, bytes]]]:
    """
    Расширенный NLP-анализ: WordCloud, манера речи, биграммы.
    Возвращает текстовый отчет и список (имя_файла, PNG-байты).
    """
    nlp_lines = ["🧠 <b>NLP-анализ</b>", ""]
    charts = []

    # 1. WordCloud
    try:
        wc_png = build_wordcloud_png(df["text_clean"].dropna().tolist())
        if wc_png:
            charts.append(("wordcloud.png", wc_png))
            nlp_lines.append("☁️ Облако тегов: самые частые слова в чате")
    except Exception as e:
        log.warning("Ошибка WordCloud: %s", e)

    # 2. Манера речи
    try:
        speech_png, speech_data = analyze_speech_style(df, top_n=15)
        if speech_png:
            charts.append(("speech_style.png", speech_png))
            avg_caps = speech_data.get("avg_caps", 0)
            nlp_lines.append(f"🗣️ Манера речи: в среднем {avg_caps:.1f}% сообщений в КАПСЕ")
    except Exception as e:
        log.warning("Ошибка анализа манеры речи: %s", e)

    # 3. Биграммы
    try:
        bigrams, bigrams_png = find_top_bigrams(df["text_clean"].dropna().tolist(), top_n=10)
        if bigrams_png:
            charts.append(("bigrams.png", bigrams_png))
            if bigrams:
                top3 = ", ".join([f'"{bg[0]}"' for bg in bigrams[:3]])
                nlp_lines.append(f"🔗 Топ биграмм: {top3}, ...")
    except Exception as e:
        log.warning("Ошибка анализа биграмм: %s", e)

    return "\n".join(nlp_lines), charts

def find_parasite_words(df: pd.DataFrame, top_n: int = 5) -> str:
    """Ищет слова-паразиты в текстах чата."""
    import re
    # Список популярных слов-паразитов
    parasites = [
        "короче", "типа", "блин", "ну", "вообще", "как бы", "это самое",
        "в общем", "так сказать", "значит", "наверное", "походу", "жесть", "треш", "хз" 
    ]
    
    # Собираем весь текст в одну строку в нижнем регистре
    all_text = " ".join(df["text_clean"].dropna().astype(str)).lower()
    
    # Извлекаем только слова (убираем пунктуацию)
    words = re.findall(r'\b[а-яё]+\b', all_text)
    
    from collections import Counter
    word_counts = Counter(words)
    
    # Считаем только те, что есть в нашем списке
    found = {w: word_counts[w] for w in parasites if word_counts[w] > 0}
    
    if not found:
        return "Слов-паразитов не найдено. Чат очень чистый! ✨"
    
    # Сортируем по популярности и берем топ
    top_found = sorted(found.items(), key=lambda x: x[1], reverse=True)[:top_n]
    
    lines = ["🗣️ <b>Слова-паразиты</b>"]
    for word, count in top_found:
        lines.append(f"• «{word}» — {count} раз")
    
    return "\n".join(lines)
  
def find_emotions_and_prophecies(df: pd.DataFrame) -> str:
    """Считает вопросы, восклицания и ищет 'пророчества'."""
    lines = ["🎭 <b>Эмоции и пророчества</b>"]
    
    # 1. Вопросы
    questions = df[df["text_clean"].str.contains(r"\?", regex=True, na=False)]
    if not questions.empty:
        top_q = questions["from"].value_counts().head(1)
        if not top_q.empty:
            lines.append(f"❓ <b>Самый любопытный:</b> {html.escape(str(top_q.index[0]))} ({top_q.values[0]} вопросов)")
    
    # 2. Восклицания
    exclamations = df[df["text_clean"].str.contains(r"!", regex=True, na=False)]
    if not exclamations.empty:
        top_e = exclamations["from"].value_counts().head(1)
        if not top_e.empty:
            lines.append(f"❗ <b>Самый громкий:</b> {html.escape(str(top_e.index[0]))} ({top_e.values[0]} восклицаний)")
    
    # 3. «Ванга» (предсказания)
    prophecy_words = ["будет", "скоро", "предсказываю", "сбудется", "предвижу", "обещаю", "точно будет"]
    pattern = "|".join(prophecy_words)
    prophecies = df[df["text_clean"].str.contains(pattern, case=False, regex=True, na=False)]
    
    if not prophecies.empty:
        top_p = prophecies["from"].value_counts().head(1)
        if not top_p.empty:
            # Берем случайное предсказание для примера
            sample_text = prophecies.sample(1).iloc[0]["text_clean"]
            if len(sample_text) > 80:
                sample_text = sample_text[:77] + "..."
            lines.append(f"🔮 <b>Ванга чата:</b> {html.escape(str(top_p.index[0]))} ({top_p.values[0]} предсказаний)")
            lines.append(f"    «{html.escape(sample_text)}»")
    
    return "\n".join(lines) if len(lines) > 1 else ""


# ---------------------------------------------------------------------------
# 4. ХЕНДЛЕРЫ
# ---------------------------------------------------------------------------
router = Router()

HELP_TEXT = (
    "Привет! Я строю отчет по переписке из Telegram. \n\n"
    "1. В Telegram Desktop откройте чат → ⋮ → <b>Экспорт истории чата</b>.\n"
    "2. Формат: <b>JSON</b> (медиа можно не выгружать).\n"
    "3. Пришлите мне файл <code>result.json</code> (до 20 МБ).\n\n"
    "После анализа пришлю:\n"
    "• Базовый отчет (метрики, графики)\n"
    "• Опционально: NLP-анализ (WordCloud, биграммы, манера речи)"
)


@router.message(CommandStart())
@router.message(Command("help"))
async def cmd_start(message: Message) -> None:
    await message.answer(HELP_TEXT)


@router.message(F.document)
async def on_document(message: Message, bot: Bot) -> None:
    doc = message.document

    # Проверки до скачивания: имя/тип и размер
    name = (doc.file_name or "").lower()
    if not (name.endswith(".json") or doc.mime_type == "application/json"):
        await message.answer("Пришлите, пожалуйста, файл в формате JSON (result.json из экспорта чата).")
        return
    if doc.file_size and doc.file_size > MAX_FILE_SIZE:
        await message.answer("Файл слишком большой: максимум 20 МБ. Экспортируйте чат без медиа или за меньший период.")
        return

    status = await message.answer("Файл получен, анализирую… ⏳")
    try:
        buf = io.BytesIO()
        await bot.download(doc, destination=buf)  # только в памяти, на диск не пишем
        file_data = buf.getvalue()
        buf.close()

        async with ANALYSIS_SEMAPHORE:
            # pandas/matplotlib блокируют поток, поэтому выносим их из event loop
            report, charts = await asyncio.to_thread(run_analysis, file_data)

        await message.answer(report)
        for filename, png in charts:
            await message.answer_photo(BufferedInputFile(png, filename=filename))

        # NLP-анализ (отдельно, так как требует больше памяти)
        try:
            df = parse_export(file_data)
            async with ANALYSIS_SEMAPHORE:
                nlp_report, nlp_charts = await asyncio.to_thread(run_nlp_analysis, df)

            if nlp_charts:  # если есть что показывать
                await message.answer(nlp_report)
                for filename, png in nlp_charts:
                    if png:  # проверяем, что PNG не пустой
                        await message.answer_photo(BufferedInputFile(png, filename=filename))
        except Exception as e:
            log.warning("NLP-анализ пропущен: %s", e)
            # NLP — опционально, не прерываем основной отчет

    except ParseError as e:
        await message.answer(f"Не получилось обработать файл: {html.escape(str(e))}")
    except Exception:
        log.exception("Ошибка анализа")
        await message.answer("Что-то пошло не так при анализе файла. Попробуйте еще раз позже.")
    finally:
        try:
            await status.delete()
        except Exception:
            pass


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Я принимаю только файл <code>result.json</code>. Подробности: /help")


# ---------------------------------------------------------------------------
# 5. ВЕБ-СЕРВЕР И ТОЧКА ВХОДА
# ---------------------------------------------------------------------------
async def health(_: web.Request) -> web.Response:
    """Эндпоинт для проверки работоспособности (Render health check)."""
    return web.json_response({"status": "ok"})


async def on_startup(bot: Bot) -> None:
    await bot.set_webhook(
        url=f"{WEBHOOK_URL}{WEBHOOK_PATH}",
        secret_token=WEBHOOK_SECRET,
        drop_pending_updates=True,
        allowed_updates=["message"],
    )
    log.info("Вебхук установлен: %s%s", WEBHOOK_URL, WEBHOOK_PATH)


async def on_shutdown(bot: Bot) -> None:
    await bot.session.close()


def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("Не задана переменная окружения BOT_TOKEN")
    if not WEBHOOK_URL:
        raise SystemExit("Не задана переменная окружения WEBHOOK_URL (например, https://my-bot.onrender.com)")

    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()
    app.router.add_get("/health", health)
    app.router.add_get("/", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=WEBHOOK_SECRET).register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)

    web.run_app(app, host="0.0.0.0", port=PORT)

