help =
    Migrate bot — команды администратора:
    /status — состояние
    /gettext — текущий текст
    /settext <текст> — изменить текст
    /exclude list — список исключений
    /exclude add <id> — добавить
    /exclude del <id> — удалить

    Уведомление о подключении/отключении получает тот, кто подключает.
    Сначала нужно написать боту /start.
admin-only = Этот бот только для команд администратора.
status =
    Состояние:
    • подключений: { $connections }
    • исключений: { $excluded }
    • администраторы: { $admins }
    • длина текста: { $length } симв.
    • connections: { $details }
gettext-current =
    Текущий текст:

    { $text }
settext-usage = Использование: /settext новый текст здесь
settext-done =
    Текст обновлён:

    { $text }
exclude-list =
    Список исключений:
    { $items }
exclude-empty = • (пусто)
exclude-usage =
    Использование:
    /exclude list
    /exclude add <id>
    /exclude del <id>
exclude-not-a-number = ID должен быть целым числом.
exclude-added = Добавлено: `{ $id }`
exclude-exists = Уже есть: `{ $id }`
exclude-removed = Удалено: `{ $id }`
exclude-missing = Не найдено: `{ $id }`
