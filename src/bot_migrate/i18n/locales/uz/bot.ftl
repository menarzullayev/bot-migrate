help =
    Migrate bot — admin buyruqlari:
    /status — holat
    /gettext — joriy matn
    /settext <matn> — matnni o‘zgartirish
    /exclude list — exclude ro‘yxati
    /exclude add <id> — qo‘shish
    /exclude del <id> — olib tashlash

    Ulanish/uzilish xabari: kim ulasa — o‘shanga yuboriladi.
    Oldin botga /start yozgan bo‘lishingiz kerak.
admin-only = Bu bot faqat admin buyruqlari uchun.
status =
    Holat:
    • ulanishlar: { $connections }
    • exclude: { $excluded } ta
    • adminlar: { $admins }
    • matn uzunligi: { $length } belgi
    • connections: { $details }
gettext-current =
    Joriy matn:

    { $text }
settext-usage = Ishlatish: /settext yangi matn shu yerda
settext-done =
    Matn yangilandi:

    { $text }
exclude-list =
    Exclude ro‘yxati:
    { $items }
exclude-empty = • (bo‘sh)
exclude-usage =
    Ishlatish:
    /exclude list
    /exclude add <id>
    /exclude del <id>
exclude-not-a-number = ID butun son bo‘lishi kerak.
exclude-added = Qo‘shildi: `{ $id }`
exclude-exists = Allaqachon bor: `{ $id }`
exclude-removed = Olib tashlandi: `{ $id }`
exclude-missing = Topilmadi: `{ $id }`
