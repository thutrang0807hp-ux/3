$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
$root=if($env:SF_PATCH_ROOT){$env:SF_PATCH_ROOT}else{$PSScriptRoot}
$data=Join-Path $env:LOCALAPPDATA 'SceneForge-Motion-Test-V22'
[IO.Directory]::CreateDirectory($data)|Out-Null
$mutex=New-Object Threading.Mutex($false,'Local\SceneForgeMotionTestV22')
if(!$mutex.WaitOne(0)){
 try{$instance=Get-Content -LiteralPath (Join-Path $data 'tool-instance.json') -Raw|ConvertFrom-Json;Start-Process ('http://127.0.0.1:'+([int]$instance.port))}catch{[Windows.Forms.MessageBox]::Show('Motion Test đang mở. Hãy dùng cửa sổ công cụ hiện tại.','Motion Studio Test V2.4.3 Single Message')|Out-Null}
 exit 0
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
}catch{[Windows.Forms.MessageBox]::Show($_.Exception.Message,'Motion Studio Test V2.4.3 Single Message')|Out-Null;exit 1}
finally{$mutex.ReleaseMutex();$mutex.Dispose()}
