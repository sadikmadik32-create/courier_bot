import aiosqlite
import csv
import os

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.styles import Font, Border, Side, PatternFill

DB_NAME = "data.db"
CSV_FILE = "leads.csv"


async def create_table():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER,
            username TEXT,
            city TEXT,
            age TEXT,
            citizenship TEXT,
            self_employed TEXT,
            phone TEXT,
            source TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        await db.commit()


async def add_candidate(
    telegram_id,
    username,
    city,
    age,
    citizenship,
    self_employed,
    phone,
    source="unknown"
):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        INSERT INTO candidates (
            telegram_id,
            username,
            city,
            age,
            citizenship,
            self_employed,
            phone,
            source
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            telegram_id,
            username,
            city,
            age,
            citizenship,
            self_employed,
            phone,
            source
        ))
        await db.commit()


async def get_candidates_count():
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM candidates"
        )
        result = await cursor.fetchone()
        return result[0]


async def get_last_candidates(limit=10):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("""
            SELECT
                city,
                age,
                citizenship,
                self_employed,
                phone,
                source,
                created_at
            FROM candidates
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        return await cursor.fetchall()


async def get_stats():
    async with aiosqlite.connect(DB_NAME) as db:

        cursor = await db.execute(
            "SELECT COUNT(*) FROM candidates"
        )
        total = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT source, COUNT(*)
            FROM candidates
            GROUP BY source
        """)

        rows = await cursor.fetchall()

        stats = {
            "total": total,
            "telegram": 0,
            "vk": 0,
            "avito": 0,
            "hh": 0
        }

        for source, count in rows:
            stats[source] = count

        return stats


def add_to_csv(data):

    excel_file = "leads.xlsx"

    if not os.path.exists(excel_file):

        wb = Workbook()
        ws = wb.active

        ws.append([
            "Дата",
            "Telegram ID",
            "Username",
            "Город",
            "Возраст",
            "Гражданство",
            "Самозанятость",
            "Транспорт",
            "Опыт",
            "Готов начать",
            "Телефон",
            "Источник"
        ])

        wb.save(excel_file)

    wb = load_workbook(excel_file)
    ws = wb.active

    ws.append(data)

    # Жирный заголовок
    for cell in ws[1]:
        cell.font = Font(bold=True)

    # Автоширина колонок
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter

        for cell in column:
            try:
                if cell.value:
                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )
            except:
                pass

        ws.column_dimensions[column_letter].width = max_length + 5
    # Черные границы таблицы
    thin_border = Border(
        left=Side(style="thin", color="000000"),
        right=Side(style="thin", color="000000"),
        top=Side(style="thin", color="000000"),
        bottom=Side(style="thin", color="000000")
    )

    for row in ws.iter_rows():
        for cell in row:
            cell.border = thin_border
    wb.save(excel_file)