@echo off
cd /d "%~dp0"
if not exist video.mp4 (
  echo video.mp4 topilmadi. Videoni shu papkaga video.mp4 nomi bilan qoying.
  pause
  exit /b 1
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo ffmpeg topilmadi. Buyruq: winget install Gyan.FFmpeg
  pause
  exit /b 1
)
call :sifat 360p 640 360 800k 1200k || goto xato
call :sifat 720p 1280 720 2800k 4200k || goto xato
call :sifat 1080p 1920 1080 5000k 7500k || goto xato
python manifest.py || py manifest.py || goto xato
echo.
echo Tayyor. Endi 2-ishga-tushir.bat ni oching.
pause
exit /b 0
:sifat
if not exist hls\%1 mkdir hls\%1
echo %1 tayyorlanmoqda...
ffmpeg -y -loglevel error -stats -i video.mp4 -map 0:v:0 -map 0:a:0? -vf "scale=%2:%3:force_original_aspect_ratio=decrease,pad=%2:%3:-1:-1,setsar=1" -c:v libx264 -preset fast -crf 16 -maxrate %4 -bufsize %5 -pix_fmt yuv420p -force_key_frames "expr:gte(t,n_forced*4)" -c:a aac -b:a 96k -ac 2 -f hls -hls_time 4 -hls_playlist_type vod -hls_segment_filename "hls/%1/qism_%%03d.ts" hls/%1/index.m3u8
exit /b %errorlevel%
:xato
echo Xato chiqdi. Yuqoridagi yozuvni oqing.
pause
exit /b 1
