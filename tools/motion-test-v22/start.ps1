$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
# Embedded EXE evaluates this script, so PSScriptRoot may be empty.
# Its launcher supplies the extracted payload directory via SF_PATCH_ROOT.
$root=@($env:SF_PATCH_ROOT,$PSScriptRoot,(Get-Location).Path)|Where-Object{$_ -and (Test-Path -LiteralPath (Join-Path $_ 'server.py')) -and (Test-Path -LiteralPath (Join-Path $_ 'index.html'))}|Select-Object -First 1
if(!$root){[Windows.Forms.MessageBox]::Show('Không tìm thấy thư mục công cụ đã giải nén (server.py/index.html). Hãy giải nén ZIP rồi chạy START-MOTION-TEST.cmd.','Motion Studio Test')|Out-Null;exit 1}
$data=Join-Path $env:LOCALAPPDATA 'SceneForge-Motion-Test-V22'
[IO.Directory]::CreateDirectory($data)|Out-Null
$mutex=New-Object Threading.Mutex($false,'Local\SceneForgeMotionTestV22')
if(!$mutex.WaitOne(0)){
 try{
  $instance=Get-Content -LiteralPath (Join-Path $data 'tool-instance.json') -Raw|ConvertFrom-Json
  $port=[int]$instance.port
  if($port -lt 1 -or $port -gt 65535){throw 'Cổng test cũ không hợp lệ.'}
  $url='http://127.0.0.1:'+$port
  $current=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 5
  if($current.Content.Contains('V2.4.15 · Một tin nhắn')){Start-Process $url;exit 0}
  # Older versions share our mutex. Shut down only through their guarded API:
  # it refuses while a job is active. Never kill Python or a Flow browser.
  $match=[regex]::Match($current.Content,"window\.MOTION_TEST_TOKEN='([^']+)'")
  if(!$match.Success){throw 'Không nhận diện được phiên test cũ; không mở lại nhầm phiên.'}
  Invoke-RestMethod -Method Post -Uri ($url+'/api/shutdown') -Headers @{'X-Motion-Test'=$match.Groups[1].Value} -ContentType 'application/json' -Body '{}' -TimeoutSec 5|Out-Null
  if(!$mutex.WaitOne(10000)){throw 'Phiên test cũ chưa thoát; chưa mở bản mới.'}
 }catch{[Windows.Forms.MessageBox]::Show(('Không chuyển được sang bản mới. Phiên cũ có thể đang xử lý lượt; không tự ngắt. '+$_.Exception.Message),'Motion Studio Test V2.4.15')|Out-Null;exit 1}
}

try{
 $candidates=@()
 try{$candidates+=Get-CimInstance Win32_Process -Filter "Name='SceneForge.exe'"|ForEach-Object{if($_.ExecutablePath){Split-Path -Parent $_.ExecutablePath}}}catch{}
 $settings=Join-Path $data 'launcher.json'
 if(Test-Path -LiteralPath $settings){try{$candidates+=((Get-Content -LiteralPath $settings -Raw|ConvertFrom-Json).app)}catch{}}
 $app=$candidates|Where-Object{Test-Path -LiteralPath (Join-Path $_ 'runtime\python.exe')}|Select-Object -First 1
 if(!$app){
  $dialog=New-Object Windows.Forms.FolderBrowserDialog
  $dialog.Description='Chọn thư mục SceneForge đang dùng (có SceneForge.exe và runtime). Chỉ mượn Python, không cập nhật hoặc ghi vào app.'
  if($dialog.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){exit 0}
  $app=$dialog.SelectedPath
 }
 $python=Join-Path $app 'runtime\python.exe'
 if(!(Test-Path -LiteralPath $python)){throw 'Không thấy runtime\python.exe trong thư mục đã chọn.'}
 @{app=$app}|ConvertTo-Json|Set-Content -LiteralPath $settings -Encoding UTF8
 $start=New-Object Diagnostics.ProcessStartInfo
 $start.FileName=$python;$start.Arguments='-I -X utf8 "'+(Join-Path $root 'server.py')+'"'
 $start.UseShellExecute=$false;$start.CreateNoWindow=$true;$start.WorkingDirectory=$root
 $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
 $process=New-Object Diagnostics.Process;$process.StartInfo=$start
 $process.Start()|Out-Null
 $out=$process.StandardOutput.ReadToEndAsync();$err=$process.StandardError.ReadToEndAsync()
 $process.WaitForExit();[IO.File]::WriteAllText((Join-Path $data 'launcher.log'),$out.Result+"`r`n"+$err.Result)
 if($process.ExitCode -ne 0){throw ('Không mở được công cụ. Xem '+(Join-Path $data 'launcher.log'))}
}catch{[Windows.Forms.MessageBox]::Show($_.Exception.Message,'Motion Studio Test V2.4.15 Single Message')|Out-Null;exit 1}
finally{$mutex.ReleaseMutex();$mutex.Dispose()}
