help =
    Migrate bot — admin commands:
    /status — status
    /gettext — current text
    /settext <text> — change the text
    /exclude list — exclusion list
    /exclude add <id> — add
    /exclude del <id> — remove

    The connect/disconnect notice goes to whoever connects.
    You must have sent /start to the bot first.
admin-only = This bot only accepts admin commands.
status =
    Status:
    • connections: { $connections }
    • excluded: { $excluded }
    • admins: { $admins }
    • text length: { $length } characters
    • connections: { $details }
gettext-current =
    Current text:

    { $text }
settext-usage = Usage: /settext new text goes here
settext-done =
    Text updated:

    { $text }
exclude-list =
    Exclusion list:
    { $items }
exclude-empty = • (empty)
exclude-usage =
    Usage:
    /exclude list
    /exclude add <id>
    /exclude del <id>
exclude-not-a-number = The ID must be a whole number.
exclude-added = Added: `{ $id }`
exclude-exists = Already there: `{ $id }`
exclude-removed = Removed: `{ $id }`
exclude-missing = Not found: `{ $id }`
