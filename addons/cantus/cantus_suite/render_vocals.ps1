param(
  [Parameter(Mandatory=$true)][string]$ProjectJsonPath,
  [string]$OutJsPath = "c:\Users\<user>\OneDrive\Desktop\latin\cantus_suite\js\vocal_pack.js"
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech

$proj = Get-Content -Path $ProjectJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
$sections = $proj.song.sections

$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)

function Invoke-SynthesizeLine {
  param(
    [string]$VoiceName,
    [string]$PhoneticText,
    [string]$Rate,
    [string]$Pitch
  )
  $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
  try {
    try { $synth.SelectVoice($VoiceName) } catch {}
    $ms = New-Object System.IO.MemoryStream
    $synth.SetOutputToAudioStream($ms, $fmt)
    $escaped = [System.Security.SecurityElement]::Escape($PhoneticText)
    $ssml = "<speak version='1.0' xml:lang='en-US'><prosody rate='$Rate' pitch='$Pitch'>$escaped</prosody></speak>"
    $synth.SpeakSsml($ssml)
    $synth.SetOutputToNull()
    return $ms.ToArray()
  }
  finally {
    $synth.Dispose()
  }
}

function Build-MonoWavBytes {
  param([byte[]]$PcmBytes, [int]$SampleRate = 16000)
  $dataLen = $PcmBytes.Length
  $out = New-Object byte[] (44 + $dataLen)
  $ms = New-Object System.IO.MemoryStream($out, $true)
  $bw = New-Object System.IO.BinaryWriter($ms)
  $bw.Write([System.Text.Encoding]::ASCII.GetBytes("RIFF"))
  $bw.Write([uint32](36 + $dataLen))
  $bw.Write([System.Text.Encoding]::ASCII.GetBytes("WAVE"))
  $bw.Write([System.Text.Encoding]::ASCII.GetBytes("fmt "))
  $bw.Write([uint32]16)
  $bw.Write([uint16]1)
  $bw.Write([uint16]1)
  $bw.Write([uint32]$SampleRate)
  $bw.Write([uint32]($SampleRate * 2))
  $bw.Write([uint16]2)
  $bw.Write([uint16]16)
  $bw.Write([System.Text.Encoding]::ASCII.GetBytes("data"))
  $bw.Write([uint32]$dataLen)
  $bw.Write($PcmBytes)
  $bw.Flush()
  $bw.Dispose()
  $ms.Dispose()
  return $out
}

function Mix-PcmStreams {
  param([byte[]]$PcmA, [byte[]]$PcmB)
  $len = [Math]::Max($PcmA.Length, $PcmB.Length)
  if ($len % 2 -ne 0) { $len-- }
  $out = New-Object byte[] $len
  for ($i = 0; $i -lt $len; $i += 2) {
    $s1 = if ($i + 1 -lt $PcmA.Length) { [BitConverter]::ToInt16($PcmA, $i) } else { 0 }
    $s2 = if ($i + 1 -lt $PcmB.Length) { [BitConverter]::ToInt16($PcmB, $i) } else { 0 }
    $mix = [int](($s1 * 0.62) + ($s2 * 0.48))
    if ($mix -gt 32767) { $mix = 32767 }
    elseif ($mix -lt -32768) { $mix = -32768 }
    $b = [BitConverter]::GetBytes([int16]$mix)
    $out[$i] = $b[0]
    $out[$i + 1] = $b[1]
  }
  return $out
}

$clips = [ordered]@{}
foreach ($sec in $sections) {
  $lineIdx = 0
  foreach ($line in $sec.lines) {
    $key = "$($sec.id)_$lineIdx"
    $text = if ($line.speechPhonetic) { $line.speechPhonetic } elseif ($line.pron) { $line.pron } else { $line.la }
    $isChorus = ($sec.id -eq "prechorus" -or $sec.id -eq "chorus" -or $sec.id -eq "chorus2")
    if ($isChorus) {
      $pcmDavid = Invoke-SynthesizeLine -VoiceName "Microsoft David Desktop" -PhoneticText $text -Rate "-10%" -Pitch "-3%"
      $pcmZira  = Invoke-SynthesizeLine -VoiceName "Microsoft Zira Desktop"  -PhoneticText $text -Rate "-10%" -Pitch "+2%"
      $pcmMix   = Mix-PcmStreams -PcmA $pcmDavid -PcmB $pcmZira
      $wavBytes = Build-MonoWavBytes -PcmBytes $pcmMix
    } else {
      $pcmDavid = Invoke-SynthesizeLine -VoiceName "Microsoft David Desktop" -PhoneticText $text -Rate "-12%" -Pitch "-4%"
      $wavBytes = Build-MonoWavBytes -PcmBytes $pcmDavid
    }
    $clips[$key] = [Convert]::ToBase64String($wavBytes)
    $lineIdx++
  }
}

$jsonMap = $clips | ConvertTo-Json -Compress
$jsContent = @"
/* ==========================================================================
   Cantus Codex — Preloaded Real Latin Vocal Clips ($($clips.Count) lines)
   ========================================================================== */
(function (root) {
  "use strict";
  var Suite = (root.CantusSuite = root.CantusSuite || {});
  Suite.PRELOADED_VOCAL_CLIPS = $jsonMap;
})(window);
"@
Set-Content -Path $OutJsPath -Value $jsContent -Encoding UTF8
Write-Output "VOCAL_PACK_READY: $($clips.Count) lines -> $OutJsPath"
