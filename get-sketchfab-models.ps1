# Downloads the chosen Sketchfab models. It asks for your API key, uses it once, and does not save it.
$ErrorActionPreference = 'Stop'
$models = @(
    @{ id = '20f9af9b8a404d5cb022ac6fe87f21f5'; name = 'car_pack'; title = 'Generic passenger car pack' }
)
$secret = Read-Host 'Paste your Sketchfab API key (it stays hidden)' -AsSecureString
$head = @{ Authorization = 'Token ' + (New-Object System.Net.NetworkCredential('', $secret)).Password }
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
foreach ($m in $models) {
    $folder = Join-Path $PSScriptRoot "assets\models\sketchfab\$($m.name)"
    New-Item -ItemType Directory -Force $folder | Out-Null
    $info = Invoke-RestMethod "https://api.sketchfab.com/v3/models/$($m.id)" -Headers $head
    $link = (Invoke-RestMethod "https://api.sketchfab.com/v3/models/$($m.id)/download" -Headers $head).gltf
    Write-Host "$($m.title): $([math]::Round($link.size / 1MB, 1)) MB, license $($info.license.label), by $($info.user.displayName)"
    Invoke-WebRequest $link.url -OutFile (Join-Path $folder 'model.zip') -UseBasicParsing
    "$($info.name) by $($info.user.displayName), $($info.license.label), $($info.viewerUrl)" | Set-Content (Join-Path $folder 'credit.txt') -Encoding utf8
}
Remove-Variable head, secret
Write-Host 'Done. You can go back to the chat.' -ForegroundColor Green
