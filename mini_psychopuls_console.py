import sqlite3
import datetime
import string
from collections import Counter
from typing import Tuple


DB_NAME = "mood_journal.db"



def init_db() -> None:

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            mood_label TEXT NOT NULL,
            mood_score REAL NOT NULL,
            text TEXT NOT NULL
        );
        """
    )

    conn.commit()
    conn.close()




POSITIVE_WORDS = {
    "рад", "рада", "радостно", "хорошо", "отлично", "классно",
    "счастлив", "счастлива", "легко", "спокойно", "нравится", "кайф", "доволен", "довольна"
}

NEGATIVE_WORDS = {
    "плохо", "ужасно", "тяжело", "грустно", "плохо", "устал", "устала",
    "ненавижу", "бесит", "раздражает", "страшно", "тревожно", "печально",
    "никак", "разочарование", "разочарован", "разочарована"
}


def preprocess_text(text: str) -> list:

    text = text.lower()
    # Удаляем знаки препинания
    for ch in string.punctuation + "«»…—–":
        text = text.replace(ch, " ")
    words = text.split()
    return words


def analyze_sentiment(text: str) -> Tuple[str, float]:
    """
    Возвращает (метка_настроения, числовой_скор).
    Скор > 0  -> positive
    Скор < 0  -> negative
    Скор ≈ 0  -> neutral
    """
    words = preprocess_text(text)

    pos_count = sum(1 for w in words if w in POSITIVE_WORDS)
    neg_count = sum(1 for w in words if w in NEGATIVE_WORDS)

    score = float(pos_count - neg_count)

    # Простое правило для метки
    if score > 0.5:
        label = "positive"
    elif score < -0.5:
        label = "negative"
    else:
        label = "neutral"

    return label, score




def save_entry(text: str, mood_label: str, mood_score: float) -> None:

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    created_at = datetime.datetime.now().isoformat(timespec="seconds")

    cur.execute(
        """
        INSERT INTO entries (created_at, mood_label, mood_score, text)
        VALUES (?, ?, ?, ?);
        """,
        (created_at, mood_label, mood_score, text)
    )

    conn.commit()
    conn.close()


def fetch_last_entries(limit: int = 10):

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, created_at, mood_label, mood_score, text
        FROM entries
        ORDER BY id DESC
        LIMIT ?;
        """,
        (limit,)
    )

    rows = cur.fetchall()
    conn.close()
    return rows


def fetch_stats():

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("SELECT mood_label, mood_score FROM entries;")
    rows = cur.fetchall()
    conn.close()

    if not rows:
        return {
            "total": 0,
            "label_counts": {},
            "avg_score": 0.0
        }

    labels = [r[0] for r in rows]
    scores = [float(r[1]) for r in rows]

    label_counts = Counter(labels)
    avg_score = sum(scores) / len(scores)

    return {
        "total": len(rows),
        "label_counts": dict(label_counts),
        "avg_score": avg_score
    }



def print_menu() -> None:

    print("\n===== Мини-ПсихоПульс (консольная версия) =====")
    print("1. Добавить новую запись о состоянии")
    print("2. Показать последние записи")
    print("3. Показать статистику")
    print("4. Выход")


def handle_add_entry():

    print("\nНапишите, как вы себя чувствуете (можно несколько предложений).")
    print("Для отмены оставьте строку пустой и нажмите Enter.\n")

    text = input("Ваш текст: ").strip()
    if not text:
        print("Запись отменена.")
        return

    label, score = analyze_sentiment(text)
    save_entry(text, label, score)

    print("\nЗапись сохранена.")
    print(f"Определённое настроение: {label} (скор = {score:.2f})")

    # Небольшой поддерживающий текст
    if label == "negative":
        print("Похоже, день выдался непростым. Попробуйте немного отдохнуть,")
        print("сделать паузу, подышать или заняться чем-то приятным для себя.")
    elif label == "neutral":
        print("Настроение выглядит нейтральным. Можно спокойно продолжать день,")
        print("а при желании — добавить что-то небольшое, что вас радует.")
    else:
        print("Здорово, что настроение в плюсе! Постарайтесь поддержать это состояние,")
        print("зафиксировать, что именно сегодня даёт вам ресурсы.")


def handle_show_entries():

    try:
        raw = input("\nСколько последних записей показать? [по умолчанию 5]: ").strip()
        limit = int(raw) if raw else 5
    except ValueError:
        print("Некорректное число, покажу 5 записей.")
        limit = 5

    rows = fetch_last_entries(limit)
    if not rows:
        print("\nЗаписей пока нет.")
        return

    print(f"\nПоследние {len(rows)} записей:")
    print("---------------------------------------------")
    for row in rows:
        entry_id, created_at, label, score, text = row
        print(f"ID: {entry_id}")
        print(f"Время: {created_at}")
        print(f"Настроение: {label} (скор={score:.2f})")
        print(f"Текст: {text}")
        print("---------------------------------------------")


def handle_show_stats():

    stats = fetch_stats()
    if stats["total"] == 0:
        print("\nСтатистика пока недоступна: нет записей.")
        return

    print("\n===== Статистика дневника настроения =====")
    print(f"Общее количество записей: {stats['total']}")
    print(f"Средний скор настроения: {stats['avg_score']:.2f}")
    print("\nРаспределение по меткам настроения:")

    for label, count in stats["label_counts"].items():
        print(f"  {label}: {count}")

    print("===========================================")


def main():

    init_db()
    print("База данных инициализирована (или уже существовала).")

    while True:
        print_menu()
        choice = input("\nВыберите пункт меню (1–4): ").strip()

        if choice == "1":
            handle_add_entry()
        elif choice == "2":
            handle_show_entries()
        elif choice == "3":
            handle_show_stats()
        elif choice == "4":
            print("Выход из программы. Берегите себя!")
            break
        else:
            print("Неизвестный пункт меню. Попробуйте ещё раз.")


if __name__ == "__main__":
    main()