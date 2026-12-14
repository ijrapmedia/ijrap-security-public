ini
[app]

title = IJRAP Security Public
package.name = ijrappublic
package.domain = org.ijraplabs
source.dir = .
source.include_exts = py,png,jpg,kv,json
source.exclude_dirs = tests,bin,.git,.buildozer,.github,samples,docs
version = 1.0.4

requirements = python3,kivy==2.3.0,android,openssl,cffi,cryptography,plyer,pyjnius,certifi
p4a.branch = release-2024.01.21
android.archs = arm64-v8a, armeabi-v7a

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,CAMERA,RECORD_AUDIO,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
android.api = 33
android.minapi = 21
android.ndk = 25b
android.allow_backup = False
android.accept_sdk_license = True

android.presplash_color = #0D1117

[buildozer]

log_level = 2
warn_on_root = 1
Utilisez le code avec précaution.
