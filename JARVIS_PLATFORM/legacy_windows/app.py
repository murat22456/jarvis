import os
import sys
import json
import sqlite3
import threading
import subprocess
import webbrowser
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

try:
    import requests
except ImportError:
    requests = None

try:
    from google import genai
except ImportError:
    genai = None


APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "jarvis_memory.db"
ENV_PATH = APP_DIR / ".env"

if load_dotenv:
    load_dotenv(ENV_PATH)

APP_NAME = "JARVIS"
DEFAULT_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
]
SYSTEM_PROMPT = (
    "Sen JARVIS adlı yardımcı bir yapay zekâ asistanısın. "
    "Daima Türkçe konuş. Kısa, açık, nazik ve güvenli cevap ver. "
    "Bilmediğin bilgiyi uydurma. Bilgisayarda bir işlem yaptığını iddia etme; "
    "yalnızca uygulamanın gerçekten yaptığı işlemleri bildir."
)


def db_connect():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            remind_at TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0
        )
    """)
    con.commit()
    return con


def save_memory(role, content):
    try:
        with db_connect() as con:
            con.execute(
                "INSERT INTO memory(role, content, created_at) VALUES(?,?,?)",
                (role, content, datetime.now().isoformat(timespec="seconds"))
            )
            con.execute("""
                DELETE FROM memory WHERE id NOT IN
                (SELECT id FROM memory ORDER BY id DESC LIMIT 40)
            """)
    except Exception:
        pass


def get_recent_memory(limit=12):
    with db_connect() as con:
        rows = con.execute(
            "SELECT role, content FROM memory ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return list(reversed(rows))


def get_api_key():
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_model_candidates(client):
    configured = os.getenv("GEMINI_MODEL", "").strip()
    candidates = []
    if configured:
        candidates.append(configured.replace("models/", ""))
    try:
        for item in client.models.list():
            name = getattr(item, "name", "") or ""
            actions = getattr(item, "supported_actions", None) or []
            if name.startswith("models/"):
                name = name[len("models/"):]
            if name and (not actions or "generateContent" in actions):
                if "flash" in name.lower():
                    candidates.append(name)
    except Exception:
        pass
    candidates.extend(DEFAULT_MODELS)
    result = []
    for name in candidates:
        if name and name not in result:
            result.append(name)
    return result


class GeminiEngine:
    def __init__(self):
        self.client = None
        self.models = []
        self.active_model = None
        key = get_api_key()
        if not key:
            raise RuntimeError(
                "GEMINI_API_KEY bulunamadı. .env dosyasına Google AI Studio API anahtarını ekle."
            )
        if genai is None:
            raise RuntimeError("google-genai paketi kurulu değil. install_windows.bat dosyasını çalıştır.")
        self.client = genai.Client(api_key=key)
        self.models = get_model_candidates(self.client)

    def ask(self, user_text):
        history = get_recent_memory(10)
        prompt_parts = [SYSTEM_PROMPT, "\nÖnceki konuşma bağlamı:"]
        for role, content in history:
            prompt_parts.append(f"{role}: {content}")
        prompt_parts.append(f"Kullanıcı: {user_text}")
        prompt = "\n".join(prompt_parts)

        errors = []
        for model in self.models:
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt
                )
                answer = getattr(response, "text", None)
                if answer and answer.strip():
                    self.active_model = model
                    return answer.strip(), model
                errors.append(f"{model}: boş yanıt")
            except Exception as exc:
                msg = str(exc)
                errors.append(f"{model}: {msg[:180]}")
                # Model bulunamadı/erişim yok/kapasite doluysa sıradakini dene.
                continue
        raise RuntimeError(
            "Hiçbir modelden yanıt alınamadı.\n"
            "Google AI Studio kota, API anahtarı ve model erişimini kontrol et.\n\n"
            + "\n".join(errors[:5])
        )


class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS - Kişisel AI Asistanı")
        self.root.geometry("940x700")
        self.root.minsize(760, 560)
        self.root.configure(bg="#101827")
        self.engine = None
        self.busy = False
        self.reminder_job = None
        self._build_ui()
        self._check_reminders()
        self._append("JARVIS", "Merhaba. Ben JARVIS. Başlamak için Google AI Studio API anahtarını .env dosyasına ekle.")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("TLabel", background="#101827", foreground="#e8eef7")
        style.configure("TEntry", padding=7)

        header = tk.Frame(self.root, bg="#17243a", height=76)
        header.pack(fill="x")
        tk.Label(header, text="J.A.R.V.I.S", bg="#17243a", fg="#54d6ff",
                 font=("Segoe UI", 22, "bold")).pack(side="left", padx=22, pady=16)
        self.status = tk.Label(header, text="● HAZIR", bg="#17243a", fg="#72e6a6",
                               font=("Segoe UI", 10, "bold"))
        self.status.pack(side="right", padx=22)

        body = tk.Frame(self.root, bg="#101827")
        body.pack(fill="both", expand=True, padx=18, pady=16)

        side = tk.Frame(body, bg="#17243a", width=205)
        side.pack(side="left", fill="y", padx=(0, 14))
        side.pack_propagate(False)
        tk.Label(side, text="KONTROL MERKEZİ", bg="#17243a", fg="#54d6ff",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(18, 12))
        ttk.Button(side, text="Bağlantıyı kontrol et", command=self.connect_ai).pack(fill="x", padx=12, pady=5)
        ttk.Button(side, text="Hava durumunu sor", command=self.weather_dialog).pack(fill="x", padx=12, pady=5)
        ttk.Button(side, text="Hatırlatıcı ekle", command=self.add_reminder).pack(fill="x", padx=12, pady=5)
        ttk.Button(side, text="Web'de ara", command=self.web_search).pack(fill="x", padx=12, pady=5)
        ttk.Button(side, text="Program aç", command=self.open_program_dialog).pack(fill="x", padx=12, pady=5)
        ttk.Button(side, text="Konuşma hafızasını temizle", command=self.clear_memory).pack(fill="x", padx=12, pady=5)
        tk.Label(side, text="Bilgisayar kontrolü\n.env içinde kapalı gelir.\nYalnızca kendi PC'nde\nbilinçli olarak aç.",
                 justify="left", bg="#17243a", fg="#aab8cc",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=20)

        main = tk.Frame(body, bg="#101827")
        main.pack(side="left", fill="both", expand=True)
        self.chat = tk.Text(main, wrap="word", bg="#0b1220", fg="#e8eef7",
                            insertbackground="white", relief="flat",
                            font=("Segoe UI", 11), padx=14, pady=14)
        self.chat.pack(fill="both", expand=True)
        self.chat.tag_configure("who", foreground="#54d6ff", font=("Segoe UI", 10, "bold"))
        self.chat.tag_configure("body", foreground="#e8eef7")
        self.chat.configure(state="disabled")

        bottom = tk.Frame(main, bg="#101827")
        bottom.pack(fill="x", pady=(12, 0))
        self.entry = ttk.Entry(bottom, font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.entry.bind("<Return>", lambda event: self.send_message())
        self.send_btn = ttk.Button(bottom, text="Gönder", command=self.send_message)
        self.send_btn.pack(side="left", padx=(8, 0))

        footer = tk.Label(self.root, text="JARVIS • Yerel hafıza SQLite • API anahtarı yalnızca bu bilgisayarda .env dosyasında",
                          bg="#101827", fg="#8092aa", font=("Segoe UI", 8))
        footer.pack(pady=(0, 8))

    def _append(self, who, text):
        self.chat.configure(state="normal")
        self.chat.insert("end", who + "\n", "who")
        self.chat.insert("end", text + "\n\n", "body")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _set_busy(self, busy, message=None):
        self.busy = busy
        self.send_btn.configure(state="disabled" if busy else "normal")
        self.status.configure(text=("● " + message) if message else ("● DÜŞÜNÜYOR" if busy else "● HAZIR"),
                              fg="#f2c66d" if busy else "#72e6a6")

    def connect_ai(self):
        def worker():
            try:
                engine = GeminiEngine()
                self.engine = engine
                self.root.after(0, lambda: self._append(
                    "JARVIS", "Gemini bağlantısı hazır. Kullanılabilir model adayları kontrol edildi."
                ))
                self.root.after(0, lambda: self.status.configure(text="● API HAZIR", fg="#72e6a6"))
            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("Bağlantı hatası", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def send_message(self):
        if self.busy:
            return
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._append("MURAT", text)
        save_memory("Kullanıcı", text)
        self._set_busy(True, "YANIT HAZIRLANIYOR")
        threading.Thread(target=self._ask_worker, args=(text,), daemon=True).start()

    def _ask_worker(self, text):
        try:
            if self.engine is None:
                self.engine = GeminiEngine()
            answer, model = self.engine.ask(text)
            save_memory("JARVIS", answer)
            self.root.after(0, lambda: self._append("JARVIS", answer + f"\n\n[Model: {model}]"))
        except Exception as exc:
            self.root.after(0, lambda: self._append("JARVIS - HATA", str(exc)))
        finally:
            self.root.after(0, lambda: self._set_busy(False))

    def weather_dialog(self):
        city = simpledialog.askstring("Hava durumu", "Şehir adı:")
        if not city:
            return
        if requests is None:
            messagebox.showerror("Eksik paket", "requests paketi kurulu değil.")
            return
        def worker():
            try:
                geo = requests.get(
                    "https://geocoding-api.open-meteo.com/v1/search",
                    params={"name": city, "count": 1, "language": "tr", "format": "json"},
                    timeout=15
                )
                geo.raise_for_status()
                results = geo.json().get("results", [])
                if not results:
                    raise ValueError("Şehir bulunamadı.")
                place = results[0]
                weather = requests.get(
                    "https://api.open-meteo.com/v1/forecast",
                    params={"latitude": place["latitude"], "longitude": place["longitude"],
                            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                            "timezone": "auto"},
                    timeout=15
                )
                weather.raise_for_status()
                current = weather.json().get("current", {})
                msg = (f"{place.get('name', city)}: {current.get('temperature_2m', '?')} °C, "
                       f"nem %{current.get('relative_humidity_2m', '?')}, "
                       f"rüzgâr {current.get('wind_speed_10m', '?')} km/sa.")
                self.root.after(0, lambda: self._append("HAVA DURUMU", msg))
            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("Hava durumu hatası", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def add_reminder(self):
        message = simpledialog.askstring("Hatırlatıcı", "Ne hatırlatılsın?")
        if not message:
            return
        minutes = simpledialog.askinteger("Hatırlatıcı", "Kaç dakika sonra?", minvalue=1, maxvalue=10080)
        if not minutes:
            return
        when = (datetime.now() + timedelta(minutes=minutes)).isoformat(timespec="seconds")
        with db_connect() as con:
            con.execute("INSERT INTO reminders(message, remind_at) VALUES(?,?)", (message, when))
        self._append("JARVIS", f"Hatırlatıcı kaydedildi: {message} ({minutes} dakika sonra)")

    def _check_reminders(self):
        now = datetime.now().isoformat(timespec="seconds")
        try:
            with db_connect() as con:
                rows = con.execute(
                    "SELECT id, message FROM reminders WHERE done=0 AND remind_at<=?", (now,)
                ).fetchall()
                for rid, msg in rows:
                    con.execute("UPDATE reminders SET done=1 WHERE id=?", (rid,))
                    self.root.after(0, lambda m=msg: messagebox.showinfo("JARVIS hatırlatıcı", m))
        except Exception:
            pass
        self.reminder_job = self.root.after(15000, self._check_reminders)

    def web_search(self):
        query = simpledialog.askstring("Web araması", "İnternette ne arayayım?")
        if query:
            url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
            webbrowser.open(url)
            self._append("JARVIS", f"Tarayıcıda arama açıldı: {query}")

    def open_program_dialog(self):
        allowed = {
            "not defteri": ["notepad.exe"],
            "hesap makinesi": ["calc.exe"],
            "paint": ["mspaint.exe"],
            "dosya gezgini": ["explorer.exe"],
        }
        choice = simpledialog.askstring(
            "Program aç",
            "Açılabilecek program: Not Defteri, Hesap Makinesi, Paint, Dosya Gezgini"
        )
        if not choice:
            return
        key = choice.strip().lower()
        if key not in allowed:
            messagebox.showwarning("İzin verilmeyen işlem", "Yalnızca listelenen programlar açılabilir.")
            return
        try:
            subprocess.Popen(allowed[key], shell=False)
            self._append("JARVIS", f"{choice} açıldı.")
        except Exception as exc:
            messagebox.showerror("Program açılamadı", str(exc))

    def clear_memory(self):
        if not messagebox.askyesno("Onay", "JARVIS konuşma hafızası silinsin mi?"):
            return
        with db_connect() as con:
            con.execute("DELETE FROM memory")
        self._append("JARVIS", "Konuşma hafızası temizlendi.")

    def on_close(self):
        if self.reminder_job:
            try:
                self.root.after_cancel(self.reminder_job)
            except Exception:
                pass
        self.root.destroy()


def main():
    db_connect().close()
    root = tk.Tk()
    JarvisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
