@echo off
chcp 65001 >nul
title Coode - Yerel Qwen 9B kurulumu
cd /d "%~dp0"
echo.
echo  Coode yerel model kurulumu (coode-9b)
echo  -------------------------------------
where ollama >nul 2>nul
if errorlevel 1 (
  echo  Ollama bulunamadi. Once https://ollama.com/download adresinden kur.
  start https://ollama.com/download
  pause
  exit /b 1
)
if not exist coode-9b.gguf (
  rem Drive indirirken adi degisebilir ^(coode-9b-.gguf, coode-9b (1).gguf^): bulunan ilk .gguf'u kullan
  for %%f in (*.gguf) do if not exist coode-9b.gguf ren "%%f" coode-9b.gguf
)
if not exist coode-9b.gguf (
  echo  .gguf dosyasi bulunamadi. Drive'daki Coode klasorunden indirip bu dosyanin yanina koy.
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
ollama create coode-9b -f Modelfile
if errorlevel 1 (
  echo  Kurulum basarisiz. Yukaridaki hataya bak.
  pause
  exit /b 1
)
echo.
echo  Tamam. Coode'da yazma cubugundaki model dugmesinden Yerel - coode-9b'yi sec.
ollama run coode-9b "Merhaba, sen kimsin?"
pause
