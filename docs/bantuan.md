ini program apa???
simple, program ini untuk enkripsi dan dekripsi file atau folder dengan aman menggunakan algoritma modern

cara pakai (alur kerja)
aplikasi ini punya satu jendela utama yang dibagi jadi beberapa bagian dari atas ke bawah.

1. bagian 1: target & operasi
- pilih tipe target: mau satu file atau seluruh folder
- pilih operasi: enkripsi untuk mengunci, atau dekripsi untuk membuka
- klik tombol "pilih..." untuk menentukan file atau folder targetmu

2. bagian 2: konfigurasi keamanan
- pilih metode keamanan yang kamu mau (password, keyfile, atau keduanya)
- jika kamu memilih keyfile atau keduanya, jangan lupa untuk memilih atau membuat keyfile
- jika kamu sedang enkripsi, pilih juga algoritma yang akan digunakan. (saat dekripsi, ini akan terdeteksi otomatis)

3. bagian 3: eksekusi
- setelah semua diatur dengan benar, tombol besar "mulai proses" akan otomatis aktif
- klik tombol itu untuk memulai proses. kamu akan diminta memasukkan password jika metode yang dipilih memerlukannya
- konsol status akan memberikan update selama proses berjalan

detail konfigurasi keamanan

- metode:
- password: hanya menggunakan kata sandi
- keyfile: hanya menggunakan sebuah file kunci (seperti kunci fisik digital)
- keduanya: menggabungkan password dan keyfile untuk keamanan maksimal

- algoritma (hanya saat enkripsi):
- aes-256: standar industri yang sangat kuat dan cepat
- xchacha20-poly1305: alternatif modern yang juga sangat aman, unggul dalam beberapa skenario

IMPORTANT NOTES!!!
- jangan lupakan password atau keyfile kamu! data yang sudah dienkripsi tidak dapat dipulihkan tanpanya
- simpan keyfile kamu di lokasi yang aman dan terpisah dari data yang dienkripsi, misalnya di flash drive atau cloud storage lain