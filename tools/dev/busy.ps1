param([int]$Secs=50,[double]$Under=1.5)
# prints cores used by llama-server every 5 s; exit 0 as soon as two samples in a row are under $Under, 1 when time is up
$ok=0; $end=(Get-Date).AddSeconds($Secs)
do { $c={(Get-Process llama-server -ErrorAction SilentlyContinue | Measure-Object CPU -Sum).Sum}; $a=& $c; Start-Sleep 5; $v=[math]::Round(((& $c)-$a)/5,2); "$v"; if($v -lt $Under){$ok++}else{$ok=0}; if($ok -ge 2){exit 0} } while((Get-Date) -lt $end); exit 1
