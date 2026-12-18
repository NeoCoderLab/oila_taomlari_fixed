14
# Oila Taomlari — Django SaaS demo

Restoranlar uchun ko‘p-tenantli boshqaruv paneli va onlayn buyurtma prototipi.

## Talablar
- Python 3.10 yoki yangiroq
- Birinchi o‘rnatishda internet (Django va kutubxonalarni o‘rnatish uchun)
- PyCharm yoki terminal

## PyCharm'da ishga tushirish
1. ZIP'ni oching va ichidagi `oila_taomlari` papkasini PyCharm'da oching.
2. Python 3.10+ interpreter tanlang.
3. `main.py` faylini ochib Run bosing (yoki `Oila Taomlari` run configuration).
4. Brauzerda `http://127.0.0.1:8000/` manzilini oching.

`main.py` kerakli kutubxonalarni tekshiradi, migratsiyalarni bajaradi, SaaS demo ma’lumotlarini yaratadi va serverni ishga tushiradi. Birinchi ishga tushishda internet kerak.

## Terminaldan ishga tushirish
Linux/macOS:
```bash
./run.sh
```
Windows:
```bat
run.bat
```
Yoki mavjud virtual muhitda:
```bash
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

**Muhim:** `python manage.py runserver` endi serverdan oldin migratsiyalarni avtomatik bajaradi va demo ma'lumotlarini tayyorlaydi. Shu sabab `django_session` jadvali yo'qligi sababli yuzaga keladigan `OperationalError: no such table: django_session` xatosi bartaraf etiladi.

## Manzillar
- Sayt: http://127.0.0.1:8000/
- SaaS kabineti: http://127.0.0.1:8000/saas/
- Django admin: http://127.0.0.1:8000/admin/
- Demo restoran menyusi: http://127.0.0.1:8000/saas/r/oila-demo/

Demo login: `demo_owner`  
Demo parol: `Demo12345!`

Server portini o‘zgartirish:
```bash
PORT=8001 python main.py
```

## MVP funksiyalari
- Ro‘yxatdan o‘tish va restoran yaratish.
- Restoranlar bo‘yicha tenant-scoped boshqaruv.
- Menyu kategoriyalari, mahsulotlar va porsiya qoldig‘i.
- Filiallarni boshqarish va tarif bo‘yicha filial limiti.
- Ommaviy menyu va buyurtma berish.
- Minimal buyurtma: 50 000 so‘m.
- Zaxira yetarli bo‘lmasa buyurtmani rad etish; zaxira tugaganda mahsulotni yashirish.
- Buyurtma statuslari va rolga qarab status o‘zgartirish.
- Django admin va REST API.

## Test va tekshiruv
```bash
python manage.py check
python manage.py test
```

## Muhim cheklovlar
Bu — ishlaydigan MVP/prototip, to‘liq tijoriy SaaS emas. Click/Payme haqiqiy to‘lovlari, real vaqt kuryer GPS, ingredient ombori, avtomatik billing va production monitoring ulanmagan. Click/Payme hozircha real pul qabul qilmaydi. Internetga chiqarishdan oldin kuchli `DJANGO_SECRET_KEY`, `DEBUG=0`, HTTPS, maxfiy demo parollarni almashtirish, backup va production server sozlamalari zarur.

Lokal baza SQLite. PostgreSQL uchun `requirements-postgresql.txt` va `.env` sozlamalaridan foydalaning.

## Agar `no such table: django_session` xatosi chiqsa
Serverni to'xtating (`Ctrl+C`) va loyiha papkasida quyidagini bajaring:
```bash
python manage.py migrate --noinput
python manage.py seed_saas --demo
python manage.py runserver 127.0.0.1:8000
```
Yoki Linux'da `./fix_database.sh`, Windows'da `fix_database.bat` faylini ishga tushiring. `manage.py runserver` ham migratsiyalarni avtomatik tekshiradi.
