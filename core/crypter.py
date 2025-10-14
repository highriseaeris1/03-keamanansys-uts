import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

# ukuran kunci enkripsinya, 32 byte itu 256 bit
KEY_SIZE = 32
# ukuran salt, biar passwordnya makin acak dan aman
SALT_SIZE = 16
# ukuran nonce buat aes, ini angka acak sekali pake
NONCE_SIZE_AES = 12
# kalo ini nonce buat xchacha20, ukurannya beda
NONCE_SIZE_XCHACHA = 12
# berapa kali kita muter-muter hash buat bikin kunci, makin banyak makin lambat tapi aman
PBKDF2_ITERATIONS = 480000

# ini penanda aja, kalo pake aes kita kasih kode 1
ALGO_AES = b'\x01'
# kalo pake xchacha kodenya 2
ALGO_XCHACHA = b'\x02'

def derive_key(password: bytes, salt: bytes) -> bytes:
    # fungsi buat bikin kunci beneran dari password dan salt
    kdf = PBKDF2HMAC(
        # hashnya pake sha256
        algorithm=hashes.SHA256(),
        # panjang kuncinya sesuai yang kita tentuin di atas
        length=KEY_SIZE,
        # garamnya dari parameter
        salt=salt,
        # jumlah putarannya juga dari atas
        iterations=PBKDF2_ITERATIONS,
    )
    # nah, ini hasilnya, kunci yang siap pake
    return kdf.derive(password)

def get_combined_key(password: str | None, keyfile_path: str | None) -> bytes:
    # fungsi buat gabungin password sama isi keyfile (kalo ada)
    # ubah password string jadi bytes, kalo ga ada ya jadi bytes kosong
    password_bytes = password.encode('utf-8') if password else b''
    # siapin variabel buat isi keyfile
    keyfile_bytes = b''
    # kalo path keyfile-nya dikasih, kita coba baca
    if keyfile_path:
        try:
            # buka filenya dalam mode binary 'rb'
            with open(keyfile_path, 'rb') as f:
                keyfile_bytes = f.read()
        except IOError:
            # kalo gagal baca, kasih tau user
            raise ValueError("Gagal membaca keyfile")

    # gaboleh dua-duanya kosong, harus ada salah satu
    if not password_bytes and not keyfile_bytes:
        raise ValueError("Password atau keyfile harus disediakan")

    # gabungin bytes password sama bytes keyfile
    combined = password_bytes + keyfile_bytes
    # siapin buat nge-hash gabungannya pake sha256
    digest = hashes.Hash(hashes.SHA256())
    # masukin data gabungan ke hash
    digest.update(combined)
    # ambil hasil hash-nya, ini jadi kunci final kita
    return digest.finalize()

def encrypt_file(file_path: Path, final_key: bytes, algorithm: str):
    # ini fungsi utamanya buat enkripsi satu file
    # baca seluruh isi file yang mau dienkrip
    with open(file_path, 'rb') as f:
        data = f.read()

    # bikin salt baru yang acak buat file ini
    salt = os.urandom(SALT_SIZE)
    # bikin kunci enkripsi dari kunci final dan salt yang barusan dibuat
    key = derive_key(final_key, salt)

    # cek mau pake algoritma apa
    if algorithm == "AES-256":
        # kalo aes, siapin penanda, nonce, dan cipher aes-gcm
        algo_id, nonce, cipher = ALGO_AES, os.urandom(NONCE_SIZE_AES), AESGCM(key)
    else:
        # kalo bukan aes, berarti pake xchacha20poly1305
        algo_id, nonce, cipher = ALGO_XCHACHA, os.urandom(NONCE_SIZE_XCHACHA), ChaCha20Poly1305(key)

    # gas, enkripsi datanya pake nonce yang udah dibuat
    encrypted_data = cipher.encrypt(nonce, data, None)
    
    # bikin nama file baru, tambahin .encrypt di belakangnya
    encrypted_path = file_path.with_suffix(file_path.suffix + '.encrypt')
    # tulis hasilnya ke file baru
    with open(encrypted_path, 'wb') as f:
        # pertama, tulis penanda algoritma
        f.write(algo_id)
        # kedua, tulis salt-nya
        f.write(salt)
        # ketiga, tulis nonce-nya
        f.write(nonce)
        # terakhir, baru data yang udah dienkripsi
        f.write(encrypted_data)

    # hapus file aslinya, biar aman
    os.remove(file_path)

def decrypt_file(file_path: Path, final_key: bytes):
    # fungsi buat dekripsi file, kebalikannya dari yang di atas
    # kalo filenya ga berakhiran .encrypt, lewatin aja
    if not file_path.name.endswith('.encrypt'):
        return

    # buka file yang mau didekrip
    with open(file_path, 'rb') as f:
        # baca penanda algoritmanya (1 byte pertama)
        algo_id = f.read(1)
        # baca salt-nya
        salt = f.read(SALT_SIZE)
        
        # cek ini file dienkrip pake apa
        if algo_id == ALGO_AES:
            # kalo aes, baca noncenya sesuai ukuran aes
            nonce = f.read(NONCE_SIZE_AES)
            # siapin kelas ciphernya
            cipher_class = AESGCM
        elif algo_id == ALGO_XCHACHA:
            # kalo xchacha, baca noncenya sesuai ukuran xchacha
            nonce = f.read(NONCE_SIZE_XCHACHA)
            cipher_class = ChaCha20Poly1305
        else:
            # kalo kodenya aneh, filenya rusak atau bukan file kita
            raise ValueError("Format file tidak dikenal atau korup")
        # sisa file adalah data yang terenkripsi
        encrypted_data = f.read()

    # bikin lagi kuncinya pake kunci final dan salt dari file
    key = derive_key(final_key, salt)
    # siapin ciphernya
    cipher = cipher_class(key)
    # coba dekripsi, kalo kunci salah atau file diubah, di sini bakal error
    decrypted_data = cipher.decrypt(nonce, encrypted_data, None)

    # bikin nama file asli lagi, buang .encrypt-nya
    decrypted_path_str = str(file_path).removesuffix('.encrypt')
    # tulis data yang udah didekrip ke file baru
    with open(decrypted_path_str, 'wb') as f:
        f.write(decrypted_data)

    # hapus file yang terenkripsi
    os.remove(file_path)

def _get_files_to_process(target_path: Path, is_file: bool) -> list[Path]:
    # fungsi helper buat ngumpulin file apa aja yang mau diproses
    # kalo targetnya emang cuma satu file, yaudah balikin itu aja
    if is_file:
        return [target_path]
    
    # kalo targetnya folder, kita kumpulin semua file di dalemnya
    files_to_process = []
    # jalan-jalan ke semua subfolder
    for root, _, files in os.walk(target_path):
        for name in files:
            # tambahin path lengkap filenya ke daftar
            files_to_process.append(Path(root) / name)
    return files_to_process

def _process_file_list(
    files: list[Path], operation: str, final_key: bytes, algorithm: str
) -> tuple[int, str | None]:
    # fungsi helper buat ngerjain satu per satu file dari daftar
    processed_count = 0
    # looping semua file yang ada di daftar
    for file_path in files:
        try:
            # cek mau enkripsi atau dekripsi
            if operation == "Enkripsi":
                encrypt_file(file_path, final_key, algorithm)
            else:
                decrypt_file(file_path, final_key)
            # kalo berhasil, tambahin itungan
            processed_count += 1
        except Exception as e:
            # kalo ada error di satu file, stop dan kasih tau errornya apa
            return processed_count, f"Error pada file {file_path.name}: {e}"
    # kalo semua lancar, balikin jumlah file yang diproses dan tanpa error
    return processed_count, None

def process_target(
    target_path_str: str, operation: str, algorithm: str,
    password: str | None, keyfile_path: str | None, target_is_file: bool
) -> tuple[int, str | None]:
    # ini fungsi utama yang dipanggil dari luar
    # ubah string path jadi objek path
    target_path = Path(target_path_str)
    # cek dulu path-nya ada beneran atau ngga
    if not target_path.exists():
        return 0, "Error: Path target tidak ditemukan"

    try:
        # dapetin kunci final dari password/keyfile
        final_key = get_combined_key(password, keyfile_path)
    except (ValueError, IOError) as e:
        # kalo ada masalah pas bikin kunci, kasih tau
        return 0, str(e)

    try:
        # kumpulin semua file yang perlu diproses
        files = _get_files_to_process(target_path, target_is_file)
        # proses semua file di daftar itu
        return _process_file_list(files, operation, final_key, algorithm)
    except Exception as e:
        # kalo ada error lain yang ga ketangkep, laporin juga
        return 0, f"Gagal memproses target: {e}"