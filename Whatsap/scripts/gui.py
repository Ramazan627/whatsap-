import threading
import asyncio
import tkinter as tk
from tkinter import messagebox
from typing import List

from dotenv import load_dotenv

from green_api import run_mass_sending


class MassSenderGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("WhatsApp Mass Sender")
        self.root.geometry("520x420")

        # Message input
        tk.Label(root, text="Сообщение:").pack(anchor="w", padx=12, pady=(12, 4))
        self.message_text = tk.Text(root, height=5)
        self.message_text.pack(fill="x", padx=12)

        # Phones input
        tk.Label(root, text="Номера (через запятую или с новой строки):").pack(anchor="w", padx=12, pady=(12, 4))
        self.phones_text = tk.Text(root, height=5)
        self.phones_text.pack(fill="x", padx=12)

        # Send button
        self.send_button = tk.Button(root, text="Отправить", command=self.on_send_clicked)
        self.send_button.pack(pady=12)

        # Result label
        self.result_var = tk.StringVar(value="Готов к отправке")
        self.result_label = tk.Label(root, textvariable=self.result_var, fg="#555")
        self.result_label.pack(padx=12, anchor="w")

        # Log text
        tk.Label(root, text="Логи:").pack(anchor="w", padx=12, pady=(12, 4))
        self.log_text = tk.Text(root, height=8, state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        load_dotenv()

    def append_log(self, line: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def on_send_clicked(self) -> None:
        message = self.message_text.get("1.0", "end").strip()
        phones_raw = self.phones_text.get("1.0", "end").strip()
        if not message:
            messagebox.showwarning("Внимание", "Введите текст сообщения")
            return
        if not phones_raw:
            messagebox.showwarning("Внимание", "Введите хотя бы один номер")
            return
        phones: List[str] = [p.strip() for part in phones_raw.split("\n") for p in part.split(",") if p.strip()]

        self.send_button.configure(state="disabled")
        self.result_var.set("Отправка...")
        self.append_log(f"Старт: {len(phones)} номера(ов)")

        def worker() -> None:
            try:
                delivered = asyncio.run(run_mass_sending(phones, message))
                self.root.after(0, lambda: self.on_done(delivered, len(phones)))
            except Exception as e:  # noqa: BLE001
                self.root.after(0, lambda: self.on_error(e))

        threading.Thread(target=worker, daemon=True).start()

    def on_done(self, delivered: int, total: int) -> None:
        self.result_var.set(f"Готово. Доставлено: {delivered}/{total}")
        self.append_log(self.result_var.get())
        self.send_button.configure(state="normal")

    def on_error(self, error: Exception) -> None:
        self.result_var.set("Ошибка при отправке")
        self.append_log(f"Ошибка: {error}")
        self.send_button.configure(state="normal")


def main() -> None:
    root = tk.Tk()
    app = MassSenderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()


