@echo off
chcp 65001 >nul
title Gokturk - Yerel model kurulumu (Bilge 9B tabanli)
cd /d "%~dp0"
echo.
echo  Gokturk yerel model kurulumu (gokturk-9b)
echo  -------------------------------------
where ollama >nul 2>nul
if errorlevel 1 (
  echo  Ollama bulunamadi. Once https://ollama.com/download adresinden kur.
  start https://ollama.com/download
  pause
  exit /b 1
)
if not exist gokturk-9b.gguf (
  rem Drive indirirken adi degisebilir ^(gokturk-9b-.gguf, gokturk-9b (1).gguf^): bulunan ilk .gguf'u kullan
  for %%f in (*.gguf) do if not exist gokturk-9b.gguf ren "%%f" gokturk-9b.gguf
)
if not exist gokturk-9b.gguf (
  echo  .gguf dosyasi bulunamadi. Drive'daki Gokturk klasorunden indirip bu dosyanin yanina koy.
  pause
  exit /b 1
)
if not exist Modelfile (
  echo  Modelfile bulunamadi. Colab'dan indirdigin .gguf ve Modelfile bu klasorde olmali.
  pause
  exit /b 1
)
rem Ollama arka planda calismiyorsa baslat
ollama list >nul 2>nul
if errorlevel 1 (
  echo  Ollama baslatiliyor...
  start "" /min ollama serve
  timeout /t 6 /nobreak >nul
)
ollama list >nul 2>nul
if errorlevel 1 (
  echo  Ollama baslatilamadi. Baslat menusunden Ollama'yi ac, sonra bu dosyayi tekrar calistir.
  pause
  exit /b 1
)
echo  Model ekleniyor, 1-2 dakika surebilir...
ollama create gokturk-9b -f Modelfile
if errorlevel 1 (
  echo  Kurulum basarisiz. Yukaridaki hataya bak.
  pause
  exit /b 1
)
echo.
echo  Tamam. Gokturk'te yazma cubugundaki model dugmesinden Yerel - gokturk-9b'yi sec.
ollama run gokturk-9b "Merhaba, sen kimsin?"
pause
