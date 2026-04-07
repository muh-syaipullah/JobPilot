"""
============================================================
  JobPilot - Automation Apply Job Tool
  by: https://github.com/muh-syaipullah

  Penggunaan:
    python auto_apply.py

  Konfigurasi eksternal:
    - qa_map.txt          : pasangan pertanyaan|jawaban
    - SEARCH_KEYWORDS.txt : daftar keyword pencarian
    - SEARCH_LOCATIONS.txt: daftar lokasi pencarian
    - config.py           : pengaturan teknis bot

  PENTING:
    1. Pastikan sudah login JobStreet di Chrome profile 'bot_profile'
    2. Pastikan Chrome terinstall
    3. Gunakan dengan bijak & risiko sendiri
============================================================
"""

import csv
import os
import sys
import time
import random
import logging
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import sys
import os

# Fix untuk CMD Windows agar bisa menampilkan Emoji UTF-8
if os.name == 'nt':
    os.system("chcp 65001 > nul")
sys.stdout.reconfigure(encoding='utf-8')

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
    WebDriverException,
)
from webdriver_manager.chrome import ChromeDriverManager

from config import *

# ============================================================
# SETUP LOGGING
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("bot_log.txt", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("JobStreetBot")

# ============================================================
# CONSTANTS
# ============================================================
BASE_URL = "https://id.jobstreet.com"


# ============================================================
# LOADER FUNCTIONS
# ============================================================
def load_qa_map(filepath="qa_map.txt"):
    """Muat QA map dari file teks dengan format: pertanyaan|jawaban"""
    qa = {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "|" not in line:
                    log.warning(f"   [WARN] Format tidak valid pada baris: '{line}' (harus 'pertanyaan|jawaban')")
                    continue
                question, answer = line.split("|", 1)
                qa[question.strip()] = answer.strip()
        log.debug(f"QA Map dimuat: {len(qa)} pasang dari '{filepath}'")  # debug only, tidak tampil di console
    except FileNotFoundError:
        log.warning(f"[WARN] File '{filepath}' tidak ditemukan. QA Map kosong.")
    except Exception as e:
        log.error(f"[ERROR] Gagal memuat QA Map dari '{filepath}': {e}")
    return qa


def load_keywords(filepath="SEARCH_KEYWORDS.txt"):
    """Muat daftar keyword pencarian dari file teks (satu keyword per baris)."""
    keywords = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                kw = line.strip()
                if kw and not kw.startswith("#"):
                    keywords.append(kw)
        if not keywords:
            raise ValueError("File kosong atau semua baris dikomentari.")
        log.debug(f"Keywords dimuat: {len(keywords)} dari '{filepath}'")  # debug only
    except FileNotFoundError:
        log.error(f"[ERROR] File '{filepath}' tidak ditemukan! Menggunakan keywords fallback dari config.py")
        from config import SEARCH_KEYWORDS
        keywords = SEARCH_KEYWORDS
    except Exception as e:
        log.error(f"[ERROR] Gagal memuat keywords dari '{filepath}': {e}")
        from config import SEARCH_KEYWORDS
        keywords = SEARCH_KEYWORDS
    return keywords


def load_locations(filepath="SEARCH_LOCATIONS.txt"):
    """Muat daftar lokasi pencarian dari file teks (satu lokasi per baris)."""
    locations = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                loc = line.strip()
                if loc and not loc.startswith("#"):
                    locations.append(loc)
        if not locations:
            raise ValueError("File kosong atau semua baris dikomentari.")
        log.debug(f"Locations dimuat: {len(locations)} dari '{filepath}'")  # debug only
    except FileNotFoundError:
        log.error(f"[ERROR] File '{filepath}' tidak ditemukan! Menggunakan locations fallback dari config.py")
        from config import SEARCH_LOCATIONS
        locations = SEARCH_LOCATIONS
    except Exception as e:
        log.error(f"[ERROR] Gagal memuat locations dari '{filepath}': {e}")
        from config import SEARCH_LOCATIONS
        locations = SEARCH_LOCATIONS
    return locations


class JobStreetBot:
    """Bot untuk auto apply pekerjaan di JobStreet Indonesia."""

    def __init__(self, salary_min, salary_max, keywords, locations, qa_map):
        self.driver = None
        self.wait = None
        self.applied_jobs = set()
        self.applied_count = 0
        self.skipped_count = 0
        self.error_count = 0
        self.session_start = datetime.now()

        # Konfigurasi dinamis
        self.salary_min  = salary_min
        self.salary_max  = salary_max
        self.keywords    = keywords
        self.locations   = locations
        self.qa_map      = qa_map

        # Load previously applied jobs
        self._load_applied_history()

    # -------------------------------------------------------
    # BROWSER SETUP
    # -------------------------------------------------------
    def _setup_browser(self):
        """Inisialisasi Chrome browser dengan opsi yang optimal."""
        log.info("[START] Mempersiapkan Chrome browser...")

        chrome_options = Options()

        # Basic options
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-infobars")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--lang=id-ID")

        # Anti-detection
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # Use existing Chrome profile if configured
        if CHROME_PROFILE_DIR:
            chrome_options.add_argument(f"--user-data-dir={CHROME_PROFILE_DIR}")
            chrome_options.add_argument(f"--profile-directory={CHROME_PROFILE_NAME}")
            log.info(f"[DIR] Menggunakan Chrome profile: {CHROME_PROFILE_NAME}")

        # Set user agent
        chrome_options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 15)

            # Anti-detection scripts
            self.driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {
                    "source": """
                        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                        Object.defineProperty(navigator, 'languages', {get: () => ['id-ID', 'id', 'en-US', 'en']});
                        Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                        window.chrome = { runtime: {} };
                    """
                },
            )

            log.info("[OK] Browser berhasil diinisialisasi!")
            return True

        except Exception as e:
            log.error(f"[ERROR] Gagal menginisialisasi browser: {e}")
            return False

    # -------------------------------------------------------
    # VERIFY SESSION (Cookie-based, no login needed)
    # -------------------------------------------------------
    def _verify_logged_in(self):
        """Verifikasi sesi login dari cookie yang tersimpan di Chrome profile."""
        log.info("[COOKIE] Memeriksa sesi login dari cookie...")
        try:
            self.driver.get(BASE_URL)
            self._random_delay(3, 5)
            current_url = self.driver.current_url

            # Jika diarahkan ke halaman login, sesi cookie sudah expired
            if "/oauth/login" in current_url or "/oauth/" in current_url:
                log.error("[ERROR] Sesi login sudah habis! Silakan login manual di folder 'bot_profile' terlebih dahulu.")
                log.error("   Cara: jalankan Chrome dengan profil bot_profile, login ke jobstreet.com, lalu tutup.")
                return False

            # Cek keberadaan elemen yang hanya muncul saat sudah login
            try:
                self.driver.find_element(
                    By.CSS_SELECTOR,
                    '[data-automation="header-profile"], '
                    '[data-automation="user-account-menu"], '
                    'a[href*="/profile"], '
                    '[aria-label*="Profile"], '
                    '[aria-label*="profil"]'
                )
                log.info("[OK] Login terdeteksi dari cookie!")
                return True
            except NoSuchElementException:
                # Halaman terbuka tapi tidak ada elemen profil,
                # asumsikan sudah login (bisa terjadi di beberapa halaman)
                if "jobstreet.com" in current_url and "/oauth" not in current_url:
                    log.info("[OK] Sesi aktif (cookie valid)!")
                    return True

            log.error("[ERROR] Tidak bisa memverifikasi login. Coba login ulang secara manual.")
            return False
        except Exception as e:
            log.error(f"[ERROR] Error saat verifikasi sesi: {e}")
            return False

    # -------------------------------------------------------
    # SEARCH JOBS
    # -------------------------------------------------------
    def search_jobs(self, keyword, location):
        """Cari pekerjaan berdasarkan keyword dan lokasi."""
        log.info(f"[SEARCH] Mencari: '{keyword}' di '{location}'...")

        # Build search URL
        params = {
            "q": keyword,
            "where": location,
        }

        if self.salary_min and self.salary_max:
            params["salaryrange"] = f"{self.salary_min}-{self.salary_max}"
            params["salarytype"] = SALARY_TYPE

        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        search_url = f"{BASE_URL}/jobs?{query_string}"

        log.info(f"[URL] URL: {search_url}")
        self.driver.get(search_url)
        self._random_delay(DELAY_PAGE_LOAD, DELAY_PAGE_LOAD + 3)

        return search_url

    # -------------------------------------------------------
    # GET JOB LISTINGS
    # -------------------------------------------------------
    def get_job_listings(self):
        """Ambil daftar pekerjaan dari halaman search results."""
        jobs = []

        try:
            # Tunggu job cards muncul
            self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "article"))
            )
            self._random_delay(1, 2)

            articles = self.driver.find_elements(By.CSS_SELECTOR, "article")
            log.info(f"[LIST] Ditemukan {len(articles)} lowongan di halaman ini")

            for idx, article in enumerate(articles):
                try:
                    job_info = self._extract_job_info(article, idx)
                    if job_info:
                        jobs.append(job_info)
                except StaleElementReferenceException:
                    log.warning(f"   [WARN] Job #{idx+1} stale, skip...")
                    continue
                except Exception as e:
                    log.warning(f"   [WARN] Error extract job #{idx+1}: {e}")
                    continue

        except TimeoutException:
            log.warning("[WARN] Tidak ada lowongan ditemukan di halaman ini")
        except Exception as e:
            log.error(f"[ERROR] Error saat get job listings: {e}")

        return jobs

    def _extract_job_info(self, article, idx):
        """Extract informasi pekerjaan dari article element."""
        job = {"element": article, "index": idx}

        try:
            title_el = article.find_element(
                By.CSS_SELECTOR, 'a[data-automation="jobTitle"]'
            )
            job["title"] = title_el.text.strip()
            job["url"] = title_el.get_attribute("href")
        except NoSuchElementException:
            return None

        try:
            company_el = article.find_element(
                By.CSS_SELECTOR, 'a[data-automation="jobCompany"]'
            )
            job["company"] = company_el.text.strip()
        except NoSuchElementException:
            job["company"] = "N/A"

        try:
            location_el = article.find_element(
                By.CSS_SELECTOR, 'a[data-automation="jobLocation"]'
            )
            job["location"] = location_el.text.strip()
        except NoSuchElementException:
            job["location"] = "N/A"

        try:
            salary_el = article.find_element(
                By.CSS_SELECTOR, '[data-automation="jobSalary"]'
            )
            job["salary"] = salary_el.text.strip()
        except NoSuchElementException:
            job["salary"] = "Tidak dicantumkan"

        return job

    # -------------------------------------------------------
    # APPLY JOB
    # -------------------------------------------------------
    def apply_to_job(self, job):
        """Apply ke satu pekerjaan."""
        title = job.get("title", "Unknown")
        company = job.get("company", "Unknown")
        job_url = job.get("url", "")

        # Skip jika sudah pernah apply
        job_id = self._get_job_id(job_url)
        if job_id in self.applied_jobs:
            log.info(f"   [SKIP] Sudah pernah apply: {title} di {company}")
            self.skipped_count += 1
            return False

        log.info(f"[APPLY] Mencoba apply: {title} di {company}")

        try:
            # Buka halaman detail pekerjaan
            self.driver.get(job_url)
            self._random_delay(DELAY_PAGE_LOAD, DELAY_PAGE_LOAD + 2)

            # Coba update lokasi akurat dari halaman detail
            try:
                detail_loc = self.driver.find_element(By.CSS_SELECTOR, '[data-automation="job-detail-location"]')
                loc_text = detail_loc.text.strip()
                if loc_text:
                    job["location"] = loc_text
            except Exception:
                pass

            # Cari tombol Apply/Quick Apply
            apply_btn = self._find_apply_button()

            if not apply_btn:
                log.warning(f"   [WARN] Tombol apply tidak ditemukan untuk: {title}")
                self.skipped_count += 1
                return False

            # Cek text tombol
            btn_text = apply_btn.text.strip().lower()
            log.info(f"   [BTN] Tombol ditemukan: '{apply_btn.text.strip()}'")

            # Klik apply
            try:
                self.driver.execute_script("arguments[0].scrollIntoView(true);", apply_btn)
                self._random_delay(0.5, 1)
                apply_btn.click()
            except ElementClickInterceptedException:
                self.driver.execute_script("arguments[0].click();", apply_btn)

            self._random_delay(3, 5)

            # Handle apply flow (Quick Apply biasanya langsung submit)
            success = self._handle_apply_flow()

            if success:
                self.applied_count += 1
                self.applied_jobs.add(job_id)
                self._log_applied_job(job)
                log.info(f"   [OK] BERHASIL apply: {title} di {company} (Total: {self.applied_count})")
                return True
            else:
                log.warning(f"   [WARN] Apply mungkin gagal/butuh input manual: {title}")
                self.skipped_count += 1
                return False

        except Exception as e:
            err_msg = str(e).split('\n')[0]
            log.error(f"   [ERROR] Error saat apply {title}: {err_msg}")
            
            # Recovery: Jika window tertutup / crash, pastikan pindah kembali ke window utama
            try:
                if len(self.driver.window_handles) > 0:
                    self.driver.switch_to.window(self.driver.window_handles[0])
            except Exception:
                pass
                
            self._take_screenshot(f"apply_error_{self.error_count}")
            self.error_count += 1
            return False

    def _find_apply_button(self):
        """Cari tombol apply di halaman detail pekerjaan."""
        selectors = [
            'a[data-automation="job-detail-apply"]',
            'button[data-automation="job-detail-apply"]',
            'a[data-automation="applyButton"]',
            'button[data-automation="applyButton"]',
        ]
        
        combined_selector = ', '.join(selectors)

        try:
            # Gunakan short wait (cukup 5 detik) karena loading halaman sudah di jeda sebelumnya.
            # Jika dalam 5 detik tidak ada tombol apply, artinya memang "Sudah Dilamar" atau dialihkan.
            short_wait = WebDriverWait(self.driver, 5)
            btn = short_wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, combined_selector))
            )
            return btn
        except (TimeoutException, NoSuchElementException):
            pass

        # Fallback: cari berdasarkan text selama 2 detik
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, "a") + self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                if btn.is_displayed():
                    text = btn.text.strip().lower()
                    if any(keyword in text for keyword in ["quick apply", "lamar", "apply", "lamar cepat", "apply now"]):
                        # Pastikan ia bukan teks "Applied" (Sudah dilamar)
                        if "applied" not in text and "sudah" not in text:
                            return btn
        except Exception:
            pass

        return None

    def _handle_apply_flow(self):
        """Handle proses apply setelah klik tombol apply."""
        try:
            self._random_delay(2, 4)
            
            # Pindah ke tab/window baru jika lamaran membuka tab baru
            main_window = self.driver.current_window_handle
            if len(self.driver.window_handles) > 1:
                for handle in self.driver.window_handles:
                    if handle != main_window:
                        self.driver.switch_to.window(handle)
                        self._random_delay(2, 3)
                        break

            # Loop untuk menangani multi-step application flow (Continue -> Cover Letter -> Submit)
            max_steps = 10
            for step in range(max_steps):
                # 1. Cari tombol "Don't include a cover letter" jika ada
                try:
                    cover_letter_labels = self.driver.find_elements(By.XPATH, "//span[contains(text(), \"Don't include a cover letter\") or contains(text(), \"Tanpa surat lamaran\")]/..")
                    if cover_letter_labels:
                        for label in cover_letter_labels:
                            if label.is_displayed():
                                try:
                                    self.driver.execute_script("arguments[0].click();", label)
                                    log.info("   [PAGE] Memilih 'Don't include a cover letter'")
                                    self._random_delay(1, 2)
                                    break
                                except Exception:
                                    pass
                except Exception:
                    pass

                # 1.5 Jawab kuesioner otomatis dari perusahaan (Radio & Input)
                # qa_map dimuat dari file qa_map.txt saat bot start
                try:
                    qa_map = self.qa_map

                    for q_text, answer in qa_map.items():
                        # Cek apakah pertanyaan ini muncul di layar
                        if self.driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]"):
                            
                            # Support bilingual (Inggris / Indonesia)
                            alt_answer = answer.lower()
                            if alt_answer == 'yes': alt_answer = 'ya'
                            elif alt_answer == 'no': alt_answer = 'tidak'
                            elif 'year' in alt_answer: alt_answer = alt_answer.replace('years', 'tahun').replace('year', 'tahun')
                            elif 'tahun' in alt_answer: alt_answer = alt_answer.replace('tahun', 'years')
                            
                            answers_to_try = list(set([answer.lower(), alt_answer]))
                            answered = False
                            
                            for ans in answers_to_try:
                                if answered: break
                                
                                # Strategi 1: Coba cari pilihan ganda (Radio/Label)
                                target_labels = self.driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]/ancestor::fieldset//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{ans}')]")
                                if not target_labels:
                                    target_labels = self.driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]/ancestor::div[contains(@class, 'field') or contains(@class, 'form')]//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{ans}')]")
                                
                                for label in target_labels:
                                    if label.is_displayed() and label.is_enabled():
                                        try:
                                            self.driver.execute_script("arguments[0].click();", label)
                                            log.info(f"   [OK] Menjawab pertanyaan '{q_text}' -> {ans} (Opsi/Radio)")
                                            self._random_delay(0.5, 1)
                                            answered = True
                                            break
                                        except Exception:
                                            continue
                                            
                                if answered: break

                                # Strategi 2: Jika ini dropdown (Select Box)
                                from selenium.webdriver.support.ui import Select
                                selects = self.driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]/ancestor::div[contains(@class, 'field') or contains(@class, 'question') or contains(@class, 'form')]//select")
                                if not selects:
                                    labels = self.driver.find_elements(By.XPATH, f"//label[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]")
                                    for lbl in labels:
                                        for_attr = lbl.get_attribute('for')
                                        if for_attr:
                                            try:
                                                sel = self.driver.find_element(By.ID, for_attr)
                                                if sel.tag_name == 'select':
                                                    selects.append(sel)
                                            except Exception:
                                                pass
                                                
                                for sel in selects:
                                    if sel.is_displayed() and sel.is_enabled():
                                        # Cari option dengan teks mirip
                                        try:
                                            # Coba exact match dulu, kalau gagal cari partial match di opsi
                                            options = sel.find_elements(By.TAG_NAME, 'option')
                                            for opt in options:
                                                if ans in opt.text.lower():
                                                    Select(sel).select_by_visible_text(opt.text)
                                                    log.info(f"   [OK] Memilih dropdown '{q_text}' -> {opt.text}")
                                                    self._random_delay(0.5, 1)
                                                    answered = True
                                                    break
                                            if answered: break
                                        except Exception:
                                            continue
                                            
                                if answered: break

                            if answered:
                                continue

                            # Strategi 3: Jika ini kolom isian bebas / angka (Text Input) (Dicoba jika Strategi 1 & 2 gagal)
                            inputs = self.driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]/ancestor::div[contains(@class, 'field') or contains(@class, 'question') or contains(@class, 'form')]//input[not(@type='radio') and not(@type='checkbox')]")
                            if not inputs:
                                labels = self.driver.find_elements(By.XPATH, f"//label[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), \"{q_text}\")]")
                                for lbl in labels:
                                    for_attr = lbl.get_attribute('for')
                                    if for_attr:
                                        try:
                                            inp = self.driver.find_element(By.ID, for_attr)
                                            inputs.append(inp)
                                        except Exception:
                                            pass

                            for inp in inputs:
                                if inp.is_displayed() and inp.is_enabled() and not inp.get_attribute('value'):
                                    try:
                                        inp.click()
                                        inp.clear()
                                        # Pakai opsi jawaban aslinya untuk diketik (lebih sopan/gramatikal)
                                        inp.send_keys(answer)
                                        log.info(f"   [OK] Mengisi text form '{q_text}' -> {answer}")
                                        self._random_delay(0.5, 1)
                                        break
                                    except Exception:
                                        continue
                except Exception:
                    pass

                # Cari apakah ada dropdown requirement yang belum terisi (biasanya butuh manual)
                # Jika ada, biarkan saja dan coba submit/continue

                # 2. Cari tombol Submit ("Submit application", "Kirim lamaran")
                submit_found = False
                submit_selectors = [
                    'button[data-automation="submit-application"]',
                    'button[data-automation="submitButton"]',
                    "//button[contains(., 'Submit') or contains(., 'Kirim')]"
                ]
                
                for selector in submit_selectors:
                    try:
                        if selector.startswith("//"):
                            btns = self.driver.find_elements(By.XPATH, selector)
                        else:
                            btns = self.driver.find_elements(By.CSS_SELECTOR, selector)
                            
                        for btn in btns:
                            if btn.is_displayed() and btn.is_enabled():
                                btn_text = btn.text.strip().lower()
                                if "submit" in btn_text or "kirim" in btn_text:
                                    log.info(f"   [SUBMIT] Mengklik submit: '{btn.text.strip()}'")
                                    self.driver.execute_script("arguments[0].click();", btn)
                                    submit_found = True
                                    break
                        if submit_found:
                            break
                    except Exception:
                        continue
                        
                if submit_found:
                    self._random_delay(3, 5)
                    break # Selesai karena sudah disubmit
                    
                # 3. Jika tidak ada submit, cari tombol Continue ("Continue", "Lanjut")
                continue_found = False
                continue_selectors = [
                    "//button[contains(., 'Continue') or contains(., 'Lanjut')]",
                    "//button[contains(., 'Review')]",
                    "//span[contains(text(), 'Continue') or contains(text(), 'Lanjut')]/.."
                ]
                
                for selector in continue_selectors:
                    try:
                        btns = self.driver.find_elements(By.XPATH, selector)
                        for btn in btns:
                            if btn.is_displayed() and btn.is_enabled():
                                text_val = btn.text.strip() if btn.text else "Continue"
                                log.info(f"   [NEXT] Mengklik navigasi form: '{text_val}'")
                                self.driver.execute_script("arguments[0].click();", btn)
                                continue_found = True
                                self._random_delay(2, 3)
                                break
                        if continue_found:
                            break
                    except Exception:
                        continue
                
                # Jika tidak ada tombol Continue atau Submit yang bisa di klik, berhenti
                if not submit_found and not continue_found:
                    self._random_delay(2, 3)
                    
            # Cek apakah ada konfirmasi/success message
            is_success = False
            try:
                success_indicators = [
                    '[data-automation="application-success"]',
                    "//*[contains(text(), 'Your application has been sent') or contains(text(), 'Lamaran terkirim') or contains(text(), 'Nice work')]"
                ]
                for indicator in success_indicators:
                    try:
                        if indicator.startswith("//"):
                            if self.driver.find_elements(By.XPATH, indicator): is_success = True
                        else:
                            if self.driver.find_elements(By.CSS_SELECTOR, indicator): is_success = True
                    except Exception:
                        continue
            except Exception:
                pass
                
            # Cek URL berubah (mungkin /success)
            new_url = self.driver.current_url
            if "/success" in new_url.lower():
                is_success = True

            # Jika membuka tab baru untuk apply, tutup tabnya dan kembali
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])

            if is_success:
                return True
            else:
                log.info("   [NAV] Tertahan di form, butuh input manual atau form unsupported")
                return False

        except Exception as e:
            log.warning(f"   [WARN] Error di apply flow: {e}")
            
            # Cleanup tab jika error
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
                
            return False

    # -------------------------------------------------------
    # PAGINATION
    # -------------------------------------------------------
    def go_to_next_page(self):
        """Navigasi ke halaman berikutnya."""
        try:
            # Cari tombol next page
            next_selectors = [
                'a[data-automation="page-next"]',
                'a[aria-label="Next"]',
                'a[aria-label="Selanjutnya"]',
                'li.next a',
            ]

            for selector in next_selectors:
                try:
                    next_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if next_btn.is_displayed() and next_btn.is_enabled():
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", next_btn)
                        self._random_delay(1, 2)
                        next_btn.click()
                        self._random_delay(DELAY_PAGE_LOAD, DELAY_PAGE_LOAD + 2)
                        log.info("[PAGE] Pindah ke halaman berikutnya")
                        return True
                except (NoSuchElementException, ElementClickInterceptedException):
                    continue

            # Fallback: cek URL dan tambahkan page parameter
            current_url = self.driver.current_url
            if "page=" in current_url:
                import re
                current_page = int(re.search(r"page=(\d+)", current_url).group(1))
                next_url = re.sub(r"page=\d+", f"page={current_page + 1}", current_url)
            else:
                separator = "&" if "?" in current_url else "?"
                next_url = f"{current_url}{separator}page=2"

            self.driver.get(next_url)
            self._random_delay(DELAY_PAGE_LOAD, DELAY_PAGE_LOAD + 2)

            # Cek apakah ada hasil di halaman baru
            try:
                self.driver.find_element(By.CSS_SELECTOR, "article")
                log.info("[PAGE] Pindah ke halaman berikutnya (via URL)")
                return True
            except NoSuchElementException:
                log.info("[PAGE] Tidak ada halaman berikutnya")
                return False

        except Exception as e:
            log.warning(f"[WARN] Gagal pindah halaman: {e}")
            return False

    # -------------------------------------------------------
    # MAIN EXECUTION LOOP
    # -------------------------------------------------------
    def run(self):
        """Jalankan bot auto apply."""
        log.info("=" * 60)
        log.info("[BOT] JobPilot - By github.com/muh-syaipullah")
        log.info("=" * 60)
        log.info(f"[TIME] Waktu mulai  : {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}")
        log.info(f"[SEARCH] Keywords     : {len(self.keywords)} keyword")
        log.info(f"[LOC] Lokasi       : {len(self.locations)} lokasi")
        log.info(f"[SALARY] Gaji         : Rp {self.salary_min:,.0f} - Rp {self.salary_max:,.0f}")
        log.info(f"[QA] QA Map       : {len(self.qa_map)} pasang pertanyaan")
        log.info(f"[TARGET] Max apply    : {MAX_APPLY_PER_SESSION}")
        log.info("=" * 60)

        # Setup browser
        if not self._setup_browser():
            return

        try:
            # Verifikasi sesi login dari cookie (tidak perlu input email/password)
            if not self._verify_logged_in():
                log.error("[ERROR] Sesi tidak valid! Bot berhenti.")
                return

            # Iterasi setiap kombinasi keyword & lokasi
            for keyword in self.keywords:
                for location in self.locations:
                    if self.applied_count >= MAX_APPLY_PER_SESSION:  # noqa
                        log.info(f"[TARGET] Sudah mencapai batas apply ({MAX_APPLY_PER_SESSION})")
                        break

                    log.info("=" * 50)
                    log.info(f"[SEARCH] Pencarian: '{keyword}' di '{location}'")
                    log.info("=" * 50)

                    self.search_jobs(keyword, location)

                    for page in range(1, MAX_PAGES_PER_SEARCH + 1):
                        if self.applied_count >= MAX_APPLY_PER_SESSION:
                            break

                        log.info(f"\n[PAGE] --- Halaman {page} ---")

                        jobs = self.get_job_listings()

                        if not jobs:
                            log.info("   Tidak ada lowongan di halaman ini")
                            break

                        for job in jobs:
                            if self.applied_count >= MAX_APPLY_PER_SESSION:
                                break

                            log.info(f"\n   [LIST] [{job['index']+1}/{len(jobs)}] {job['title']}")
                            log.info(f"      🏢 {job['company']}")
                            log.info(f"      [LOC] {job['location']}")
                            log.info(f"      [SALARY] {job['salary']}")

                            self.apply_to_job(job)
                            self._random_delay(*DELAY_BETWEEN_APPLY)

                        # Ke halaman berikutnya
                        if page < MAX_PAGES_PER_SEARCH:
                            # Kembali ke search results dulu (karena kita navigate ke job detail)
                            self.search_jobs(keyword, location)

                            # Navigasi ke halaman yang benar
                            if page > 1:
                                current_url = self.driver.current_url
                                separator = "&" if "?" in current_url else "?"
                                page_url = f"{current_url}{separator}page={page + 1}"
                                self.driver.get(page_url)
                                self._random_delay(DELAY_PAGE_LOAD, DELAY_PAGE_LOAD + 2)
                            else:
                                if not self.go_to_next_page():
                                    break

                if self.applied_count >= MAX_APPLY_PER_SESSION:
                    break

        except KeyboardInterrupt:
            log.info("\n\n[STOP] Bot dihentikan oleh user (Ctrl+C)")
        except Exception as e:
            log.error(f"\n[ERROR] Error fatal: {e}")
            self._take_screenshot("fatal_error")
        finally:
            self._print_summary()
            self._cleanup()

    # -------------------------------------------------------
    # UTILITY METHODS
    # -------------------------------------------------------
    def _random_delay(self, min_sec, max_sec):
        """Jeda acak untuk menghindari deteksi bot."""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)

    def _human_type(self, element, text):
        """Mengetik seperti manusia (dengan jeda antar karakter)."""
        element.clear()
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))

    def _get_job_id(self, url):
        """Extract job ID dari URL."""
        if not url:
            return str(random.randint(10000, 99999))
        # JobStreet URL biasanya: /job/12345678
        parts = url.rstrip("/").split("/")
        for part in reversed(parts):
            if part.isdigit():
                return part
        return url

    def _take_screenshot(self, name):
        """Ambil screenshot untuk debugging."""
        if SCREENSHOT_ON_ERROR:
            try:
                screenshot_dir = Path("screenshots")
                screenshot_dir.mkdir(exist_ok=True)
                filename = screenshot_dir / f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                self.driver.save_screenshot(str(filename))
                log.info(f"[SCREENSHOT] Screenshot disimpan: {filename}")
            except Exception:
                pass

    def _load_applied_history(self):
        """Load riwayat pekerjaan yang sudah di-apply."""
        if os.path.exists(LOG_FILE):
            try:
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        job_id = row.get("job_id", "")
                        if job_id:
                            self.applied_jobs.add(job_id)
                log.info(f"[DIR] Loaded {len(self.applied_jobs)} riwayat apply sebelumnya")
            except Exception:
                pass

    def _log_applied_job(self, job):
        """Simpan log pekerjaan yang berhasil di-apply."""
        file_exists = os.path.exists(LOG_FILE)

        try:
            with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["timestamp", "job_id", "title", "company", "location", "salary", "url"])

                job_id = self._get_job_id(job.get("url", ""))
                writer.writerow([
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    job_id,
                    job.get("title", "N/A"),
                    job.get("company", "N/A"),
                    job.get("location", "N/A"),
                    job.get("salary", "N/A"),
                    job.get("url", "N/A"),
                ])
        except Exception as e:
            log.warning(f"[WARN] Gagal log applied job: {e}")
            
        # Update file Excel secara otomatis
        try:
            from create_excel import update_excel
            update_excel()
        except Exception as e:
            log.warning(f"[WARN] Gagal update excel: {e}")

    def _print_summary(self):
        """Tampilkan ringkasan sesi."""
        duration = datetime.now() - self.session_start
        log.info("\n" + "=" * 60)
        log.info("[SUMMARY] RINGKASAN SESI")
        log.info("=" * 60)
        log.info(f"[DURATION]  Durasi        : {str(duration).split('.')[0]}")
        log.info(f"[OK] Berhasil apply : {self.applied_count} pekerjaan")
        log.info(f"[SKIP]  Dilewati      : {self.skipped_count} pekerjaan")
        log.info(f"[ERROR] Error          : {self.error_count} pekerjaan")
        log.info(f"[PAGE] Log tersimpan  : {LOG_FILE}")
        log.info("=" * 60)

    def _cleanup(self):
        """Bersihkan resources."""
        try:
            if self.driver:
                log.info("[SYS] Menutup browser...")
                self.driver.quit()
        except Exception:
            pass


# ============================================================
# ENTRY POINT
# ============================================================
if __name__ == "__main__":
    # ── Banner Branding ──────────────────────────────────────
    BORDER = "  " + "=" * 44
    print()
    print(BORDER)
    print("      JobPilot Bot")
    print("      Automation Apply Job Tool Jobstreet")
    print("      by: https://github.com/muh-syaipullah")
    print(BORDER)
    print()

    # ── Muat konfigurasi (silent di console, log ke file) ────
    keywords  = load_keywords("SEARCH_KEYWORDS.txt")
    locations = load_locations("SEARCH_LOCATIONS.txt")
    qa_map    = load_qa_map("qa_map.txt")

    print(f"  Keywords  : {len(keywords)} keyword")
    print(f"  Lokasi    : {len(locations)} lokasi")
    print(f"  QA Map    : {len(qa_map)} pasang Q&A")
    print()

    # ── Input gaji dinamis ───────────────────────────────────
    print("  Masukkan range gaji yang dicari:")
    while True:
        try:
            salary_min = int(input("    Gaji minimum (contoh: 5000000) : ").strip())
            salary_max = int(input("    Gaji maksimum (contoh: 7000000) : ").strip())
            if salary_min <= 0 or salary_max <= 0:
                print("    ! Nilai gaji harus lebih dari 0!")
                continue
            if salary_min > salary_max:
                print("    ! Gaji minimum tidak boleh lebih besar dari maksimum!")
                continue
            break
        except ValueError:
            print("    ! Input tidak valid, masukkan angka saja (tanpa titik/koma).")

    print()
    print(f"  Konfigurasi : Rp {salary_min:,.0f} - Rp {salary_max:,.0f}")
    print("  Info        : Ganti bahasa web menjadi bahasa inggris pada situs web id.jobstreet.com")
    print("  Info        : Tekan Ctrl+C untuk menghentikan bot kapan saja.")
    print(BORDER)
    print()

    # ── Jalankan bot ─────────────────────────────────────────
    bot = JobStreetBot(
        salary_min=salary_min,
        salary_max=salary_max,
        keywords=keywords,
        locations=locations,
        qa_map=qa_map,
    )
    bot.run()
