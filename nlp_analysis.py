"""
NLP-анализ: очистка текста, WordCloud, манера речи, биграммы.
Оптимизировано для работы в памяти с лимитом 512 МБ.
"""

import io
import re
import string
from typing import Any

import matplotlib.figure as mfig
import pandas as pd
from matplotlib.figure import Figure
from sklearn.feature_extraction.text import CountVectorizer
from wordcloud import WordCloud

# Встроенный минимальный набор русских стоп-слов
# (на случай, если sklearn не содержит русские слова)
RUSSIAN_STOP_WORDS = {
    "и", "или", "но", "что", "это", "то", "от", "на", "по", "за", "из", "в", "с", "к", "у",
    "а", "о", "е", "ы", "ь", "ё", "он", "она", "оно", "они", "мы", "ты", "вы", "я", "он",
    "не", "да", "нет", "как", "где", "когда", "кто", "которая", "который", "которые",
    "который", "которого", "которому", "которым", "которого", "её", "его", "их", "ему",
    "ей", "им", "для", "для", "среди", "через", "во", "до", "при", "перед", "между",
    "без", "про", "так", "вот", "тогда", "потом", "ещё", "уже", "только", "же", "ну",
    "вот", "дай", "сей", "той", "той", "том", "тот", "та", "те", "этот", "эта", "это",
    "эти", "бы", "бы", "будет", "будут", "буду", "буду", "am", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "should", "could", "can", "may", "might", "must", "shall", "the", "a", "an", "and",
}

URL_PATTERN = re.compile(
    r"https?://[^\s]+|www\.[^\s]+|t\.me/[^\s]+",
    re.IGNORECASE
)
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
MENTION_PATTERN = re.compile(r"@\w+")
EMOJI_PATTERN = re.compile(r"[\U00010000-\U0010FFFF]+")


def clean_text(text: str, remove_stops: bool = True) -> str:
    """
    Очищает текст от ссылок, HTML, упоминаний, эмодзи.
    Если remove_stops=True, убирает стоп-слова.
    """
    if not isinstance(text, str):
        return ""

    # Убираем URL
    text = URL_PATTERN.sub(" ", text)
    # Убираем HTML теги
    text = HTML_TAG_PATTERN.sub(" ", text)
    # Убираем упоминания @user
    text = MENTION_PATTERN.sub(" ", text)
    # Убираем эмодзи (символы вне BMP)
    text = EMOJI_PATTERN.sub(" ", text)
    # Убираем пунктуацию (кроме дефиса в составе слов)
    text = re.sub(r"[^\w\s\-]", " ", text)
    # Нормализуем пробелы
    text = " ".join(text.lower().split())

    if remove_stops:
        words = [w for w in text.split() if w not in RUSSIAN_STOP_WORDS and len(w) > 1]
        text = " ".join(words)

    return text


def build_wordcloud_png(texts: list[str], width: int = 1200, height: int = 600) -> bytes:
    """
    Строит WordCloud из списка текстов.
    Возвращает PNG как bytes.
    """
    if not texts or not any(texts):
        return b""

    # Объединяем тексты
    full_text = " ".join(str(t) for t in texts if t)
    if not full_text.strip():
        return b""

    try:
        wc = WordCloud(
            width=width,
            height=height,
            background_color="white",
            colormap="viridis",
            prefer_horizontal=0.7,
            min_font_size=10,
            max_words=150,
            stopwords=RUSSIAN_STOP_WORDS,
        ).generate(full_text)

        fig = Figure(figsize=(width / 100, height / 100), dpi=100)
        ax = fig.subplots()
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.1)
        return buf.getvalue()
    except Exception:
        return b""


def analyze_speech_style(df: pd.DataFrame, top_n: int = 15) -> tuple[bytes | None, dict[str, Any]]:
    """
    Анализирует манеру речи для каждого участника:
    - Процент сообщений в КАПСЕ (если >80% символов букв — uppercase)
    - Средняя длина слова (в очищенном тексте)

    Возвращает: (PNG график, словарь со статистикой)
    """
    if df.empty:
        return None, {}

    # Фильтруем только непустые тексты
    df_texts = df[df["text_clean"].str.len() > 0].copy()
    if df_texts.empty:
        return None, {}

    stats = []
    for user in df_texts["from"].unique():
        user_msgs = df_texts[df_texts["from"] == user]
        texts = user_msgs["text_clean"].astype(str)

        # % КАПСА: сообщения, где >80% букв — uppercase
        def is_caps(text: str) -> bool:
            letters = [c for c in text if c.isalpha()]
            if not letters:
                return False
            return sum(1 for c in letters if c.isupper()) / len(letters) > 0.8

        caps_count = sum(1 for t in texts if is_caps(t))
        caps_pct = 100 * caps_count / len(texts) if len(texts) > 0 else 0

        # Средняя длина слова (в очищенном, без стоп-слов)
        all_words = []
        for text in texts:
            clean = clean_text(text, remove_stops=True)
            all_words.extend(clean.split())

        avg_word_len = sum(len(w) for w in all_words) / len(all_words) if all_words else 0

        stats.append({
            "from": str(user)[:20],  # режем имя до 20 символов для графика
            "caps_pct": caps_pct,
            "avg_word_len": avg_word_len,
        })

    if not stats:
        return None, {}

    stats_df = pd.DataFrame(stats).sort_values("caps_pct", ascending=True).tail(top_n)

    # График
    fig = Figure(figsize=(10, max(4, 0.4 * len(stats_df) + 1)))
    ax = fig.subplots()

    users = stats_df["from"]
    caps_vals = stats_df["caps_pct"]

    bars = ax.barh(users, caps_vals, color="#f59e0b")
    ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.set_xlabel("% сообщений в КАПСЕ")
    ax.set_title("Манера речи: интенсивность КАПСА по участникам")
    ax.set_xlim(0, max(caps_vals.max() * 1.1, 10))
    ax.spines[["top", "right"]].set_visible(False)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    png = buf.getvalue()

    # Возвращаем тоже данные для текстового отчета
    report_data = {
        "stats": stats_df.to_dict("records"),
        "avg_caps": stats_df["caps_pct"].mean(),
        "avg_word_len_global": sum(s["avg_word_len"] for s in stats) / len(stats),
    }

    return png, report_data


def find_top_bigrams(texts: list[str], top_n: int = 10) -> tuple[list[tuple[str, int]], bytes | None]:
    """
    Находит топ-N биграмм (двусловные выражения) с помощью CountVectorizer.
    Возвращает: список (биграмма, частота), PNG с диаграммой
    """
    if not texts:
        return [], None

    # Очищаем тексты
    cleaned = [clean_text(t, remove_stops=False) for t in texts if t]
    cleaned = [t for t in cleaned if t.strip()]

    if not cleaned:
        return [], None

    try:
        # CountVectorizer для биграмм
        cv = CountVectorizer(
            ngram_range=(2, 2),
            stop_words=list(RUSSIAN_STOP_WORDS),
            min_df=1,
            max_features=1000,
        )
        X = cv.fit_transform(cleaned)
        feature_names = cv.get_feature_names_out()
        word_freq = X.sum(axis=0).A1  # (1, n_features) → 1D array

        # Топ-N
        top_indices = word_freq.argsort()[-top_n:][::-1]
        bigrams = [(feature_names[i], int(word_freq[i])) for i in top_indices]

    except Exception:
        return [], None

    if not bigrams:
        return [], None

    # График
    names, freqs = zip(*bigrams)
    fig = Figure(figsize=(10, max(3, 0.3 * len(bigrams) + 1)))
    ax = fig.subplots()

    bars = ax.barh(names, freqs, color="#8b5cf6")
    ax.bar_label(bars, padding=3)
    ax.set_xlabel("Частота")
    ax.set_title(f"Топ-{top_n} биграмм (словосочетаний)")
    ax.spines[["top", "right"]].set_visible(False)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    png = buf.getvalue()

    return bigrams, png
