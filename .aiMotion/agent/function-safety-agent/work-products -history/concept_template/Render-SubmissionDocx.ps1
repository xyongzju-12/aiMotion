<#
.SYNOPSIS
    Renders the STO concept design submission markdown files to Word (.docx),
    styled consistently with the controlled hardware documents
    SMG-IACH-F-084 / SMG-IACH-F-085.

.DESCRIPTION
    For each source document:
      1. a pandoc reference template is built from the corresponding HW .docx, so that
         page setup, fonts, heading styles, the Schneider header and the footer match;
      2. every ```mermaid fence is lifted out and rendered to a PNG with mermaid-cli (mmdc);
      3. the fence is replaced by an image reference sized to fit the Word text column;
      4. pandoc converts the resulting markdown to .docx with a table of contents.

    Diagram PNGs are written to .\docx_assets\ and are kept, so the .docx can be
    regenerated without re-rendering.

    Requires: pandoc, and mermaid-cli (mmdc) on PATH.
#>

[CmdletBinding()]
param(
    [string] $Pandoc      = "$env:LOCALAPPDATA\Pandoc\pandoc.exe",
    [string] $AssetDir    = 'docx_assets',
    [double] $MaxWidthCm  = 17.0,
    [switch] $SkipDiagrams
)

$ErrorActionPreference = 'Stop'
Microsoft.PowerShell.Management\Set-Location -Path $PSScriptRoot
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.IO.Compression.FileSystem

$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

if (-not (Test-Path -LiteralPath $Pandoc)) {
    $resolved = Get-Command pandoc -ErrorAction SilentlyContinue
    if (-not $resolved) { throw "pandoc not found at '$Pandoc' and not on PATH." }
    $Pandoc = $resolved.Source
}

$mmdc = Get-Command mmdc -ErrorAction SilentlyContinue
if (-not $mmdc -and -not $SkipDiagrams) {
    throw "mermaid-cli (mmdc) not found on PATH. Re-run with -SkipDiagrams to emit diagrams as code blocks."
}

if (-not (Test-Path -LiteralPath $AssetDir)) {
    New-Item -ItemType Directory -Path $AssetDir | Out-Null
}

# ---------------------------------------------------------------- zip helpers

function Read-ZipText {
    param($Archive, [string] $Name)
    $e = $Archive.GetEntry($Name)
    if (-not $e) { return $null }
    $s = New-Object System.IO.StreamReader($e.Open(), [System.Text.Encoding]::UTF8)
    try { $s.ReadToEnd() } finally { $s.Dispose() }
}

function Read-ZipBytes {
    param($Archive, [string] $Name)
    $e = $Archive.GetEntry($Name)
    if (-not $e) { return $null }
    $ms = New-Object System.IO.MemoryStream
    $s = $e.Open()
    try { $s.CopyTo($ms) } finally { $s.Dispose() }
    $ms.ToArray()
}

function Add-ZipBytes {
    param($Archive, [string] $Name, [byte[]] $Bytes)
    $e = $Archive.CreateEntry($Name, [System.IO.Compression.CompressionLevel]::Optimal)
    $s = $e.Open()
    try { $s.Write($Bytes, 0, $Bytes.Length) } finally { $s.Dispose() }
}

function Add-ZipText {
    param($Archive, [string] $Name, [string] $Text)
    Add-ZipBytes -Archive $Archive -Name $Name -Bytes $utf8NoBom.GetBytes($Text)
}

# Replaces the content of every <w:t> element whose text matches exactly.
function Set-RunText {
    param([string] $Xml, [object[]] $Map)
    foreach ($pair in $Map) {
        $replacement = $pair[1]
        $pattern = '(?<=<w:t[^>]*>)' + [regex]::Escape($pair[0]) + '(?=</w:t>)'
        $Xml = [regex]::Replace($Xml, $pattern, { param($m) $replacement })
    }
    $Xml
}

# ------------------------------------------------- pandoc default style sheet
# pandoc's own reference.docx carries the styles it emits (Table, Compact,
# Source Code, Image Caption, ...). The HW documents do not define them, so they
# are merged into the template; an HW definition always wins on a name clash.

$probeMd   = Join-Path $env:TEMP 'lxm18h_style_probe.md'
$probeDocx = Join-Path $env:TEMP 'lxm18h_style_probe.docx'
[System.IO.File]::WriteAllText($probeMd, "# H`r`n`r`n| a | b |`r`n|---|---|`r`n| 1 | 2 |`r`n", $utf8NoBom)
& $Pandoc $probeMd --from=gfm --to=docx --standalone --output=$probeDocx
if ($LASTEXITCODE -ne 0) { throw "pandoc style probe failed (exit $LASTEXITCODE)." }

$probeZip = [System.IO.Compression.ZipFile]::OpenRead($probeDocx)
try { $pandocStyles = Read-ZipText $probeZip 'word/styles.xml' } finally { $probeZip.Dispose() }
Remove-Item -LiteralPath $probeMd, $probeDocx -Force

# --------------------------------------------------------- template generator

function New-ReferenceTemplate {
    param(
        [string]   $HwDocx,       # controlled HW document supplying the look
        [string]   $TemplatePath, # template to write
        [object[]] $HeaderMap,    # ordered <w:t> substitutions for the header
        [object[]] $FooterMap     # ordered <w:t> substitutions for the footer
    )

    $src = [System.IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $HwDocx).Path)
    try {
        $headerXml    = Set-RunText (Read-ZipText $src 'word/header1.xml') $HeaderMap
        $footerXml    = Set-RunText (Read-ZipText $src 'word/footer1.xml') $FooterMap
        $headerRels   = Read-ZipText $src 'word/_rels/header1.xml.rels'
        $stylesXml    = Read-ZipText $src 'word/styles.xml'
        $numberingXml = Read-ZipText $src 'word/numbering.xml'
        $settingsXml  = Read-ZipText $src 'word/settings.xml'
        $fontTableXml = Read-ZipText $src 'word/fontTable.xml'
        $webSetXml    = Read-ZipText $src 'word/webSettings.xml'
        $themeXml     = Read-ZipText $src 'word/theme/theme1.xml'
        $documentXml  = Read-ZipText $src 'word/document.xml'

        # the only media kept is whatever the header references (the Schneider logo)
        $logoTarget = [regex]::Match($headerRels, 'Target="(media/[^"]+)"').Groups[1].Value
        $logoBytes  = Read-ZipBytes $src ('word/' + $logoTarget)
        $logoExt    = [System.IO.Path]::GetExtension($logoTarget).TrimStart('.').ToLower()
    }
    finally { $src.Dispose() }

    # -- merge the pandoc style set, skipping anything the HW document already defines
    $haveId = @{}
    foreach ($m in [regex]::Matches($stylesXml, 'w:styleId="([^"]+)"')) { $haveId[$m.Groups[1].Value] = $true }
    $haveName = @{}
    foreach ($m in [regex]::Matches($stylesXml, '<w:name w:val="([^"]+)"')) { $haveName[$m.Groups[1].Value.ToLower()] = $true }

    $added = New-Object System.Text.StringBuilder
    $addedCount = 0
    foreach ($m in [regex]::Matches($pandocStyles, '<w:style\b[^>]*/>|<w:style\b[\s\S]*?</w:style>')) {
        $blk = $m.Value
        $id  = [regex]::Match($blk, 'w:styleId="([^"]+)"').Groups[1].Value
        $nm  = [regex]::Match($blk, '<w:name w:val="([^"]+)"').Groups[1].Value
        if ($id -and $haveId.ContainsKey($id))              { continue }
        if ($nm -and $haveName.ContainsKey($nm.ToLower()))  { continue }
        [void]$added.Append($blk)
        $addedCount++
    }
    $stylesXml = $stylesXml.Replace('</w:styles>', $added.ToString() + '</w:styles>')

    # -- page setup taken verbatim from the HW document, with fixed header/footer ids
    $sectMatches = [regex]::Matches($documentXml, '<w:sectPr[\s\S]*?</w:sectPr>')
    $sect = $sectMatches[$sectMatches.Count - 1].Value
    $sect = [regex]::Replace($sect, '<w:headerReference[^>]*/>', '')
    $sect = [regex]::Replace($sect, '<w:footerReference[^>]*/>', '')
    $sect = [regex]::Replace($sect, '<w:titlePg[^>]*/>', '')
    $sect = [regex]::Replace($sect, '^<w:sectPr[^>]*>',
        '<w:sectPr><w:headerReference w:type="default" r:id="rId12"/><w:footerReference w:type="default" r:id="rId13"/>')

    # an attached template would dangle once the relationships are rebuilt
    $settingsXml = [regex]::Replace($settingsXml, '<w:attachedTemplate[^>]*/>', '')

    $wns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' +
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    $docNew = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
              "<w:document $wns><w:body><w:p/>$sect</w:body></w:document>"

    $ct = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
          '<Default Extension="xml" ContentType="application/xml"/>' +
          "<Default Extension=`"$logoExt`" ContentType=`"image/$logoExt`"/>" +
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>' +
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>' +
          '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>' +
          '<Override PartName="/word/webSettings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.webSettings+xml"/>' +
          '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>' +
          '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>' +
          '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>' +
          '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>' +
          '<Override PartName="/word/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>' +
          '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>' +
          '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>' +
          '</Types>'

    $rootRels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>' +
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>' +
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>' +
        '</Relationships>'

    $docRels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' +
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>' +
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/webSettings" Target="webSettings.xml"/>' +
        '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable" Target="fontTable.xml"/>' +
        '<Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>' +
        '<Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>' +
        '<Relationship Id="rId12" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>' +
        '<Relationship Id="rId13" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>' +
        '</Relationships>'

    $core = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" ' +
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">' +
        '<dc:creator>Schneider Electric</dc:creator><cp:lastModifiedBy>Schneider Electric</cp:lastModifiedBy>' +
        '</cp:coreProperties>'

    $app = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" ' +
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">' +
        '<Application>Microsoft Office Word</Application></Properties>'

    if (Test-Path -LiteralPath $TemplatePath) { Remove-Item -LiteralPath $TemplatePath -Force }
    $zip = [System.IO.Compression.ZipFile]::Open(
        [System.IO.Path]::GetFullPath((Join-Path (Get-Location).Path $TemplatePath)), 'Create')
    try {
        Add-ZipText  $zip '[Content_Types].xml'          $ct
        Add-ZipText  $zip '_rels/.rels'                  $rootRels
        Add-ZipText  $zip 'docProps/core.xml'            $core
        Add-ZipText  $zip 'docProps/app.xml'             $app
        Add-ZipText  $zip 'word/document.xml'            $docNew
        Add-ZipText  $zip 'word/_rels/document.xml.rels' $docRels
        Add-ZipText  $zip 'word/styles.xml'              $stylesXml
        Add-ZipText  $zip 'word/numbering.xml'           $numberingXml
        Add-ZipText  $zip 'word/settings.xml'            $settingsXml
        Add-ZipText  $zip 'word/fontTable.xml'           $fontTableXml
        Add-ZipText  $zip 'word/webSettings.xml'         $webSetXml
        Add-ZipText  $zip 'word/theme/theme1.xml'        $themeXml
        Add-ZipText  $zip 'word/header1.xml'             $headerXml
        Add-ZipText  $zip 'word/footer1.xml'             $footerXml
        Add-ZipText  $zip 'word/_rels/header1.xml.rels'  $headerRels
        Add-ZipBytes $zip ('word/' + $logoTarget)        $logoBytes
    }
    finally { $zip.Dispose() }

    $addedCount
}

# ------------------------------------------------------------------ documents

$documents = @(
    @{
        Md        = 'LXM18H_STO_SRS_FW_V2.0_release.md'
        HwDocx    = 'SMG-IACH-F-085_LXM18H_SRS_HW_V1.2_2026.0731.docx'
        Template  = 'docx_assets\reference_SRS.docx'
        HeaderMap = @( @('LXM18H S', 'LXM18H STO SRS FW V2.0'), @('RS', '') )
        FooterMap = @( @('SRS', 'LXM18H_STO_SRS_FW_V2.0_release.docx'), @('_IEC 61508-1.doc', '') )
    },
    @{
        Md        = 'LXM18H_STO_SC_FW_V2.0_release.md'
        HwDocx    = 'SMG-IACH-F-084_LXM18H_SC_HW_V1.2_2026.0802.docx'
        Template  = 'docx_assets\reference_SC.docx'
        HeaderMap = @( @('LXM18H Safety ', 'LXM18H STO SC FW V2.0'), @('Concept ', '') )
        FooterMap = @( @('Safety', 'LXM18H_STO_SC_FW_V2.0_release.docx'), @('Concept', ''), @('_IEC 61508-1.doc', '') )
    }
)

# End-of-line anchors in .NET Multiline mode match before the newline, i.e. after
# the CR, so both fences must allow an optional \r before the anchor.
$fencePattern = '(?ms)^```mermaid[ \t]*\r?$\r?\n(.*?)\r?\n```[ \t]*\r?$'

$report = foreach ($doc in $documents) {

    $src = $doc.Md
    if (-not (Test-Path -LiteralPath $src))        { throw "Source not found: $src" }
    if (-not (Test-Path -LiteralPath $doc.HwDocx)) { throw "HW reference not found: $($doc.HwDocx)" }

    $stylesAdded = New-ReferenceTemplate -HwDocx $doc.HwDocx -TemplatePath $doc.Template `
                                         -HeaderMap $doc.HeaderMap -FooterMap $doc.FooterMap

    $stem = [System.IO.Path]::GetFileNameWithoutExtension($src)

    # PowerShell 5.1 Get-Content falls back to the ANSI code page for BOM-less files,
    # which corrupts every em dash and middle dot. Always decode explicitly as UTF-8.
    $text = [System.IO.File]::ReadAllText((Resolve-Path -LiteralPath $src).Path, $utf8NoBom)
    $index = 0

    $evaluator = {
        param($match)

        $script:index++
        $n    = $script:index
        $body = $match.Groups[1].Value

        if ($SkipDiagrams) {
            return "``````text`r`n$body`r`n``````"
        }

        $mmd = Join-Path $AssetDir ("{0}_fig{1:D2}.mmd" -f $stem, $n)
        $png = Join-Path $AssetDir ("{0}_fig{1:D2}.png" -f $stem, $n)

        [System.IO.File]::WriteAllText(
            [System.IO.Path]::GetFullPath((Join-Path (Get-Location).Path $mmd)),
            $body, $utf8NoBom)

        & mmdc -i $mmd -o $png -t neutral -b white -s 2 --quiet 2>&1 | Out-Null

        if (-not (Test-Path -LiteralPath $png)) {
            Write-Warning "mmdc failed for $stem figure $n - emitting the source as a code block."
            return "``````text`r`n$body`r`n``````"
        }

        # mmdc was run at scale 2, so the logical CSS width is half the pixel width.
        $img = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $png).Path)
        try   { $widthPx = $img.Width }
        finally { $img.Dispose() }

        $cm = [math]::Round(($widthPx / 2.0 / 96.0) * 2.54, 2)
        if ($cm -gt $MaxWidthCm) { $cm = $MaxWidthCm }

        $rel = ($png -replace '\\', '/')
        return "![]($rel){width=${cm}cm}"
    }

    $converted = [regex]::Replace($text, $fencePattern, $evaluator)

    $tmp = Join-Path $env:TEMP ("$stem.docxsrc.md")
    [System.IO.File]::WriteAllText($tmp, $converted, $utf8NoBom)

    $out = "$stem.docx"
    if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force }

    & $Pandoc $tmp `
        --from=gfm+tex_math_dollars `
        --to=docx `
        --standalone `
        --toc `
        --toc-depth=3 `
        --resource-path=. `
        --reference-doc=$($doc.Template) `
        --output=$out

    if ($LASTEXITCODE -ne 0) { throw "pandoc failed for $src (exit $LASTEXITCODE)." }
    Remove-Item -LiteralPath $tmp -Force

    [pscustomobject]@{
        Source      = $src
        Output      = $out
        StyleSource = $doc.HwDocx
        StylesAdded = $stylesAdded
        Diagrams    = $index
        KB          = [math]::Round((Get-Item -LiteralPath $out).Length / 1KB, 1)
    }
}

$report