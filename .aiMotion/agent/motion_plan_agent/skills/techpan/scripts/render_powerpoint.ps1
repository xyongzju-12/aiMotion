param(
    [Parameter(Mandatory=$true)][string]$InputPath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
$deckPath = (Resolve-Path -LiteralPath $InputPath).Path
$renderPath = [IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Path $renderPath -Force | Out-Null
$app = New-Object -ComObject PowerPoint.Application
$qa = @()
try {
    $deck = $app.Presentations.Open($deckPath, -1, 0, 0)
    try {
        for ($i = 1; $i -le $deck.Slides.Count; $i++) {
            $slide = $deck.Slides.Item($i)
            $slide.Export((Join-Path $renderPath ('slide-{0:D2}.png' -f $i)), 'PNG', 2000, 1125)
            foreach ($shape in $slide.Shapes) {
                if ($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                    $frame = $shape.TextFrame2
                    $available = $shape.Height - $frame.MarginTop - $frame.MarginBottom
                    if ($frame.TextRange.BoundHeight -gt ($available + 1.5)) {
                        $qa += [pscustomobject]@{slide=$i; shape=$shape.Name; issue='text-height-overflow'; bound_height=$frame.TextRange.BoundHeight; available_height=$available}
                    }
                }
            }
        }
        $deck.SaveCopyAs((Join-Path $renderPath 'cards.pdf'), 32)
        $result = [pscustomobject]@{renderer='Microsoft PowerPoint'; slides=$deck.Slides.Count; overflow_findings=@($qa); visual_review='inspect PNGs separately'}
        $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $renderPath 'render-validation.json') -Encoding UTF8
        $result | ConvertTo-Json -Depth 5
    } finally { $deck.Close() }
} finally { $app.Quit() }
