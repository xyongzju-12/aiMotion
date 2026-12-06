<#
.SYNOPSIS
    Renders the LXM18H STO concept-design submission markdown documents to
    standalone, print-ready HTML with rendered mermaid diagrams.

.DESCRIPTION
    Pipeline: markdown -> (mermaid fences swapped for placeholders) -> pandoc gfm
    -> HTML -> (placeholders restored as <pre class="mermaid"> nodes) -> styled,
    self-contained HTML.

    Mermaid is loaded from a CDN. If the CDN is unreachable (offline review), the
    diagram source degrades gracefully to a readable preformatted block instead of
    disappearing.

.NOTES
    Requires pandoc 3.x on PATH.
    Re-run after every document revision; the HTML is a derived artifact and is
    never edited by hand.
#>

[CmdletBinding()]
param(
    [string[]] $Path = @(
        'LXM18H_STO_SRS_FW_V3.0_submission.md',
        'LXM18H_STO_SC_FW_V3.0_submission.md'
    ),
    [string] $OutputDirectory = $PSScriptRoot
)

$ErrorActionPreference = 'Stop'

if (-not (Get-Command pandoc -ErrorAction SilentlyContinue)) {
    throw 'pandoc was not found on PATH. Install pandoc 3.x and retry.'
}

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$css = @'
:root{
  --ink:#1b1f24; --muted:#57606a; --line:#d5dae0; --soft:#f6f8fa;
  --accent:#0b5c8a; --warn:#8a4b0b; --bad:#a4232a;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; padding:0 0 6rem;
  font-family:"Segoe UI","Noto Sans",-apple-system,"Helvetica Neue",Arial,
              "Microsoft YaHei","PingFang SC",sans-serif;
  font-size:15px; line-height:1.62; color:var(--ink); background:#fff;
}
#wrap{max-width:1180px; margin:0 auto; padding:2.5rem 2.25rem}
h1,h2,h3,h4,h5,h6{line-height:1.28; margin:2.1em 0 .7em; font-weight:650}
h1{font-size:1.9rem; margin-top:0; padding-bottom:.4rem; border-bottom:3px solid var(--accent)}
h2{font-size:1.45rem; padding-bottom:.3rem; border-bottom:1px solid var(--line)}
h3{font-size:1.18rem; color:#123}
h4{font-size:1.02rem; color:var(--accent)}
h5,h6{font-size:.95rem; color:var(--muted)}
p{margin:.75em 0}
a{color:var(--accent); text-decoration:none}
a:hover{text-decoration:underline}
hr{border:0; border-top:1px solid var(--line); margin:2.4rem 0}
ul,ol{padding-left:1.5rem}
li{margin:.3em 0}
strong{font-weight:650}
del{color:var(--muted)}

code{
  font-family:"Cascadia Mono",Consolas,"Courier New",monospace;
  font-size:.875em; background:var(--soft); border:1px solid var(--line);
  border-radius:4px; padding:.08em .34em; white-space:nowrap;
}
pre{background:var(--soft); border:1px solid var(--line); border-radius:6px;
    padding:.9rem 1rem; overflow-x:auto}
pre code{background:none; border:0; padding:0; white-space:pre}

.tablewrap{overflow-x:auto; margin:1.1rem 0}
table{border-collapse:collapse; width:max-content; min-width:100%; font-size:.9rem}
th,td{border:1px solid var(--line); padding:.5rem .6rem; text-align:left;
      vertical-align:top}
th{background:#eef3f7; font-weight:650; white-space:nowrap}
tr:nth-child(even) td{background:#fbfcfd}

blockquote{
  margin:1.2rem 0; padding:.85rem 1.1rem;
  background:#fff8ec; border:1px solid #f0dcb8; border-left:5px solid var(--warn);
  border-radius:0 6px 6px 0;
}
blockquote > :first-child{margin-top:0}
blockquote > :last-child{margin-bottom:0}

/* mermaid: readable fallback before/without JS, plain canvas once rendered */
pre.mermaid{
  background:var(--soft); border:1px dashed var(--line); text-align:center;
  padding:1rem; margin:1.4rem 0; font-size:.82rem; color:var(--muted);
  white-space:pre; overflow-x:auto;
}
pre.mermaid[data-processed="true"]{
  background:#fff; border:1px solid var(--line); border-style:solid;
  color:inherit; white-space:normal; padding:1.2rem;
}
pre.mermaid svg{max-width:100%; height:auto}

#toc{
  background:var(--soft); border:1px solid var(--line); border-radius:8px;
  padding:1rem 1.4rem; margin:2rem 0 2.5rem; font-size:.9rem;
}
#toc::before{content:"Contents"; display:block; font-weight:650; font-size:1rem;
             margin-bottom:.5rem; color:var(--accent)}
#toc ul{list-style:none; padding-left:1.1rem; margin:.25rem 0}
#toc > ul{padding-left:0}
#toc li{margin:.15em 0}

.docnote{
  font-size:.8rem; color:var(--muted); border-top:1px solid var(--line);
  margin-top:3rem; padding-top:.8rem;
}

@media print{
  @page{size:A4; margin:16mm 12mm}
  body{font-size:10.5pt}
  #wrap{max-width:none; padding:0}
  a{color:var(--ink); text-decoration:none}
  .tablewrap{overflow:visible}
  table{width:100%; min-width:0; font-size:8.6pt; table-layout:fixed}
  th{white-space:normal}
  td,th{word-wrap:break-word; overflow-wrap:anywhere}
  h2,h3,h4{break-after:avoid; page-break-after:avoid}
  table,pre,blockquote,pre.mermaid,.tablewrap{break-inside:avoid; page-break-inside:avoid}
  #toc{break-after:page; page-break-after:always}
}
'@

$headInclude = @'
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
  mermaid.initialize({
    startOnLoad: true,
    theme: 'neutral',
    securityLevel: 'strict',
    maxTextSize: 500000,
    flowchart: { useMaxWidth: true },
    sequence:  { useMaxWidth: true }
  });
</script>
'@

$cssFile  = Join-Path $env:TEMP 'lxm18h-submission.css'
$headFile = Join-Path $env:TEMP 'lxm18h-submission-head.html'
[System.IO.File]::WriteAllText($cssFile,  $css,         $utf8NoBom)
[System.IO.File]::WriteAllText($headFile, $headInclude, $utf8NoBom)

foreach ($rel in $Path) {

    $src = if ([System.IO.Path]::IsPathRooted($rel)) { $rel } else { Join-Path $PSScriptRoot $rel }
    if (-not (Test-Path -LiteralPath $src)) { throw "Source not found: $src" }

    $srcItem  = Get-Item -LiteralPath $src
    $markdown = [System.IO.File]::ReadAllText($srcItem.FullName)

    # --- 1. lift the mermaid fences out so pandoc never touches them -----------
    $diagrams = New-Object System.Collections.Generic.List[string]
    $lifted = [regex]::Replace(
        $markdown,
        '(?ms)^```mermaid[ \t]*\r?$\r?\n(.*?)\r?\n```[ \t]*\r?$',
        {
            param($m)
            $diagrams.Add($m.Groups[1].Value)
            "`r`nLXMMERMAIDNODE{0:D4}`r`n" -f ($diagrams.Count - 1)
        })

    $tmpMd = Join-Path $env:TEMP ($srcItem.BaseName + '.render.md')
    [System.IO.File]::WriteAllText($tmpMd, $lifted, $utf8NoBom)

    # --- 2. pandoc ------------------------------------------------------------
    $title = ($markdown -split "`r?`n" | Where-Object { $_ -match '^#\s+\S' } |
              Select-Object -First 1) -replace '^#\s+', ''
    if ([string]::IsNullOrWhiteSpace($title)) { $title = $srcItem.BaseName }

    $tmpHtml = Join-Path $env:TEMP ($srcItem.BaseName + '.render.html')

    & pandoc $tmpMd `
        --from=gfm `
        --to=html5 `
        --standalone `
        --toc --toc-depth=3 `
        --css=$cssFile `
        --embed-resources `
        --include-in-header=$headFile `
        --metadata "title=$title" `
        --metadata "lang=en" `
        --output=$tmpHtml
    if ($LASTEXITCODE -ne 0) { throw "pandoc failed for $($srcItem.Name) (exit $LASTEXITCODE)" }

    $html = [System.IO.File]::ReadAllText($tmpHtml)

    # --- 3. put the diagrams back as mermaid nodes ----------------------------
    $html = [regex]::Replace($html, '<p>LXMMERMAIDNODE(\d{4})</p>', {
        param($m)
        $body = $diagrams[[int]$m.Groups[1].Value]
        $body = $body.Replace('&', '&amp;').Replace('<', '&lt;').Replace('>', '&gt;')
        '<pre class="mermaid">' + $body + '</pre>'
    })

    # --- 4. wrap + stamp ------------------------------------------------------
    $html = $html -replace '<table>', '<div class="tablewrap"><table>'
    $html = $html -replace '</table>', '</table></div>'

    $stamp = (Get-Date).ToString('yyyy-MM-dd HH:mm')
    $note  = '<div class="docnote">Rendered from <code>' + $srcItem.Name +
             '</code> on ' + $stamp + ' — derived artifact, not a controlled document. ' +
             'The markdown source governs. Diagrams require the mermaid runtime; where it ' +
             'is unavailable the diagram source is shown instead.</div>'

    $html = $html -replace '(?s)<body([^>]*)>', '<body$1><div id="wrap">'
    $html = $html -replace '(?s)</body>', ($note + '</div></body>')

    $outFile = Join-Path $OutputDirectory ($srcItem.BaseName + '.html')
    [System.IO.File]::WriteAllText($outFile, $html, $utf8NoBom)

    Remove-Item -LiteralPath $tmpMd, $tmpHtml -ErrorAction SilentlyContinue

    [pscustomobject]@{
        Source   = $srcItem.Name
        Output   = Split-Path $outFile -Leaf
        Diagrams = $diagrams.Count
        SizeKB   = [math]::Round((Get-Item -LiteralPath $outFile).Length / 1KB, 1)
    }
}

Remove-Item -LiteralPath $cssFile, $headFile -ErrorAction SilentlyContinue