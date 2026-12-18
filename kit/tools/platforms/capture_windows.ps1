# Used by windows.py: capture_windows.ps1 <process id> <frames> <ms between frames> <folder>
# Photographs the client area of a window, even when it is covered. Prints one "<milliseconds> <png path>" line per frame.
param([int]$ProcessId, [int]$Frames, [int]$EveryMs, [string]$Folder)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class Win {
  public struct Rect { public int L, T, R, B; }
  public struct Pt { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out Rect r);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out Rect r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref Pt p);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[Win]::SetProcessDPIAware() | Out-Null

$h = (Get-Process -Id $ProcessId).MainWindowHandle
if ($h -eq [IntPtr]::Zero) { throw 'that program is running but has no window yet' }
$client = New-Object Win+Rect; $whole = New-Object Win+Rect; $origin = New-Object Win+Pt
[Win]::GetClientRect($h, [ref]$client) | Out-Null
[Win]::GetWindowRect($h, [ref]$whole) | Out-Null
[Win]::ClientToScreen($h, [ref]$origin) | Out-Null
if ($client.R -le 0 -or $client.B -le 0) { throw 'the window has no visible area (is it minimised?)' }

# the window is drawn title bar and all, so draw it whole and cut the client area out
$area = New-Object System.Drawing.Rectangle(($origin.X - $whole.L), ($origin.Y - $whole.T), $client.R, $client.B)
$RENDER_FULL_CONTENT = 2         # without this a Direct3D window comes out black
$clock = [Diagnostics.Stopwatch]::StartNew()
$shots = @(for ($i = 0; $i -lt $Frames; $i++) {
  $due = $i * $EveryMs - $clock.ElapsedMilliseconds
  if ($due -gt 0) { Start-Sleep -Milliseconds $due }
  $at = $clock.ElapsedMilliseconds
  $bmp = New-Object System.Drawing.Bitmap(($whole.R - $whole.L), ($whole.B - $whole.T))
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $dc = $g.GetHdc()
  $ok = [Win]::PrintWindow($h, $dc, $RENDER_FULL_CONTENT)
  $g.ReleaseHdc($dc); $g.Dispose()
  if (-not $ok) { throw 'the window could not be captured. Exclusive fullscreen cannot be: switch the game to windowed' }
  @{ At = $at; Image = $bmp }
})
for ($i = 0; $i -lt $shots.Count; $i++) {        # saved afterwards, so that writing files does not slow the burst down
  $path = Join-Path $Folder "$i.png"
  $shots[$i].Image.Clone($area, $shots[$i].Image.PixelFormat).Save($path)
  Write-Output "$($shots[$i].At) $path"
}
