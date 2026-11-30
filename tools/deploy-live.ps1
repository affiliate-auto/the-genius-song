param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$previousLocation = Get-Location
function Run-Git([string[]]$Arguments) {
    $result = & git @Arguments
    if ($LASTEXITCODE -ne 0) { throw 'Git verification failed.' }
    return ($result | Out-String).Trim()
}
try {
    Set-Location -LiteralPath $root
    $remote = Run-Git @('remote','get-url','origin')
    if ($remote -ne 'https://github.com/affiliate-auto/the-genius-song.git') { throw 'Wrong source repository.' }
    if (Run-Git @('status','--porcelain')) { throw 'Commit and back up all release changes before uploading.' }
    $branch = Run-Git @('branch','--show-current')
    if (-not $branch -or $branch -in @('main','master')) { throw 'A backed-up feature branch is required; no Git main push is permitted.' }
    $revision = Run-Git @('rev-parse','HEAD')
    $remoteRevision = Run-Git @('ls-remote','origin',"refs/heads/$branch")
    if (($remoteRevision -split '\s+')[0] -ne $revision) { throw 'Source revision is not backed up.' }
    & python -X utf8 (Join-Path $PSScriptRoot 'check_release.py') $root --live
    if ($LASTEXITCODE -ne 0) { throw 'Source/live-body preflight failed; no upload.' }
    if ($CheckOnly) { Write-Host 'Complete source preflight passed. No credentials read and no upload.'; return }
    # This fixed-scope helper privately loads only the project credential file.
    & (Join-Path $PSScriptRoot 'pages-account.ps1')
    $releaseRoot = Join-Path $root '.releases'
    New-Item -ItemType Directory -Path $releaseRoot -Force | Out-Null
    $artifactParent = Join-Path $releaseRoot ([Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $artifactParent | Out-Null
    $files = @(& git -c core.quotepath=false ls-files)
    if ($LASTEXITCODE -ne 0) { throw 'Tracked file enumeration failed.' }
    if ($files | Where-Object { $_ -match '(^|/)(\.env[^/]*|\.cloudflare[^/]*|[^/]*\.(pem|key))$' }) { throw 'Tracked credential path detected; release refused.' }
    $public = @($files | Where-Object { $_ -notmatch '^(\.github/|tools/|tests/|CONTEXT\.md$|AGENTS\.md$|SEO-REPORT\.md$|\.gitignore$)' })
    $archive = Join-Path $artifactParent 'release.zip'
    $site = Join-Path $artifactParent 'site'
    & git archive --format=zip "--output=$archive" HEAD -- @public
    if ($LASTEXITCODE -ne 0) { throw 'Tracked release archive failed.' }
    Expand-Archive -LiteralPath $archive -DestinationPath $site
    & python -X utf8 (Join-Path $PSScriptRoot 'check_release.py') $site --live
    if ($LASTEXITCODE -ne 0) { throw 'Artifact preflight failed; no upload.' }
    $outcome = 'Upload outcome unknown; inspect Cloudflare before retrying.'
    $uploadError = $null
    try {
        & (Join-Path $PSScriptRoot 'pages-account.ps1') -Deploy -ArtifactDirectory $site -Revision $revision
        & python -X utf8 (Join-Path $PSScriptRoot 'check_release.py') $root --verify-published
        if ($LASTEXITCODE -eq 0) { $outcome = 'Upload returned success and published metadata/body verification passed.' }
        else { $outcome = 'Upload returned success but published verification failed. Do not automatically re-upload.'; $uploadError = $outcome }
    } catch { $uploadError = $_; $outcome = 'Upload failed or outcome is uncertain; inspect Cloudflare before any retry.' }
    $stamp = [TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow,'India Standard Time').ToString('yyyy-MM-dd HH:mm:ss')
    [IO.File]::AppendAllText((Join-Path $root 'CONTEXT.md'), "`n## $stamp IST - PC release attempt`n- Source revision: $revision.`n- Outcome: $outcome`n- Artifact retained at: $site.`n", (New-Object Text.UTF8Encoding($false)))
    Set-Location -LiteralPath $root
    $null = Run-Git @('add','--','CONTEXT.md')
    $null = Run-Git @('commit','-m','Record Pages release result [skip ci]')
    $null = Run-Git @('push','origin',"HEAD:refs/heads/$branch")
    if ($uploadError) { throw $uploadError }
    Write-Host $outcome
} finally { Set-Location -LiteralPath $previousLocation }
