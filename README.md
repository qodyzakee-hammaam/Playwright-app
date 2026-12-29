# Web Capture (Playwright)

Menelusuri semua halaman sebuah website, memotretnya dalam tampilan desktop
(1280x800) dan mobile (390x844), lalu menggabungkannya menjadi satu mockup 1600x900.

## Instalasi (Python 3.9+)

    pip install -r requirements.txt
    playwright install chromium

## Pemakaian

    python main.py https://website-anda.com

Tanpa URL, program akan menanyakannya.

Untuk login/daftar: salin `.env.example` menjadi `.env`, lalu isi `LOGIN_EMAIL`
dan `LOGIN_PASSWORD`. Set `AUTO_REGISTER=true` agar akun didaftarkan bila login gagal.

Jika ada OTP, captcha, login Google, atau form bertahap:

    python main.py https://website-anda.com --manual

## Hasil

    output/<domain>/tamu/{mockup,desktop,mobile}/
    output/<domain>/login/{mockup,desktop,mobile}/

## Catatan

- Halaman ditemukan lewat link `<a href>`. Halaman yang hanya dibuka lewat
  tombol perlu ditulis di `EXTRA_PATHS`.
- Query string (`?page=2`) diabaikan agar tidak ada halaman ganda.
- Link logout/hapus dilewati. Tetap gunakan akun uji, bukan akun admin asli.
- `AUTO_REGISTER` membuat akun sungguhan di website tujuan; pakai hanya pada
  website milik sendiri atau yang Anda diizinkan.
  
##

  <!-- YOLO achievement test -->
