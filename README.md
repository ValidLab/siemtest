# SIEM Test Companion

MVP for a Rapid7-like incident companion workflow.

Current scope:

- `mock/` - local Rapid7-like incident page.
- `extension/` - Chrome/Edge extension that injects an Outlook draft button into the mock page.
- `backend/` - early FastAPI/SQLite companion backend scaffold for the next stage.

## Run Mock Page

```powershell
python -m http.server 8080 -d mock
```

Open:

```text
http://localhost:8080
```

## Load Extension

1. Open `chrome://extensions/`.
2. Enable `Developer mode`.
3. Click `Load unpacked`.
4. Select the `extension` directory.
5. Reload `http://localhost:8080`.

The page has no Outlook button by itself. The extension injects `Открыть письмо в Outlook` into the incident actions block.

## Optional Backend

```powershell
cd backend
.\run.ps1
```

The backend is not required for the current one-button extension MVP.
