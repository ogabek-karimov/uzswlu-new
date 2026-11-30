# 3. Ruxsatlar: rollar, kirish turlari, 2FA

## Besh rol

| Rol | Kim | Nima qila oladi (qisqacha) |
|---|---|---|
| `superadmin` | texnik rahbar | hamma narsa: foydalanuvchilar, sozlamalar, statistika, kirish tarixi, faollik jurnali, yopiq murojaat fayllari |
| `editor` | kontent muharriri | postlar (yangilik/e’lon/tadbir), media |
| `faculty` | fakultet admini | **faqat o‘z fakulteti** (`scope`) va uning kafedralari; postlar (faqat o‘zinikini tahrirlaydi) |
| `pages` | sahifalar muharriri | statik sahifalar, hujjatlar, video, tezkor xizmatlar, postlar (faqat o‘zinikini) |
| `sdg` | BRM menejeri | faqat BRM (17 maqsad): matn, rasm, PDF hisobotlar |

**To‘liq jadval (har kolleksiya × har rol: o‘qish/yaratish/tahrirlash/o‘chirish)** koddan avtomatik yig‘iladi: [reference → Rol × kolleksiya](reference.md). Jadvalning manbasi — `backend/apps/panel/collections.py` (`access` va `rules`) va `globals_.py`.

Foydalanuvchi holati (`status`): `active`, `invited`, `disabled`. **`disabled` bo‘lsa tokenlari ham darhol ishlamay qoladi** — xodim ketganda eng tez yo‘l: Foydalanuvchilar → holatini «Yopilgan» qiling.

## Xodim kabinetidagi rollar (rolga asoslangan panel)

> **Kabinetda kim nima qiladi:** rolni **faqat superadmin** beradi — Foydalanuvchilar sahifasida hisob, rol va **HEMIS ID** (yangi hisob formasida yoki qatordagi «HEMIS» tugmasi). HEMIS’dagi lavozim (dekan, kafedra mudiri, o‘qituvchi) saytda **hech qanday rol bermaydi** — lavozim bo‘yicha avtomatik rol berish (`Role.hemis_role`, `User.hemis_auto`) `accounts.0011` bilan olib tashlangan; avval avtomatik yaratilgan hisoblar oddiy hisobga aylandi. HEMIS orqali **har qanday xodim kiradi**, lekin **rolsiz xodim faqat Dashboard’ni ko‘radi va qo‘shimcha KPI bo‘limi** (kpi.uzswlu.uz) — profil, rasm, hujjatlar, yangiliklar `403` (`code: no_role`). Rol egasi — rol bo‘limlari bo‘yicha to‘liq. `GET /api/me` javobida `hasRole`. Kod: `apps/hemis/access.py` (`account`, `cabinet_allowed`), `apps/api/staff_auth.py` (`IsStaff` — ko‘rish, `HasCabinetRole` — amallar).

Admin paneldagi rollardan **alohida**: saytdagi kabinetda (`/dashboard`) har xodim uchun rol **HEMIS lavozimidan avtomatik** aniqlanadi va unga mos panel chiqadi (`GET /api/me` javobida `role` va `panel`). Kod: `backend/apps/api/cabinet_roles.py`.

| Rol | Qanday aniqlanadi | Panelda nima |
|---|---|---|
| `dean` | lavozimi «Dekan» (o‘rinbosari/muovini emas) | fakultet ko‘rsatkichlari (talaba, o‘qituvchi, kafedra, yo‘nalish), kafedralar va ulardagi xodimlar soni, fakultet sahifasiga havola |
| `chair_head` | lavozimi «Kafedra mudiri» | kafedra xodimlari (sahifalariga havola bilan) |
| `teacher` | HEMIS xodim turi «12» (professor-o‘qituvchi) | shaxsiy sahifa havolasi (hujjatlar, ilmiy havolalar — kabinetning o‘zida) |
| `staff` | qolgan xodimlar | shaxsiy sahifa havolasi |
| `student` | HEMIS **talaba** kirishi ulanganda | hozircha «tez orada» (talaba OAuth hali ulanmagan) |

Bir necha lavozimda ishlasa, eng yuqorisi olinadi: `dean` > `chair_head` > `teacher` > `staff`. Rol **faqat ko‘rsatish uchun** — kabinetning ruxsati o‘zgarmaydi: har xodim faqat o‘z HEMIS ID'sini ko‘radi va o‘zgartiradi (`/api/me*`, IDOR yo‘q). Testlar: `tests/api/test_cabinet_roles.py`.

**Ruxsatlar — amallar va kutubxona.** Rolga har bo‘lim uchun **amallar** beriladi: `read` (ko‘rish), `create` (qo‘shish), `update` (tahrirlash), `delete` (o‘chirish) — masalan, yangilik qo‘sha va tahrirlay oladi, lekin o‘chira olmaydi. Yozish amallaridan biri ko‘rishni ham beradi. Server har so‘rovda aniq amalni tekshiradi (`roles.allows`), admin panel va kabinetdagi tugmalar ham shunga qarab chiqadi. **Ruxsat to‘plamlari** (admin → «Rollar va ruxsatlar» → «Ruxsat to‘plamlari» tabi, `/rollar?tab=toplamlar`; eski `/ruxsatlar` shu yerga yo‘naltiriladi; faqat superadmin): qayta ishlatiladigan ruxsat to‘plamlari (`PermissionSet`, `/api/cms/permission-sets`); rolga bir nechta to‘plam biriktiriladi — rolning yakuniy ruxsati = o‘z belgilari + to‘plamlar yig‘indisi (`Role.effective`). To‘plam o‘zgarsa — unga bog‘langan rollar ham darhol o‘zgaradi; o‘chirilsa — rollardan olib tashlanadi. `accounts.0012`: eski `'write'` → `[read, create, update, delete]` (hech kimning imkoniyati o‘zgarmadi). Eski yozuv (`'read'`/`'write'`) API’da hali qabul qilinadi.

**Yangi model qo‘shilganda.** Bo‘limlar ro‘yxati faqat backendda: `apps/accounts/roles.py` → `SECTIONS` (nomi, guruh) va `SECTION_PATHS` (admin sahifasi). Admin panel uni `/api/cms/users/me` javobidagi `sections` dan oladi — ruxsatlar jadvallari o‘zi yangilanadi. Yangi kolleksiya yoki global uchun ikki yo‘l: (1) rollarga beriladigan bo‘lsa — `SECTIONS` va `SECTION_PATHS` ga kalit qo‘shing va kolleksiyada `section = '<kalit>'` yozing; (2) faqat superadmin yozadigan bo‘lsa — slug’ini `roles.SUPER_ONLY` ga qo‘shing. Ikkalasi ham qilinmasa `tests/panel/test_sections_registry.py` xato beradi, ya’ni bo‘lim jimgina tushib qolmaydi.

**Rollar ro‘yxati.** Faqat **superadmin** tizim roli (hamma narsa; ruxsatlari qat’iy, o‘chirilmaydi — aks holda hech kim kira olmay qolishi mumkin). Qolgan hamma rol — Kontent muharriri, Sahifalar muharriri, BRM menejeri ham — oddiy rol: bo‘limlari bazada turadi, superadmin ularning **barcha ruxsatlarini o‘zgartiradi, olib tashlaydi yoki rolni butunlay o‘chiradi** (foydalanuvchisi bor rol o‘chirilmaydi). Fakultet admini, Dekan, Rektor, Kafedra mudiri va O‘qituvchi rollari `accounts.0009`/`0010` migratsiyalari bilan olib tashlangan (foydalanuvchisi borlari oddiy rol sifatida qoladi). Yangi rolni «Yangi rol» tugmasi bilan yaratasiz; har bir rol kartasida **tahrirlash belgisi** bor (Rollar sahifasi faqat superadmin uchun). Rolda «Boshqalarning yangilik, e’lon va tadbirlarini ham tahrirlay olsin» belgisi bor (tayyor holatda faqat Kontent muharririda); belgi bo‘lmasa rol faqat o‘zi yozganini o‘zgartiradi. Rol × kolleksiya jadvali (`reference.md`) — tayyor rollarning boshlang‘ich holati; haqiqiy ruxsat har doim rolning joriy bo‘limlari bilan belgilanadi. Foydalanuvchisi bor rolni ham o‘chirish mumkin: o‘sha foydalanuvchilar hisobini saqlaydi, lekin ruxsatsiz qoladi, to‘g‘ri kelgan yangi rolni superadmin beradi.

**HEMIS lavozimi → admin rol** (olib tashlangan, 2026-11-24 — endi rolni faqat superadmin beradi; quyidagi matn tarix uchun): shu lavozimdagi xodim HEMIS orqali admin panelga kirganda hisob parolsiz **o‘zi yaratiladi**, rol va fakultet doirasi (`User.scope`) HEMIS’dan olinadi va har kirishda yangilanadi. Qoidalar: bir HEMIS lavozimi faqat bitta rolga bog‘lanadi; tizim roliga (superadmin) berilmaydi; doira HEMIS’dan topilmasa doirali rol hech narsani o‘zgartira olmaydi; bog‘lanish olib tashlansa avtomatik hisoblar yopiladi (o‘zi qayta yoqilmaydi — superadmin yoqadi); qo‘lda yaratilgan (HEMIS ID biriktirilgan) hisoblar roli o‘zgarmaydi, faqat profil yangilanadi. Kabinetdagi «Admin panelga oçiş» tugmasi (`GET /api/me/admin-link`) 60 soniyalik **bir martalik** havola beradi (`/api/auth/hemis/handoff`). Saytning yuqoridagi profil menyusida (kirgan xodimga) **«Mening bölimlarim»** bloki chiqadi: rol nomi va rolga ruxsat etilgan bo‘limlar (tahrirlaş/köriş belgisi bilan); bo‘limga bosilsa admin panelning aynan o‘sha sahifasi ochiladi (havola yo‘naltirishi faqat `SECTION_PATHS` dagi ma’lum sahifalarga, boshqa manzilga emas). Testlar: `tests/hemis/test_admin_access.py`.

**Kabinetdan ma’lumot kiritish (saytning o‘zida).** Rolga bog‘langan xodim kabinetda «Yangiliklar menyusi» bo‘limini ko‘radi (yangilik, e’lon yoki tadbirga **yozish** ruxsati bo‘lsa): shu yerdan yozadi, tahrirlaydi, o‘chiradi, muqova suratini yuklaydi. Profil menyusidagi bo‘lim bosilganda ham shu bo‘lim ochiladi. Ruxsatlar admin paneldagi bilan **bir xil** (`/api/me/cms/*` panel kodini ishlatadi, `apps/panel/cabinet.py`): bo‘lim × o‘qish/yozish, fakultet doirasi, «faqat o‘zi yozgan postni tahrirlaydi». Ro‘yxatda sarlavha bo‘yicha qidiruv (4 tilda) va oy filtri bor: sayt proksisi `q`/`month` ni backend filtriga o‘giradi, boshqa `where` o‘tkazilmaydi. Hozircha faqat `posts` va muqova uchun `media` yuklash; qolgan bo‘limlar (media, fakultet, kafedra, xodimlar) admin panelda — profil menyusida ular admin panelga olib borishini bildiradigan belgi bilan chiqadi. Testlar: `tests/panel/test_cabinet_cms.py`.

**Kabinetdagi vazifalar** olib tashlangan (2026-11-24): ular HEMIS lavozimiga (dekan → mudirlar) tayanardi, kabinet esa endi faqat admin paneldagi rolga ochiq. `StaffTask` jadvali eski yozuvlar uchun saqlangan.

## Obyekt darajasidagi qoidalar (rol jadvalidan tashqari)

- **Fakultet admini** (`faculty`) faqat `User.scope` dagi fakultet va uning kafedralarini o‘zgartiradi; boshqasi `403`; kafedrani boshqa fakultetga ko‘chira olmaydi. **`scope` bo‘sh fakultet admini hech narsani o‘zgartira olmaydi** (xavfsiz sukut) — yangi `faculty` foydalanuvchi yaratganda `scope` ni to‘ldirishni unutmang.
- **Postlar**: `faculty` va `pages` faqat o‘zi yozganini tahrirlaydi/o‘chiradi/tiklaydi; `editor` va `superadmin` — hammasini.
- **Foydalanuvchilar**: `superadmin`dan boshqalar faqat o‘zini ko‘radi va o‘zgartiradi; rolini oshira olmaydi.
- **Oxirgi faol superadmin** rolini o‘zgartirib, hisobini yopib yoki o‘chirib bo‘lmaydi (`400`: «yagona faol superadmin») — panel egasiz qolmasin. Bosh panelda faol superadmin bitta bo‘lsa ogohlantirish chiqadi: ishonchli ikkinchi xodimga ham superadmin bering. Kod: `collections.py: Users.is_last_superadmin`.


## Kirish turlari (kim qanday kiradi)

| Tur | Kim uchun | Qanday | Muddat | Kod |
|---|---|---|---|---|
| Sessiya cookie | admin panel (brauzer) | `POST /api/cms/users/login` | 12 soat | `apps/panel/auth.py` |
| JWT (`Authorization: Bearer …`) | Swagger, Postman, skriptlar | shu login javobidagi `token` | `JWT_TTL_SECONDS` (8 soat) | `apps/panel/jwt.py` |
| `API_TOKEN` | **sayt serveri** (Nuxt) → ochiq API | `Authorization: Bearer <API_TOKEN>` | doimiy (almashtiriladi) | `apps/api/common.py` |
| Xodim sessiyasi | xodim kabineti (`/api/me*`) | HEMIS (my.gov) OAuth orqali | 12 soat | `apps/api/staff_auth.py`, `apps/hemis/views.py` |

Muhim tafsilotlar:

- Cookie bilan yozuvchi so‘rovlar (`POST/PATCH/DELETE`) `Origin` bo‘yicha tekshiriladi: admin panel manzili `TRUSTED_ORIGINS` da bo‘lishi shart. JWT bilan bu shart emas.
- **JWT bekor qilinadi**: `logout`, `refresh-token`, parol o‘zgarishi, hisob yopilishi (`RevokedToken`).
- **Kirishni bloklash**: 5 ta noto‘g‘ri parol → 15 daqiqa (mavjud bo‘lmagan loginlarga ham xuddi shunday — loginni topib bo‘lmaydi). Superadmin Foydalanuvchilar sahifasidan «Blokdan chiqarish» qiladi.
- `API_TOKEN` ni to‘xtovsiz almashtirish: `API_TOKEN=yangi,eski` → frontendni yangilang → `API_TOKEN=yangi`.
- Xodim kabineti tokenini sinash uchun yaratish: `python manage.py issue_staff_session <hemis_id>`.

## 2FA (ikki bosqichli tasdiq)

- Foydalanuvchi **Profil → «Ikki bosqichli tasdiq»** da yoqadi (Google/Microsoft Authenticator, 1Password …). 8 ta bir martalik zaxira kod beriladi.
- Yoqilgan bo‘lsa login ikki bosqichli: `POST /users/login` → `twoFactorRequired` + `challenge`; `POST /users/login/2fa` yakunlaydi. Kod xatolari ham 5 ta → blok; bir kod ikki marta ishlamaydi.
- **Majburiy qilish**: `backend/.env` → `REQUIRE_2FA_ROLES=superadmin,editor`. Bu rollar 2FA yoqmaguncha panel ma’lumotlariga kira olmaydi.
- **Telefon yo‘qolsa**: zaxira kod bilan kiring yoki superadmin Foydalanuvchilar sahifasidan foydalanuvchi uchun 2FA ni tiklaydi (`POST /users/2fa/reset`).
- HEMIS orqali kirishda TOTP so‘ralmaydi (HEMIS'ning o‘z autentifikatsiyasiga tayaniladi). Kod: `apps/panel/twofactor.py`.

## Ruxsatni qanday tekshirish

| Savol | Javob |
|---|---|
| «`editor` roli X ni qila oladimi?» | [reference](reference.md) jadvali; yoki Swagger → rol filtri (`?role=editor`) ([05-swagger](05-swagger.md)) |
| Avtomatik tekshiruv | `python manage.py test tests.security.test_role_matrix` — har rol × har amal Swagger tavsifi va haqiqiy javob bilan solishtiriladi |
| IDOR, fakultet doirasi, post egasi | `tests/security/test_access_control.py` |
| JWT va rol | `tests/security/test_jwt_roles.py`, `tests/security/test_auth.py` |

## Ruxsat o‘zgartirmoqchimisiz

1. `backend/apps/panel/collections.py` da kolleksiyaning `access` lug‘atini o‘zgartiring (obyekt qoidasi bo‘lsa — `can()`/`scope()` va `rules` matni).
2. Admin panelda sahifani ko‘rsatish/yashirish: `admin/src/router.ts` → `meta.roles` (bu faqat qulaylik; **haqiqiy himoya — backend**).
3. `cd backend && python manage.py test tests.security` va `python manage.py build_docs` (jadval yangilanadi).

Batafsil retsept: [12-qanday-qilaman](12-qanday-qilaman.md).
