# ============================================================
# KONFIGURASI AUTO APPLY JOBSTREET
# Ubah sesuai kebutuhan Anda
# ============================================================

# --- Filter Gaji ---
SALARY_TYPE = "monthly"  # monthly / yearly

# --- Pengaturan Automation ---
MAX_APPLY_PER_SESSION = 99999999999999999  # Maksimal lamaran per sesi (Tidak Terbatas)
DELAY_BETWEEN_ACTIONS = (3, 7)            # Jeda acak (detik) antar aksi (min, max)
DELAY_BETWEEN_APPLY = (5, 12)             # Jeda acak (detik) antar apply (min, max)
DELAY_PAGE_LOAD = 5                       # Waktu tunggu halaman load (detik)
MAX_PAGES_PER_SEARCH = 5                  # Maksimal halaman per pencarian

# --- Chrome Options ---
import os
CHROME_PROFILE_DIR = os.path.join(os.getcwd(), "bot_profile")  # Folder profil Chrome
CHROME_PROFILE_NAME = "Default"

# --- Log ---
LOG_FILE = "applied_jobs.csv"  # File log hasil apply
SCREENSHOT_ON_ERROR = True     # Ambil screenshot saat error
