#!/usr/bin/env pwsh
param([string]$ProjectPath = ".", [switch]$SkipPrompts)
$ErrorActionPreference = "Continue"

Write-Host ""
Write-Host "========================================"
Write-Host " Multi-Agent System Deploy Script"
Write-Host "========================================"
Write-Host ""

if ($ProjectPath -ne ".") { Set-Location $ProjectPath }
Write-Host "Project: $(Get-Location)"

Write-Host "[1/6] Prerequisites check..."
try { node --version 2>$null | Select-Object -First 1 } catch { "Node.js: MISSING" }

Write-Host "[2/6] Package check..."
foreach ($name in @("chromadb", "sentence-transformers")) {
    $check = pip show $name 2>$null
    if ($check) { Write-Host "- $name OK" } else { Write-Host "- $name INSTALL ME" }
}

Write-Host "[3/6] Directories..."
foreach ($dir in @(".chroma_db", ".embedding_cache", ".opencode/tools")) {
    if (!(Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null; Write-Host "- Created $dir" }
}

Write-Host "[4/6] Environment..."
if (!(Test-Path ".env")) {
    @"
LM_STUDIO_BASE_URL=http://192.168.0.110:1234/v1
AUTO_AGENT_LM_STUDIO_API_KEY=sk-lm-youtube
AGENTS_RAG_MODEL=all-MiniLM-L6-v2
"@ | Out-File -FilePath ".env" -Encoding UTF8
    Write-Host "- Created .env (EDIT REQUIRED)"
}

Write-Host "[5/6] LM Studio..."
try { Invoke-RestMethod -Uri "http://192.168.0.110:1234/v1/models" -ErrorAction SilentlyContinue | Out-Null; Write-Host "- Server OK" } catch { Write-Host "- Server NOT RUNNING" }

Write-Host "[6/6] RAG module..."
try { python -c "from agents.rag.embeddings import EmbeddingService" 2>$null; Write-Host "- RAG OK" } catch { Write-Host "- RAG CHECK FAILED" }

Write-Host ""
Write-Host "DONE - Run: opencode"
if (!$SkipPrompts) { Read-Host "Press Enter..." }