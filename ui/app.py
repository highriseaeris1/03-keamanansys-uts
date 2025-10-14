import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from datetime import datetime
from pathlib import Path

from ttkthemes import ThemedTk
import os

# ini kita panggil jagoan enkripsinya dari file sebelah
from core import crypter

# ini kelas buat bikin jendela baru yang bisa nampilin file markdown (misalnya file bantuan)
class MarkdownViewerWindow(tk.Toplevel):
    # fungsi yang jalan pas jendela ini dibuat
    def __init__(self, parent, title, file_path):
        # inisialisasi standar buat jendela turunan
        super().__init__(parent)
        # kasih judul buat jendelanya
        self.title(title)
        # atur ukuran jendela
        self.geometry("600x400")
        # biar jendela ini nempel di atas jendela utama dan fokusnya kekunci di sini
        self.transient(parent); self.grab_set()

        # siapin style buat widget di dalemnya
        style = ttk.Style(self)
        # pake tema yang sama kayak jendela utama biar matching
        style.theme_use(parent.tk.call("ttk::style", "theme", "use"))

        # bikin frame buat nampung teksnya, kasih padding dikit
        text_frame = ttk.Frame(self, padding="10")
        text_frame.pack(expand=True, fill=tk.BOTH)
        
        # ini area teks buat nampilin isinya, kalo panjang otomatis ganti baris
        text_widget = tk.Text(text_frame, wrap=tk.WORD, font=("Segoe UI", 10), relief=tk.FLAT)
        # bikin scrollbar kalo teksnya panjang
        scrollbar = ttk.Scrollbar(text_frame, command=text_widget.yview)
        # sambungin scrollbar ke area teksnya
        text_widget.config(yscrollcommand=scrollbar.set)
        
        # atur posisi scrollbar di kanan dan area teks di kiri
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text_widget.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        # panggil fungsi buat ngebaca file dan masukin isinya ke area teks
        self._load_content(text_widget, file_path)

    # fungsi buat ngeload isi file
    def _load_content(self, text_widget, file_path):
        try:
            # coba buka dan baca filenya pake encoding utf-8
            with open(file_path, 'r', encoding='utf-8') as f: content = f.read()
            # masukin isi file ke area teks
            text_widget.insert(tk.END, content)
        except Exception as e:
            # kalo gagal, tampilin pesan error
            text_widget.insert(tk.END, f"Error: Gagal membaca file\n{e}")
        # kunci area teksnya biar user gabisa ngedit isinya
        text_widget.config(state="disabled")

# kalo ini kelas buat bikin kotak dialog minta password
class PasswordDialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        # biar ukurannya ga bisa diubah-ubah
        self.resizable(False, False)
        # siapin variabel buat nyimpen passwordnya, awalnya kosong
        self.result = None

        # pake tema yang sama lagi
        style = ttk.Style(self)
        style.theme_use(parent.tk.call("ttk::style", "theme", "use"))
        
        # bikin frame utama di dalem dialog
        main_frame = ttk.Frame(self, padding="15")
        main_frame.pack(expand=True, fill=tk.BOTH)

        # kasih tulisan 'masukkan password:'
        ttk.Label(main_frame, text="Masukkan password:"[REDACTED]"w")
        # bikin kotak input, pake show='*' biar jadi bulet-bulet
        self.entry = ttk.Entry(main_frame, show="*", width=40)
        self.entry.pack(padx=10, pady=5)
        # biar kursornya langsung kedip-kedip di sini pas dialog muncul
        self.entry.focus_set()

        # bikin frame buat tombol ok dan batal biar rapi
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=10, padx=10, anchor="e")
        # tombol ok, kalo diklik panggil fungsi _on_ok, pake style accent biar beda warna
        ttk.Button(btn_frame, text="OK", command=self._on_ok, style="Accent.TButton").pack(side=tk.LEFT, padx=5)
        # tombol batal
        ttk.Button(btn_frame, text="Batal", command=self._on_cancel).pack(side=tk.LEFT)

        # settingan biar dialog ini 'nempel' di atas jendela utama
        self.transient(parent)
        self.grab_set()
        # kalo user neken enter, anggap aja kayak klik ok
        self.bind("<Return>", self._on_ok)
        # kalo neken escape, anggap kayak klik batal
        self.bind("<Escape>", self._on_cancel)

    # fungsi kalo tombol ok diklik atau enter diteken
    def _on_ok(self, event=None):
        # ambil teks dari kotak input
        self.result = self.entry.get()
        # tutup dialognya
        self.destroy()

    # fungsi kalo tombol batal diklik atau esc diteken
    def _on_cancel(self, event=None):
        # langsung tutup aja dialognya, result tetep none
        self.destroy()

# kelas utama aplikasi kita
class MainApp(ThemedTk):
    def __init__(self):
        super().__init__()
        # atur tema awal pake 'arc', ini tema terang yang bersih
        self.set_theme("arc")
        # penanda kalo sekarang bukan tema gelap
        self.is_dark_theme = False
        
        # judul jendela utama
        self.title("shrimple encryptor (ini bukan ransomware kok :3)")
        # ukuran jendela utama
        self.geometry("750x750")
        # biar ga bisa di gede-kecilin
        self.resizable(False, False)
        
        # cari lokasi folder 'docs' buat nampilin file bantuan nanti
        self.docs_path = Path(__file__).resolve().parent.parent / "docs"
        
        # kamus buat nyimpen semua pilihan user, kayak state management
        self.state = {
            "target_path": tk.StringVar(), "target_type": tk.StringVar(value="File"),
            "operation": tk.StringVar(value="Enkripsi"), "auth_method": tk.StringVar(value="Password"),
            "algorithm": tk.StringVar(value="AES-256"), "keyfile_path": tk.StringVar()
        }
        
        # setiap kali ada data di 'state' berubah, panggil fungsi _update_controls_state
        for var in self.state.values():
            var.trace_add("write", self._update_controls_state)

        # panggil fungsi buat ngebangun semua tampilan ui-nya
        self._create_main_widgets()
        # panggil sekali di awal buat ngatur kondisi tombol-tombolnya
        self._update_controls_state()

    # fungsi buat manggil semua fungsi pembuat frame
    def _create_main_widgets(self):
        main_frame = ttk.Frame(self, padding="20 15")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # bikin bagian target, keamanan, aksi, dan footer satu per satu
        self._create_target_frame(main_frame).pack(fill=tk.X, pady=(0, 10))
        self._create_security_frame(main_frame).pack(fill=tk.X, pady=(0, 10))
        self._create_action_frame(main_frame).pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        self._create_footer_frame(main_frame).pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))

    # fungsi buat bikin bagian "target & operasi"
    def _create_target_frame(self, parent):
        frame = ttk.LabelFrame(parent, text="1. Target & Operasi", padding="15 10")
        
        ttk.Label(frame, text="Tipe Target:").grid(row=0, column=0, sticky="w", padx=5, pady=8)
        # combobox buat milih file atau folder, state readonly biar gabisa diketik manual
        ttk.Combobox(frame, textvariable=self.state["target_type"], values=["File", "Folder"], state="readonly", width=12).grid(row=0, column=1, sticky="w", padx=5, pady=8)
        
        ttk.Label(frame, text="Operasi:").grid(row=0, column=2, sticky="w", padx=20, pady=8)
        # combobox buat milih enkripsi atau dekripsi
        ttk.Combobox(frame, textvariable=self.state["operation"], values=["Enkripsi", "Dekripsi"], state="readonly", width=12).grid(row=0, column=3, sticky="w", padx=5, pady=8)
        
        ttk.Label(frame, text="Path Target:").grid(row=1, column=0, sticky="w", padx=5, pady=8)
        # kotak input buat nampilin path yang dipilih, readonly juga
        ttk.Entry(frame, textvariable=self.state["target_path"], state="readonly").grid(row=1, column=1, columnspan=3, sticky="ew", padx=5, pady=8)
        # tombol buat buka file dialog
        ttk.Button(frame, text="Pilih...", command=self._select_target).grid(row=1, column=4, sticky="ew", padx=5, pady=8)
        
        # atur biar kolomnya bisa melebar secara proporsional
        frame.columnconfigure(1, weight=1); frame.columnconfigure(3, weight=1)
        return frame

    # fungsi buat bikin bagian "konfigurasi keamanan"
    def _create_security_frame(self, parent):
        frame = ttk.LabelFrame(parent, text="2. Konfigurasi Keamanan", padding="15 10")
        
        ttk.Label(frame, text="Metode:").grid(row=0, column=0, padx=5, pady=8, sticky="w")
        # combobox buat milih metode otentikasi
        ttk.Combobox(frame, textvariable=self.state["auth_method"], values=["Password", "Keyfile", "Keduanya"], state="readonly").grid(row=0, column=1, columnspan=2, padx=5, pady=8, sticky="ew")
        
        ttk.Label(frame, text="Algoritma:").grid(row=1, column=0, padx=5, pady=8, sticky="w")
        # combobox buat milih algoritma enkripsi
        self.algo_menu = ttk.Combobox(frame, textvariable=self.state["algorithm"], values=["AES-256", "XChaCha20-Poly1305"], state="readonly")
        self.algo_menu.grid(row=1, column=1, columnspan=2, padx=5, pady=8, sticky="ew")
        
        # frame kecil buat tombol-tombol keyfile
        key_btn_frame = ttk.Frame(frame)
        key_btn_frame.grid(row=2, column=0, columnspan=3, pady=10)
        # tombol pilih keyfile
        self.select_key_btn = ttk.Button(key_btn_frame, text="Pilih Keyfile", command=self._select_keyfile)
        self.select_key_btn.pack(side=tk.LEFT, padx=5)
        # tombol buat keyfile baru
        self.create_key_btn = ttk.Button(key_btn_frame, text="Buat Keyfile", command=self._create_keyfile)
        self.create_key_btn.pack(side=tk.LEFT, padx=5)
        # tombol buat ngebersihin pilihan keyfile
        self.clear_key_btn = ttk.Button(key_btn_frame, text="Clear", command=lambda: self.state["keyfile_path"].set(""))
        self.clear_key_btn.pack(side=tk.LEFT, padx=5)
        
        # atur lebar kolom
        frame.columnconfigure(1, weight=1)
        return frame

    # fungsi buat bikin bagian "eksekusi & status"
    def _create_action_frame(self, parent):
        frame = ttk.LabelFrame(parent, text="3. Eksekusi & Status", padding="15 10")
        
        # bikin tombol gede buat mulai, pake style accent biar warnanya beda
        self.start_btn = ttk.Button(frame, text="MULAI PROSES", command=self._start_processing, style='Accent.TButton')
        self.start_btn.pack(pady=10, fill=tk.X, ipady=5)
        
        # ini konsol kecil di bawah buat nampilin log status, awalnya dikunci
        self.console = tk.Text(frame, height=10, state="disabled", wrap=tk.WORD, font=("Consolas", 10), relief=tk.FLAT)
        self.console.pack(fill=tk.BOTH, expand=True, pady=(5,0))
        # kasih pesan selamat datang di awal
        self._log_status("Selamat datang! Silakan konfigurasikan proses Anda")
        return frame

    # fungsi buat bikin bagian footer (tombol-tombol bawah)
    def _create_footer_frame(self, parent):
        frame = ttk.Frame(parent)
        
        # tombol ganti tema, bantuan, dan tentang program
        ttk.Button(frame, text="Ganti Tema", command=self._toggle_theme).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        ttk.Button(frame, text="Bantuan", command=self._show_help).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        ttk.Button(frame, text="Tentang Program", command=self._show_about).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        return frame

    # ini fungsi super penting buat ngatur tombol mana yang aktif dan mana yang mati
    def _update_controls_state(self, *args):
        # ambil metode otentikasi yang dipilih
        method = self.state["auth_method"].get()
        # kalo metodenya butuh keyfile, tombolnya dinyalain, kalo ngga ya dimatiin
        keyfile_state = "normal" if method in ["Keyfile", "Keduanya"] else "disabled"
        # kalo milih 'password' doang, path keyfile-nya otomatis dikosongin
        if method == "Password" and self.state["keyfile_path"].get():
            self.state["keyfile_path"].set("")
        
        # terapin status nyala/mati ke tombol-tombol keyfile
        self.select_key_btn.config(state=keyfile_state)
        self.create_key_btn.config(state=keyfile_state)
        self.clear_key_btn.config(state=keyfile_state)
        # menu algoritma cuma bisa dipilih pas mau enkripsi, kalo dekripsi kan ngikutin file-nya
        self.algo_menu.config(state="readonly" if self.state["operation"].get() == "Enkripsi" else "disabled")
        # cek apakah target udah dipilih
        is_target_selected = bool(self.state["target_path"].get())
        # cek apakah syarat keyfile terpenuhi (kalo ga butuh keyfile ya dianggap valid)
        is_keyfile_valid = (method not in ["Keyfile", "Keduanya"]) or bool(self.state["keyfile_path"].get())
        
        # tombol 'mulai' cuma bisa diklik kalo target udah dipilih dan syarat keyfile terpenuhi
        self.start_btn.config(state="normal" if is_target_selected and is_keyfile_valid else "disabled")
        # update log statusnya juga
        self._log_status("Konfigurasi diubah, siap untuk proses")

    # fungsi buat nulis pesan ke konsol di bawah
    def _log_status(self, message):
        # buka kunci konsol dulu biar bisa ditulisin
        self.console.config(state="normal")
        # hapus isi konsol yang lama
        self.console.delete("1.0", tk.END)
        # ambil info-info terkini dari state
        target = self.state['target_path'].get()
        target_name = Path(target).name if target else "Belum dipilih"
        # bikin format teks log yang rapi
        log_text = (f"[{datetime.now():%Y-%m-%d %H:%M:%S}]\n===========================================\n"
                    f"  TARGET   : {target_name}\n  OPERASI  : {self.state['operation'].get()}\n"
                    f"  KEYFILE  : {self.state['keyfile_path'].get() or 'Tidak digunakan'}\n"
                    f"===========================================\n\n> STATUS: {message}\n")
        # masukin teks log ke konsol
        self.console.insert(tk.END, log_text)
        # kunci lagi konsolnya biar ga bisa diedit user
        self.console.config(state="disabled")

    # fungsi yang kepanggil pas tombol 'pilih...' target diklik
    def _select_target(self):
        path = ""
        # kalo tipenya file, buka dialog buat milih satu file
        if self.state["target_type"].get() == "File": path = filedialog.askopenfilename()
        # kalo tipenya folder, buka dialog buat milih folder
        else: path = filedialog.askdirectory()
        # kalo user jadi milih (ga klik cancel), simpen pathnya ke state
        if path: self.state["target_path"].set(path)

    # fungsi buat milih keyfile
    def _select_keyfile(self):
        path = filedialog.askopenfilename(title="Pilih Keyfile")
        if path: self.state["keyfile_path"].set(path)

    # fungsi buat bikin file kunci acak
    def _create_keyfile(self):
        # tanya user mau simpen di mana keyfile barunya
        path = filedialog.asksaveasfilename(title="Simpan Keyfile Baru", defaultextension=".key")
        # kalo user batal, yaudah gajadi
        if not path: return
        try:
            # bikin file baru dan isi dengan 32 byte data acak
            with open(path, 'wb') as f: f.write(os.urandom(32))
            # kalo berhasil, langsung pake keyfile itu
            self.state["keyfile_path"].set(path)
        except Exception as e: 
            # kalo gagal, kasih tau user
            messagebox.showerror("Error", f"Gagal membuat keyfile: {e}")

    # fungsi buat ganti tema antara terang dan gelap
    def _toggle_theme(self):
        # kalo lagi ga gelap, ganti ke tema gelap ('equilux'), kalo lagi gelap, balikin ke tema terang ('arc')
        self.set_theme("equilux" if not self.is_dark_theme else "arc")
        # jangan lupa update penandanya
        self.is_dark_theme = not self.is_dark_theme

    # fungsi buat nampilin jendela bantuan
    def _show_help(self):
        MarkdownViewerWindow(self, title="Bantuan", file_path=self.docs_path / "bantuan.md")

    # fungsi buat nampilin jendela tentang program
    def _show_about(self):
        MarkdownViewerWindow(self, title="Tentang Program", file_path=self.docs_path / "tentang.md")

    # fungsi buat dapetin input penting sebelum proses (terutama password)
    def _get_inputs(self):
        auth_method = self.state["auth_method"].get()
        password, keyfile = None, self.state["keyfile_path"].get() or None
        
        # kalo metodenya butuh password
        if auth_method in ["Password", "Keduanya"]:
            # tampilin dialog password
            dialog = PasswordDialog(self, title="Password")
            # tunggu sampe dialognya ditutup
            self.wait_window(dialog)
            # ambil hasilnya, bisa jadi password atau none kalo dibatalin
            password = dialog.result
            # kalo dibatalin, kasih tau dan hentikan proses
            if password is None:
                messagebox.showwarning("Batal", "Operasi dibatalkan")
                return None
        # balikin password dan path keyfile
        return password, keyfile

    # fungsi yang jalan pas tombol 'mulai proses' diteken
    def _start_processing(self):
        # panggil fungsi tadi buat minta password kalo perlu
        inputs = self._get_inputs()
        # kalo user batal masukin password, stop di sini
        if inputs is None: return
        
        # unpack hasilnya
        password, keyfile = inputs
        operation = self.state['operation'].get()
        # update log status
        self._log_status(f"Memulai proses {operation} Mohon tunggu")
        # update tampilan gui dulu sebelum mulai kerja berat, biar ga keliatan nge-freeze
        self.update_idletasks()
        
        # lempar semua data ke fungsi inti di file crypter.py buat ngerjain enkripsi/dekripsinya
        count, error = crypter.process_target(
            target_path_str=self.state['target_path'].get(), operation=operation,
            algorithm=self.state['algorithm'].get(), password=password, keyfile_path=keyfile,
            target_is_file=(self.state['target_type'].get() == "File")
        )
        
        # setelah selesai, tampilin hasilnya ke user pake messagebox
        self._show_final_status(count, error)
        # update log kalo proses udah kelar
        self._log_status(f"Proses {operation} selesai")

    # fungsi buat nampilin messagebox berhasil atau gagal di akhir proses
    def _show_final_status(self, count, error):
        operation = self.state['operation'].get()
        path = self.state['target_path'].get()
        
        # kalo ada error
        if error:
            title = "Operasi Gagal"
            msg = f"{operation} gagal setelah memproses {count} file\nPath: {path}\n\nKeterangan: {error}"
            messagebox.showerror(title, msg)
        # kalo lancar jaya
        else:
            title = "Operasi Berhasil"
            msg = f"{operation} berhasil\nPath: {path}\nJumlah file diproses: {count}"
            messagebox.showinfo(title, msg)