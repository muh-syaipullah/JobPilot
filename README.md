# JobPilot 🤖

**JobPilot** adalah bot otomasi untuk melamar pekerjaan di [JobStreet Indonesia](https://id.jobstreet.com) secara cepat dan massal menggunakan Selenium.

---

## Fitur

- **Auto Apply** — Klik tombol *Quick Apply* dan mengisi form lamaran secara otomatis
- **QA Map Dinamis** — Jawab kuesioner perusahaan otomatis dari file `qa_map.txt`
- **Keyword & Lokasi Fleksibel** — Daftar keyword dan lokasi dibaca dari file teks eksternal
- **Input Gaji Saat Start** — Range gaji dimasukkan setiap kali bot dijalankan, tanpa edit kode
- **Session Cookie** — Tidak perlu login ulang; menggunakan profil Chrome yang sudah tersimpan
- **Anti-Detection** — Simulasi ketikan manusia, jeda acak, dan bypass deteksi Selenium
- **Log Otomatis** — Menyimpan riwayat lamaran ke `applied_jobs.csv` dan `bot_log.txt`
- **Export Excel** — Generate laporan lamaran ke file `.xlsx`
- **Multi-halaman** — Otomatis navigasi ke halaman berikutnya hingga batas yang ditentukan

---

## Struktur File

```
jobpilot/
├── auto_apply.py          # Script utama bot
├── config.py              # Konfigurasi teknis (delay, Chrome profile, dll)
├── create_excel.py        # Generator laporan Excel
├── SEARCH_KEYWORDS.txt    # Daftar keyword pencarian (satu per baris)
├── SEARCH_LOCATIONS.txt   # Daftar lokasi pencarian (satu per baris)
├── qa_map.txt             # Pasangan pertanyaan|jawaban kuesioner
├── .gitignore
└── README.md
```

---

## Prasyarat

- Python **3.8+**
- Google Chrome (versi terbaru)
- Akun JobStreet yang sudah **login** di Chrome profile `bot_profile/`

---

## Instalasi

### Windows

```bash
# 1. Clone repositori
git clone https://github.com/muh-syaipullah/jobpilot.git
cd jobpilot

# 2. Buat virtual environment (opsional tapi disarankan)
python -m venv venv
venv\Scripts\activate

# 3. Install dependensi
pip install -r requirements.txt
```

### Linux

```bash
# 1. Clone repositori
git clone https://github.com/muh-syaipullah/jobpilot.git
cd jobpilot

# 2. Buat virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependensi
pip install -r requirements.txt

# 4. (Jika belum ada) Install Google Chrome
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt-get install -f
```

### macOS

```bash
# 1. Clone repositori
git clone https://github.com/muh-syaipullah/jobpilot.git
cd jobpilot

# 2. Buat virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependensi
pip install -r requirements.txt

# 4. (Jika belum ada) Install Google Chrome via Homebrew
brew install --cask google-chrome
```

---

## Dependensi (`requirements.txt`)

```
selenium
webdriver-manager
openpyxl
```

> Install manual: `pip install selenium webdriver-manager openpyxl`

---

## Setup Pertama Kali (Login dengan Cookie)

JobPilot tidak menyimpan email/password. Login dilakukan **satu kali** secara manual. 

> **Saran Sebelum Memulai:** 
> Pastikan Anda sudah membuat akun di JobStreet dan **melengkapi semua informasi profil** (Nama, Pengalaman, Pendidikan) serta **mengunggah CV (Resume)** Anda. Hal ini sangat penting agar profil Anda dilirik oleh perekrut meskipun lamaran dikirim otomatis oleh bot.

1. Jalankan Chrome dengan profil `bot_profile`:

   **Windows:**
   ```
   "C:\Program Files\Google\Chrome\Application\chrome.exe" --user-data-dir=".\bot_profile"
   ```

   **Linux / macOS:**
   ```bash
   google-chrome --user-data-dir="./bot_profile"
   ```

2. Buka [https://id.jobstreet.com](https://id.jobstreet.com) dan login ke akun Anda
3. **Ganti bahasa situs ke English** — Klik foto profil > *Language* > pilih **English**

   > **Penting:** Situs JobStreet **harus dalam bahasa Inggris** agar bot dapat mendeteksi tombol dan pertanyaan kuesioner dengan benar. Jika situs dalam bahasa Indonesia, beberapa fitur otomasi mungkin tidak berfungsi.

4. Tutup Chrome — sesi (termasuk pengaturan bahasa) akan tersimpan di folder `bot_profile/`

Selanjutnya bot akan menggunakan cookie tersebut secara otomatis.

---

## Konfigurasi

### `SEARCH_KEYWORDS.txt`
Satu keyword per baris. Baris yang diawali `#` diabaikan.
```
Finance Accounting
Staff Keuangan
Accounting Staff
# ini komentar, diabaikan
Admin Finance
```

### `SEARCH_LOCATIONS.txt`
Satu lokasi per baris.
```
Jakarta
Tangerang, Banten
South Jakarta Jakarta
```

### `qa_map.txt`
Format: `pertanyaan|jawaban` (satu pasang per baris).
```
Apakah Anda bersedia lembur?|Ya
How many years' experience do you have in a finance role|3 years
willing to relocate|Yes
```
> **Tips:** Saat bot berjalan, perhatikan terminal/log. Jika bot tertahan di form pertanyaan yang *belum terjawab*, catat pertanyaan tersebut dan tambahkan ke dalam `qa_map.txt` (beserta jawaban Anda). Semakin banyak referensi yang Anda masukkan, semakin pandai bot menjawab form lamaran kedepannya!

### `config.py`
Pengaturan teknis yang jarang diubah:
```python
SALARY_TYPE          = "monthly"    # Tipe gaji: monthly / yearly
MAX_APPLY_PER_SESSION = 99999       # Batas lamaran per sesi
DELAY_BETWEEN_APPLY  = (5, 12)     # Jeda antar apply (detik, acak)
DELAY_PAGE_LOAD      = 5           # Jeda load halaman (detik)
MAX_PAGES_PER_SEARCH = 5           # Maks halaman per keyword
CHROME_PROFILE_DIR   = "./bot_profile"
CHROME_PROFILE_NAME  = "Default"
```

---

## Menjalankan Bot

```bash
python auto_apply.py
```

Saat dijalankan, bot akan:
1. Menampilkan banner dan meload konfigurasi
2. Meminta input range gaji
3. Membuka Chrome, verifikasi sesi login
4. Mulai mencari dan melamar pekerjaan secara otomatis

Tekan `Ctrl+C` untuk menghentikan bot kapan saja.

---

## Lisensi

MIT License

---

**By [@muh-syaipullah](https://github.com/muh-syaipullah)**
