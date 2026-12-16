param(
    [Parameter(Mandatory = $true)][string] $Presentation,
    [Parameter(Mandatory = $true)][string] $Destination
)

$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $Presentation).Path
$output = [System.IO.Path]::GetFullPath($Destination)
$render = Join-Path $output 'slides'
[System.IO.Directory]::CreateDirectory($render) | Out-Null
$name = [System.IO.Path]::GetFileNameWithoutExtension($source)
$pdf = Join-Path $output ($name + '.pdf')

$app = New-Object -ComObject PowerPoint.Application
$document = $app.Presentations.Open($source, -1, 0, 0)
try {
    if ($document.Slides.Count -ne 16) {
        throw ('Nombre inattendu de diapositives ' + $document.Slides.Count)
    }
    $document.SaveAs($pdf, 32)
    for ($index = 1; $index -le $document.Slides.Count; $index++) {
        $file = Join-Path $render ('slide-{0:D2}.png' -f $index)
        $document.Slides.Item($index).Export($file, 'PNG', 1920, 1080)
    }
    Get-Item -LiteralPath $pdf | Select-Object FullName, Length
    '16 diapositives rendues à 1920 × 1080 par PowerPoint.'
}
finally {
    $document.Close()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($document)
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
