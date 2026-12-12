if (!(Test-Path .env)) { Copy-Item .env.example .env }
Set-Location backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.scripts_seed
Write-Host "Backend ready. Run: .\\.venv\\Scripts\\uvicorn.exe app.main:app --reload --port 8000"
Write-Host "Frontend: cd ..\\frontend; npm install; npm run dev"
