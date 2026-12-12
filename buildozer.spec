[app]

title = IJRAP Security Public
package.name = ijrappublic
package.domain = org.ijraplabs
source.dir = .
source.include_exts = py,png,jpg,kv
source.exclude_dirs = tests,bin,.git,.buildozer,.github,samples,docs
version = 1.0.3

requirements = python3,kivy==2.3.0,openssl,cffi,cryptography==38.0.4,pyjnius==1.6.1
p4a.branch = release-2024.01.21

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,CAMERA,RECORD_AUDIO,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = armeabi-v7a, arm64-v8a
android.allow_backup = False
android.accept_sdk_license = True

icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #FFFFFF

[buildozer]

log_level = 2
warn_on_root = 1

