"""PyCharm uchun bir tugmali ishga tushirish fayli."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def ensure_dependencies() -> None:
    if importlib.util.find_spec("django") is None:
        print("Django topilmadi. Kerakli paketlar avtomatik o'rnatilmoqda...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    missing = any(importlib.util.find_spec(name) is None for name in ("rest_framework", "dotenv"))
    if missing:
        print("Loyiha kutubxonalari tekshirilmoqda va o'rnatilmoqda...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(BASE_DIR / "requirements.txt")])


def main() -> None:
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        example = BASE_DIR / ".env.example"
        if example.exists():
            env_file.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
    ensure_dependencies()
    import django
    django.setup()
    from django.core.management import call_command

    port = os.getenv("PORT", "8000")
    if not port.isdigit() or not 1 <= int(port) <= 65535:
        raise SystemExit("PORT qiymati 1–65535 oralig'idagi raqam bo'lishi kerak.")

    print("\n=== OILA TAOMLARI | SaaS ===")
    print("1/3 Ma'lumotlar bazasi migratsiyalari...")
    call_command("migrate", interactive=False)
    print("2/3 Demo restoran va tariflar tayyorlanmoqda...")
    call_command("seed_saas", demo=True)
    print("\n3/3 Server ishga tushmoqda...")
    print(f"Sayt:       http://127.0.0.1:{port}/")
    print(f"SaaS panel: http://127.0.0.1:{port}/saas/")
    print(f"Admin:      http://127.0.0.1:{port}/admin/")
    print("Demo login: demo_owner | Demo12345!")
    print("Serverni to'xtatish: PyCharm oynasida Stop (qizil kvadrat).\n")
    call_command("runserver", f"127.0.0.1:{port}", use_reloader=False)


if __name__ == "__main__":
    main()
