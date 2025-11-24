# save as extract-secondary-audio.ps1
$OutDir = Join-Path -Path (Get-Location) -ChildPath "outputs"
if (-not (Test-Path $OutDir)) { New-Item -Path $OutDir -ItemType Directory | Out-Null }

$idx = 1
$pre = "bake_"
Get-ChildItem -Path . -Filter *.mkv -File | ForEach-Object {
    $file = $_.FullName
    Write-Host "Processing: $($_.Name)"
    $audioStreams = & ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$file" 2>$null
    $count = 0
    if ($audioStreams) { $count = ($audioStreams -split "`n" | Where-Object { $_ -ne "" }).Count }

    if ($count -ge 2) {
        $out = Join-Path $OutDir ("{0}{1}.wav" -f $pre, $idx)
        $ffmpegArgs = @("-i", "`"$file`"", "-map", "0:2", "-vn", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2", "`"$out`"")
        $proc = Start-Process -FilePath ffmpeg -ArgumentList $ffmpegArgs -NoNewWindow -Wait -PassThru
        if ($proc.ExitCode -eq 0) {
            Write-Host "Saved: $out"
            $idx++
        } else {
            Write-Warning "ffmpeg failed for $($_.Name)"
        }
    } else {
        Write-Warning "Skipped $($_.Name): audio tracks = $count"
    }
}
