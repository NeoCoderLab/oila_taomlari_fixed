# TEXNIK TOPSHIRIQ (TZ)
## “Oila taomlari” kafesi — yetkazib berish buyurtmalari

### 1. Loyiha maqsadi va muammo
Kafe buyurtmalarini markazlashgan holda qayd etish va kuzatish. Telegram yozishmalarida buyurtma yo‘qolishi yoki manzil xato yozilishi muammosini kamaytirish; mijoz, oshxona va kuryer o‘rtasidagi jarayonni shaffof qilish.

### 2. Foydalanuvchi rollari va huquqlari
| Rol | Huquqlar |
|---|---|
| Customer | Menyu ko‘rish, savatni boshqarish, buyurtma berish, o‘z buyurtmalarini kuzatish |
| Kitchen | Buyurtmani qabul qilish, tayyorlash va tayyor statusiga o‘tkazish |
| Courier | Tayyor buyurtmani olib ketish va yetkazilgan deb belgilash |
| Admin | Mahsulot/kategoriyalarni boshqarish, barcha buyurtmalarni nazorat qilish |

### 3. Functional requirements / User stories
- Mijoz sifatida mavjud taomlar menyusini ko‘rishni xohlayman.
- Mijoz sifatida taomlarni savatga qo‘shish, miqdorini o‘zgartirish va o‘chirishni xohlayman.
- Mijoz sifatida manzil va telefonimni kiritib buyurtma berishni xohlayman.
- Mijoz sifatida naqd, Click yoki Payme usulini tanlashni xohlayman.
- Mijoz sifatida buyurtmam holatini ko‘rishni xohlayman.
- Oshxona xodimi sifatida buyurtmani qabul qilish va tayyorlash bosqichlarini belgilashni xohlayman.
- Kuryer sifatida olib ketish va yetkazish holatini yangilashni xohlayman.
- Admin sifatida mavjud bo‘lmagan taomni vaqtincha yashirishni xohlayman.

### 4. Ma’lumotlar modeli
| Entity | Maydonlar va bog‘lanishlar |
|---|---|
| User | Django auth user: username, password, email |
| Profile | user (1:1), phone, role |
| Category | name, description, is_active |
| Product | category (FK), name, description, price, is_available |
| Cart | user (1:1) |
| CartItem | cart (FK), product (FK), quantity; cart+product unique |
| Order | user (FK), address, latitude, longitude, phone, total_price, status, payment_method, payment_status, courier, timestamps |
| OrderItem | order (FK), product (FK), product_name va unit_price snapshot, quantity |

### 5. API endpointlar
| Method | Endpoint | Vazifasi |
|---|---|---|
| GET | `/api/categories/` | Faol kategoriyalar |
| GET | `/api/products/` | Mavjud mahsulotlar |
| GET | `/api/cart/` | Joriy savat |
| POST | `/api/cart/items/` | Savatga mahsulot qo‘shish |
| PATCH, DELETE | `/api/cart/items/{id}/` | Savat elementini yangilash/o‘chirish |
| GET, POST | `/api/orders/` | Buyurtmalarni ko‘rish/yaratish |
| GET | `/api/orders/{id}/` | Buyurtma tafsiloti |
| PATCH | `/api/orders/{id}/status/` | Ruxsat etilgan status o‘tishi |

### 6. Biznes qoidalari va cheklovlar
1. Minimal buyurtma qiymati 50 000 so‘m.
2. Mavjud bo‘lmagan mahsulot buyurtma qilinmaydi.
3. Miqdor 1 yoki undan katta bo‘lishi kerak.
4. Narx serverdagi Product.price orqali hisoblanadi; mijoz yuborgan narxga ishonilmaydi.
5. Buyurtma yaratilganda OrderItem mahsulot nomi va narxini snapshot sifatida saqlaydi.
6. Manzil va telefon majburiy.
7. Status ketma-ketligi: `pending → accepted → preparing → ready → picked_up → delivered`.
8. Oshxona faqat `accepted/preparing/ready`, kuryer faqat `picked_up/delivered` bosqichlarini boshqaradi.
9. Bekor qilish faqat yangi `pending` buyurtma uchun admin tomonidan amalga oshiriladi.
10. Mijoz faqat o‘z savati va buyurtmalariga kira oladi.

### 7. MVP chegarasi
**MVP:** menyu, savat, buyurtma, manzil/telefon, to‘lov usulini qayd qilish, buyurtma holatlari, admin, oshxona/kuryer paneli, REST API, migrations, seed data.

**Keyingi versiya:** haqiqiy Click/Payme merchant tranzaksiyasi, SMS/push xabarnoma, real GPS kuzatuv, avtomatik kuryer taqsimlash, Telegram bot. Bu funksiyalar tashqi provayder va maxsus ruxsat/kalitlarni talab qiladi.

### 8. Texnologiyalar va tanlov sababi
- Python + Django: ORM, autentifikatsiya va tayyor admin.
- Django REST Framework: REST API.
- SQLite: lokal demo va tez ishga tushirish; keyinchalik PostgreSQL.
- HTML/CSS: mobilga mos server-rendered frontend.
- Git/GitHub: versiya nazorati va topshirish.

### 9. Buyurtmachiga aniqlashtiruvchi savollar
1. Buyurtma faqat sayt orqali bo‘ladimi yoki Telegram bot ham kerakmi?
2. Click/Payme haqiqiy to‘lov integratsiyasimi yoki MVP’da usulni qayd etish yetarlimi?
3. Yetkazib berish narxi doimiymi yoki masofaga qarab hisoblanadimi?
4. Kuryerni admin tayinlaydimi yoki tizim avtomatik taqsimlaydimi?
5. Mijoz buyurtmani qaysi statusgacha bekor qila oladi?
6. Mahsulot qoldig‘i dona hisobida yuritiladimi yoki faqat mavjud/mavjud emas belgisi yetarlimi?
7. Lokatsiya majburiymi yoki matnli manzil yetarlimi?

### Qabul qilish mezonlari
- Mijoz ro‘yxatdan o‘tib, tizimga kira oladi.
- Mijoz mavjud menyudan taomni savatga qo‘shadi.
- 50 000 so‘mdan past buyurtma server tomonidan rad etiladi.
- Mavjud bo‘lmagan taom buyurtma qilinmaydi.
- Buyurtma va narx snapshot’i bazaga yoziladi.
- Oshxona va kuryer faqat ruxsat etilgan statuslarni o‘zgartira oladi.
- Mijoz boshqa foydalanuvchining buyurtmasini ko‘ra olmaydi.

## Qo‘shimcha talablar: oshxona takliflari va porsiya zaxirasi

1. Oshxona xodimi yangi taom taklifini nomi, kategoriyasi, tavsifi, ixtiyoriy rasm havolasi va tayyorlangan porsiyalar soni bilan yuboradi.
2. Taklif administrator tasdig‘igacha mijozlar menyusida ko‘rinmaydi.
3. Administrator taklifni tasdiqlashda sotuv narxini belgilaydi. Tasdiqlangach taom belgilangan boshlang‘ich porsiya zaxirasi bilan menyuga qo‘shiladi. Administrator taklifni rad etishi ham mumkin.
4. Oshxona mavjud taom uchun yangi tayyorlangan porsiyalar sonini kiritib zaxirani oshiradi.
5. Zaxira 0 ga tushganda taom avtomatik ravishda mijozlar menyusidan yashiriladi. Oshxona zaxirani qayta to‘ldirganda taom yana menyuda ko‘rinadi.
6. Bitta mijoz bitta buyurtmada jami ko‘pi bilan 50 porsiya buyurtma qilishi mumkin. Buyurtma miqdori mavjud zaxiradan ham oshmasligi kerak.
7. Buyurtma muvaffaqiyatli yaratilganda porsiyalar soni zaxiradan kamayadi. Yangi buyurtma bekor qilinganda zaxira qaytariladi.
8. Zaxira va miqdor tekshiruvlari faqat brauzerda emas, backend xizmatlari va REST API orqali ham bajariladi.
