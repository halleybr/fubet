# Footy Oracle → Oracle Hub sync script
# Copies ML outputs into the Oracle Hub + pushes to GitHub

$mlOutputs = "C:\Users\Danny\Documents\GitHub\golden-betopia\shared\ml_outputs"
$hubOutputs = "C:\Users\Danny\oracle-hub\oracle_outputs"

Write-Host "Syncing predictions to Oracle Hub..."

Copy-Item -Force "$mlOutputs\predictions.json" "$hubOutputs\predictions.json"
Copy-Item -Force "$mlOutputs\golden_bets.json" "$hubOutputs\golden_bets.json"
Copy-Item -Force "$mlOutputs\value_bets.json" "$hubOutputs\value_bets.json"

Write-Host "Files copied. Committing to GitHub..."

Set-Location "C:\Users\Danny\oracle-hub"

git add -A
git commit -m "Update ML outputs $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
git push

Write-Host "Oracle Hub updated successfully!"

