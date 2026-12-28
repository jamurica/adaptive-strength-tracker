# Backups

## Back up your database

`scripts/backup_db.py` copies your working database to a folder you choose. It uses the SQLite backup API, which is safe while the API is running.

- Each copy is named after the date and time, for example `ast-backup-20261221-201500.sqlite3`. An existing file is never replaced.
- A copy keeps its name only after `PRAGMA integrity_check` on it reports `ok`.
- `--keep 8` then deletes the oldest copies made by the script in that folder, so the newest eight remain. Other files in the folder are left alone.
- A backup holds your training data. Choose a folder outside the repository; the script refuses one inside it, except `.ast-local`.

```powershell
.\.venv\Scripts\python.exe scripts\backup_db.py --to D:\Backups\AST --keep 8
```

The script backs up the database of your settings (`AST_DATABASE_URL`, `.env` or `.ast-local/ast.sqlite3`), and `--database` names another file. To restore, stop the API, rename the current `.ast-local\ast.sqlite3` and copy a backup in its place under that name.

**Also keep a copy in a second place.** `scripts/offsite_backup.py` keeps checked copies in another folder (a second disk or a folder synchronized with a cloud) or in storage compatible with S3, deletes those older than 30 days but never the last good one, and restores the newest one to a new file with a full check. The [user guide](USER_GUIDE.md#keep-a-copy-in-a-second-place) has the steps and the commands for Task Scheduler.

### Weekly backup with Windows Task Scheduler

This task runs the script every Sunday at 20:00, or as soon as possible after a missed start, without a console window. Run it in PowerShell at the repository root, with your folder after `--to`:

```powershell
$repo = (Get-Location).Path
$action = New-ScheduledTaskAction -Execute "$repo\.venv\Scripts\pythonw.exe" `
  -Argument 'scripts\backup_db.py --to "D:\Backups\AST" --keep 8' -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 20:00
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName 'AST weekly database backup' -Action $action -Trigger $trigger -Settings $settings
```

The task runs under your account and only while you are signed in, so it needs no password.

- **Check it:** `Get-ScheduledTaskInfo -TaskName 'AST weekly database backup'`. `LastTaskResult` 0 means the last run succeeded, 267011 that it has not run yet, and `NextRunTime` shows the next run. To see the script's message after a failure, run the command above by hand.
- **Run it now:** `Start-ScheduledTask -TaskName 'AST weekly database backup'`.
- **Remove it:** `Unregister-ScheduledTask -TaskName 'AST weekly database backup' -Confirm:$false`. The copies stay in the folder.
