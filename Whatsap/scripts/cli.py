import os
import sys
import asyncio
import argparse

from dotenv import load_dotenv

from green_api import run_mass_sending


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="WhatsApp mass sender CLI")
    parser.add_argument("--message", "-m", type=str, help="Текст сообщения")
    parser.add_argument(
        "--phones",
        "-p",
        type=str,
        help="Список номеров через запятую или с новой строки",
    )
    return parser.parse_args()


async def main() -> None:
    load_dotenv()
    args = parse_args()

    if args.message and args.phones:
        message = args.message.strip()
        phones_raw = args.phones.strip()
    else:
        print("Введите текст сообщения и номера (через запятую или с новой строки). Пустая строка — отправка.")
        try:
            message = input("Сообщение: ").strip()
        except EOFError:
            print("Нет ввода. Передайте параметры --message и --phones.")
            return
        if not message:
            print("Пустой текст. Выход.")
            return
        print("Номера (пример: 79001234567,79007654321):")
        try:
            phones_raw = input().strip()
        except EOFError:
            print("Нет ввода. Передайте параметры --phones.")
            return
        if not phones_raw:
            print("Нет номеров. Выход.")
            return

    phones = [p.strip() for part in phones_raw.split("\n") for p in part.split(",") if p.strip()]
    delivered = await run_mass_sending(phones, message)
    print(f"Готово. Доставлено: {delivered}/{len(phones)}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nОстановка по Ctrl+C")


