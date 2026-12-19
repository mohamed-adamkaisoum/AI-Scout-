@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $secret=Get-Content -LiteralPath '.scout/adam.dpapi' | ConvertTo-SecureString; Set-Clipboard -Value ([System.Net.NetworkCredential]::new('adam',$secret).Password)"
if errorlevel 1 goto failed
echo Identifiant : adam
echo Mot de passe copie. Collez-le dans la page de connexion.
pause
exit /b 0
:failed
echo Acces indisponible pour cette session Windows.
pause
exit /b 1
