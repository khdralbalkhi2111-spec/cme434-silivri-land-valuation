# Commit YOUR part of the project under YOUR own name (the brief asks for a commit history
# that shows every member's contribution). Run it from the project folder:
#   powershell -ExecutionPolicy Bypass -File tools\commit_my_part.ps1
# It asks who you are, stages only your files and commits them with your name and email.
# Use the email of your GitHub account so the commit is linked to your profile.

$parts = @{
  "mohammed" = @{
    name  = "Mohammed Al-Kubaisi"
    files = @("gee", "data/layers/rasters", "data/layers/imagery", "report/gee_run_notes.md")
    msg   = "Add Google Earth Engine script, Sentinel-2 RGB image and feature rasters"
  }
  "ahmad" = @{
    name  = "Ahmad Khedar"
    files = @("data/processed", "outputs/moran.json", "outputs/lisa_map.png", "outputs/lisa_clusters.gpkg")
    msg   = "Add spatial regression dataset, data dictionary and Moran's I / LISA results"
  }
  "ibrahim" = @{
    name  = "Ibrahim Lihebi"
    files = @("scripts/04_train_models.py", "scripts/05_predict_grid.py", "src/modeling.py", "src/grid.py",
              ".streamlit", "app", "models", "outputs")
    msg   = "Add model training, value map, trained models and Streamlit web GIS"
  }
}

$who = (Read-Host "Who are you? (mohammed / ahmad / ibrahim)").Trim().ToLower()
if (-not $parts.ContainsKey($who)) { Write-Host "Unknown name: $who"; exit 1 }
$p = $parts[$who]
$email = (Read-Host "Your GitHub email for $($p.name)").Trim()
if ($email -notmatch "@") { Write-Host "That does not look like an email."; exit 1 }

git add -- $p.files
$staged = git diff --cached --name-only
if (-not $staged) { Write-Host "Nothing new to commit for $($p.name)."; exit 0 }
Write-Host "Files to commit for $($p.name):"; $staged | ForEach-Object { Write-Host "  $_" }
$ok = (Read-Host "Commit these? (y/n)").Trim().ToLower()
if ($ok -ne "y") { git reset -q; Write-Host "Cancelled, nothing committed."; exit 0 }
git -c "user.name=$($p.name)" -c "user.email=$email" commit -m $p.msg
Write-Host "Done. Push with: git push"
