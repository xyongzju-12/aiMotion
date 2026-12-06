param(
    [switch]$ListVoices,
    [string]$Project
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
if ($ListVoices) {
    $speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
    try {
        $speaker.GetInstalledVoices() | ForEach-Object {
            [pscustomobject]@{ Name = $_.VoiceInfo.Name; Culture = $_.VoiceInfo.Culture.Name; Enabled = $_.Enabled }
        } | ConvertTo-Json
    } finally { $speaker.Dispose() }
    return
}
if (-not $Project) { throw 'Provide -Project or -ListVoices.' }
Add-Type -ReferencedAssemblies System.Speech -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Speech.Synthesis;
using System.Speech.AudioFormat;
public class NarrationWord {
    public int Char { get; set; }
    public double At { get; set; }
    public int Length { get; set; }
    public string Text { get; set; }
}
public class LocalNarration {
    public static NarrationWord[] Speak(string text, string voice, int rate, string path) {
        var words = new List<NarrationWord>();
        using (var speaker = new SpeechSynthesizer()) {
            speaker.SelectVoice(voice);
            speaker.Rate = rate;
            speaker.SetOutputToWaveFile(path, new SpeechAudioFormatInfo(16000, AudioBitsPerSample.Sixteen, AudioChannel.Mono));
            speaker.SpeakProgress += (sender, args) => words.Add(new NarrationWord {
                Char = args.CharacterPosition, At = args.AudioPosition.TotalSeconds,
                Length = args.CharacterCount, Text = args.Text
            });
            speaker.Speak(text);
        }
        return words.ToArray();
    }
}
'@
$root = (Resolve-Path -LiteralPath $Project).Path
$config = Get-Content -LiteralPath (Join-Path $root 'project.json') -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($language in $config.languages.PSObject.Properties.Name) {
    $options = $config.languages.$language
    if ($options.caption_only) {
        Write-Output ($language + ': caption-only edition; no synthetic voice claimed.')
        continue
    }
    foreach ($shot in $config.shots) {
        $directory = Join-Path $root ('audio/' + $language + '/' + $shot.id)
        $null = New-Item -ItemType Directory -Path $directory -Force
        $path = Join-Path $directory 'voice.wav'
        if (Test-Path -LiteralPath (Join-Path $directory 'voice.mp3')) { throw 'Unexpected MP3 alongside imported WAV.' }
        $words = [LocalNarration]::Speak($shot.narration.$language, $options.voice, [int]$options.local_rate, $path)
        @($words) | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $directory 'speech-events.json') -Encoding UTF8
        Write-Output ($language + '/' + $shot.id + ': generated offline WAV with ' + @($words).Count + ' speech events.')
    }
}