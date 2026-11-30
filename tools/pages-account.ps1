param([switch]$Deploy, [string]$ArtifactDirectory, [string]$Revision)
$ErrorActionPreference = 'Stop'
$account = 'd6245c9ec7e30ac1d307ab88b80230e8'
$project = 'the-genius-song'
$credentialFile = 'C:\Ai Projects\AA\AA Codex\dashboard-worker\.cloudflare.local'
$cli = 'C:\Ai Projects\AA\AA Codex\dashboard-worker\node_modules\wrangler\bin\wrangler.js'
$names = @('CLOUDFLARE_ACCOUNT_ID','CLOUDFLARE_API_TOKEN','CLOUDFLARE_API_KEY','CLOUDFLARE_EMAIL','CLOUDFLARE_API_BASE_URL','CI','WRANGLER_SEND_METRICS')
$previous = @{}
foreach ($name in $names) { $previous[$name] = [Environment]::GetEnvironmentVariable($name,'Process') }
$locationBefore = Get-Location
try {
    & git -C (Split-Path $credentialFile) check-ignore -q .cloudflare.local
    if ($LASTEXITCODE -ne 0) { throw 'Project credential file must be ignored.' }
    $values = @{}
    foreach ($line in [IO.File]::ReadAllLines($credentialFile)) {
        if ($line -match '^\s*(CLOUDFLARE_ACCOUNT_ID|CLOUDFLARE_API_TOKEN)\s*=\s*(.+?)\s*$') { $values[$Matches[1]] = $Matches[2].Trim().Trim('"').Trim("'") }
    }
    if ($values['CLOUDFLARE_ACCOUNT_ID'] -ne $account -or -not $values['CLOUDFLARE_API_TOKEN']) { throw 'Project-scoped identity is missing or selects another account.' }
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name,$null,'Process') }
    $env:CLOUDFLARE_ACCOUNT_ID = $account
    $env:CLOUDFLARE_API_TOKEN = $values['CLOUDFLARE_API_TOKEN']
    $env:WRANGLER_SEND_METRICS = 'false'
    $env:CI = 'true'
    $values.Clear()
    try {
        $answer = Invoke-RestMethod -Uri "https://api.cloudflare.com/client/v4/accounts/$account/pages/projects/$project" -Method Get -Headers @{Authorization="Bearer $env:CLOUDFLARE_API_TOKEN"} -MaximumRedirection 0 -TimeoutSec 30
    } catch {
        $status = 0
        if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
        # Diagnose the selected identity without showing token values or provider payloads.
        $shape = [PSCustomObject]@{
            contains_whitespace = [bool]($env:CLOUDFLARE_API_TOKEN -match '\s')
            contains_non_ascii = [bool]($env:CLOUDFLARE_API_TOKEN -match '[^\x21-\x7e]')
            contains_bearer_prefix = [bool]($env:CLOUDFLARE_API_TOKEN -match '^Bearer\b')
            resembles_token_id_not_secret = [bool]($env:CLOUDFLARE_API_TOKEN -match '^[a-fA-F0-9]{32}$')
        }
        $tokenCheck = [PSCustomObject]@{http=0;status='unavailable'}
        try {
            $verified = Invoke-RestMethod -Uri 'https://api.cloudflare.com/client/v4/user/tokens/verify' -Method Get -Headers @{Authorization="Bearer $env:CLOUDFLARE_API_TOKEN"} -MaximumRedirection 0 -TimeoutSec 30
            $tokenCheck.http = 200
            if ($verified.result.status -in @('active','disabled','expired')) { $tokenCheck.status = $verified.result.status }
        } catch {
            if ($_.Exception.Response) { $tokenCheck.http = [int]$_.Exception.Response.StatusCode }
            $tokenCheck.status = 'rejected'
        }
        [PSCustomObject]@{token_shape=$shape;token_check=$tokenCheck;shared_login_used=$false} | ConvertTo-Json -Compress
        throw "Existing-project verification failed (HTTP $status). No upload performed; shared login was not used."
    }
    $p = $answer.result
    if (-not $answer.success -or $p.name -ne $project -or 'thegeniussong-usa.cc' -notin @($p.domains)) { throw 'Existing project/domain mismatch; upload refused.' }
    $sourceRevision = $p.canonical_deployment.deployment_trigger.metadata.commit_hash
    [PSCustomObject]@{project=$p.name;production_branch=$p.production_branch;domains=@($p.domains);source_owner=$p.source.config.owner;source_repository=$p.source.config.repo_name;current_commit=$sourceRevision;deployment_id=$p.canonical_deployment.id} | ConvertTo-Json -Compress
    if ($Deploy) {
        if ($p.source.config.owner -ne 'affiliate-auto' -or $p.source.config.repo_name -ne 'the-genius-song') { throw 'Production source repository mismatch.' }
        if (-not $p.production_branch -or -not $ArtifactDirectory -or $Revision -notmatch '^[a-f0-9]{40}$') { throw 'Verified artifact and full source revision are required.' }
        if (-not (Test-Path -LiteralPath (Join-Path $ArtifactDirectory 'functions\_middleware.js'))) { throw 'Complete artifact middleware missing.' }
        Set-Location -LiteralPath $ArtifactDirectory
        & node $cli pages deploy $ArtifactDirectory --project-name $project --branch $p.production_branch --commit-hash $Revision --commit-dirty=false
        if ($LASTEXITCODE -ne 0) { throw 'Upload did not return success. Inspect deployments before retrying; outcome may be uncertain.' }
    }
} finally {
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name,$previous[$name],'Process') }
    Set-Location -LiteralPath $locationBefore
}
