import eel
import os
import csv
import io
import calendar
import hashlib
import sqlite3
import random
from datetime import datetime, date
from database import get_connection, init_db

eel.init("web")

ACTIVE_USER_ID = None

def hash_pin(pin):
    """Hash PIN menggunakan SHA-256."""
    return hashlib.sha256(str(pin).strip().encode("utf-8")).hexdigest()

@eel.expose
def logout():
    """Hapus sesi user aktif."""
    global ACTIVE_USER_ID
    ACTIVE_USER_ID = None
    return {"status": "ok", "pesan": "Berhasil logout."}

@eel.expose
def registrasi(username, pin, budget_bulanan, persona="Anak Kos Lurus-Lurus Aja", target_tanggal=None):
    """Daftarkan user baru dengan validasi ketat, PIN ter-hash SHA-256, persona, dan target tanggal."""
    username_clean = str(username).strip() if username else ""
    pin_clean = str(pin).strip() if pin else ""

    if not username_clean:
        return {"status": "error", "pesan": "Username tidak boleh kosong."}
    if len(pin_clean) < 4:
        return {"status": "error", "pesan": "PIN minimal 4 digit. Ini keamanan, bukan tebak-tebakan."}

    try:
        budget_val = float(budget_bulanan)
        if budget_val < 0:
            return {"status": "error", "pesan": "Budget bulanan tidak boleh bernilai negatif."}
    except (ValueError, TypeError):
        return {"status": "error", "pesan": "Nominal budget tidak valid."}

    if not target_tanggal:
        today = date.today()
        _, last_day = calendar.monthrange(today.year, today.month)
        target_tanggal = date(today.year, today.month, last_day).strftime("%Y-%m-%d")

    persona_str = str(persona).strip() if persona else "Anak Kos Lurus-Lurus Aja"
    pin_hashed = hash_pin(pin_clean)

    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO users (username, pin, budget_bulanan, sisa_saldo, persona, target_tanggal)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username_clean, pin_hashed, budget_val, budget_val, persona_str, str(target_tanggal).strip())
        )
        conn.commit()
        return {"status": "ok", "pesan": f"Selamat datang di neraka finansial, {username_clean}."}
    except sqlite3.IntegrityError:
        return {"status": "error", "pesan": "Username sudah dipakai, pilih nama lain."}
    except Exception as e:
        return {"status": "error", "pesan": str(e)}
    finally:
        conn.close()

@eel.expose
def login(username, pin):
    """Validasi login user menggunakan hash SHA-256 (dengan migrasi otomatis dari plaintext)."""
    username_clean = str(username).strip() if username else ""
    pin_clean = str(pin).strip() if pin else ""

    if not username_clean or not pin_clean:
        return {"status": "error", "pesan": "Username dan PIN tidak boleh kosong."}

    pin_hashed = hash_pin(pin_clean)

    conn = get_connection()
    user = conn.execute(
        "SELECT id, username, pin, persona, target_tanggal, last_reset_at FROM users WHERE username = ?",
        (username_clean,)
    ).fetchone()

    if user:
        stored_pin = user["pin"]
        if stored_pin == pin_hashed or stored_pin == pin_clean:
            if stored_pin == pin_clean and stored_pin != pin_hashed:
                conn.execute("UPDATE users SET pin = ? WHERE id = ?", (pin_hashed, user["id"]))
                conn.commit()

            global ACTIVE_USER_ID
            ACTIVE_USER_ID = user["id"]
            conn.close()
            return {
                "status": "ok",
                "user_id": user["id"],
                "username": user["username"],
                "persona": user["persona"] if user["persona"] else "Anak Kos Lurus-Lurus Aja",
                "target_tanggal": user["target_tanggal"] if user["target_tanggal"] else None
            }

    conn.close()
    return {"status": "error", "pesan": "Username/PIN salah. Kayak hidupmu, salah terus."}

@eel.expose
def dapatkan_roasting(user_id, kategori_id, tipe="pengeluaran", nominal=None):
    """
    Mengambil roasting ekstrem berbasis multi-persona & kategori transaksi.
    - Multi-persona dipecah berdasarkan koma.
    - Prioritas 1: Combo Multi-Persona (jika user mencentang > 1 persona).
    - Prioritas 2: Pengeluaran Konsumtif (Kambuh vs Anak Lurus Terjerumus).
    - Prioritas 3: Kategori Harian Anak Kos.
    - Prioritas 4: Pemasukan (Kiriman Ortu, Hasil Proyek/Kerja, Ngutang/Pinjaman, Lainnya).
    - Modifier Konteks Otomatis: Ditambahkan di akhir kalimat pengeluaran jika terpenuhi.
    """
    if user_id is None:
        user_id = ACTIVE_USER_ID
    if user_id is None:
        return "Transaksi berhasil dicatat."

    user_id = int(user_id)
    conn = get_connection()

    try:
        user = conn.execute("SELECT persona, sisa_saldo, last_reset_at FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            return "Transaksi berhasil dicatat."

        persona_str = (user["persona"] if user and user["persona"] else "Anak Kos Lurus-Lurus Aja").strip()

        nama_kategori = None
        kat_id_int = None
        if isinstance(kategori_id, int) or (isinstance(kategori_id, str) and str(kategori_id).isdigit()):
            kat_id_int = int(kategori_id)
            kat = conn.execute("SELECT nama_kategori FROM kategori WHERE id = ?", (kat_id_int,)).fetchone()
            if kat:
                nama_kategori = kat["nama_kategori"]
        else:
            kat_nama_query = str(kategori_id).strip() if kategori_id else ""
            kat = conn.execute("SELECT id, nama_kategori FROM kategori WHERE nama_kategori = ?", (kat_nama_query,)).fetchone()
            if kat:
                kat_id_int = kat["id"]
                nama_kategori = kat["nama_kategori"]
            else:
                nama_kategori = kat_nama_query

        if not nama_kategori:
            nama_kategori = "Lain-lain"

        tipe_str = str(tipe).strip().lower() if tipe else "pengeluaran"

        if nominal is None:
            tx = conn.execute(
                """SELECT nominal FROM transaksi
                   WHERE user_id = ? AND tipe = ?
                   ORDER BY id DESC LIMIT 1""",
                (user_id, tipe_str)
            ).fetchone()
            nominal = tx["nominal"] if tx else 0

        bulan_ini = datetime.now().strftime("%Y-%m")
        last_reset = user["last_reset_at"] if user and "last_reset_at" in user.keys() and user["last_reset_at"] else ""
        frekuensi = 0
        if kat_id_int:
            cnt_row = conn.execute(
                """SELECT COUNT(*) as cnt FROM transaksi
                   WHERE user_id = ? AND kategori_id = ? AND tipe = 'pengeluaran'
                     AND tanggal LIKE ? AND tanggal >= ?""",
                (user_id, kat_id_int, f"{bulan_ini}%", last_reset)
            ).fetchone()
            if cnt_row:
                frekuensi = cnt_row["cnt"]
    finally:
        conn.close()

    try:
        nom_val = float(nominal)
        nominal_str = f"Rp {int(nom_val):,}".replace(",", ".")
    except Exception:
        nom_val = 0
        nominal_str = str(nominal)

    k_lower = nama_kategori.lower()

    if tipe_str in ["pemasukan", "masuk"]:
        if any(k in k_lower for k in ["ortu", "kiriman", "orang tua", "keluarga", "ayah", "ibu", "mama", "papa"]):
            return random.choice([
                f"Dana hibah {nominal_str} cair dari pusat! Ingat, ini jatah hidup sebulan, bukan dana darurat buat checkout keranjang Shopee hari ini.",
                f"Transferan {nominal_str} masuk! Mendadak rajin bales chat orang tua ya kalau tanggal segini?"
            ])
        elif any(k in k_lower for k in ["proyek", "kerja", "gaji", "freelance", "side hustle", "cuan", "upah"]):
            return random.choice([
                f"Tumben produktif dapat {nominal_str}! Jangan langsung merasa setara sama konglomerat, awet-awet uang keringat sendiri.",
                f"Cuan {nominal_str} mendarat! Awas, biasanya duit hasil kerja keras malah habis paling cepat buat 'self-reward' palsu."
            ])
        elif any(k in k_lower for k in ["ngutang", "pinjam", "pinjaman", "talangan", "pinjol", "hutang"]):
            return random.choice([
                f"Gali lubang baru sebesar {nominal_str}. Ngutang nggak bikin kamu kaya, cuma bikin namamu abadi di buku catatan teman.",
                f"Dapat talangan {nominal_str}. Ingat hukum alam: hari ini senyum terima transferan, awal bulan pusing ditagih."
            ])
        else:
            return (
                f"Rezeki nomplok {nominal_str} dari '{nama_kategori}' masuk dompet! "
                f"Langsung amankan ke tabungan, jangan gatal pengen langsung traktir orang sekampung!"
            )

    persona_list = [p.strip().lower() for p in persona_str.split(",") if p.strip()]

    has_perokok = any("perokok" in p or "asap" in p or "rokok" in p for p in persona_list)
    has_gamer = any("gamer" in p or "game" in p for p in persona_list)
    has_nongkrong = any("nongkrong" in p or "kopi" in p for p in persona_list)
    has_skincare = any("skincare" in p or "glowing" in p or "makeup" in p for p in persona_list)
    has_shopaholic = any("shopaholic" in p or "belanja" in p for p in persona_list)
    has_konser = any("konser" in p or "hiburan" in p for p in persona_list)

    active_personas = []
    if has_perokok: active_personas.append("perokok")
    if has_gamer: active_personas.append("gamer")
    if has_nongkrong: active_personas.append("nongkrong")
    if has_skincare: active_personas.append("skincare")
    if has_shopaholic: active_personas.append("shopaholic")
    if has_konser: active_personas.append("konser")

    is_only_lurus = (len(active_personas) == 0) or (len(persona_list) == 1 and any("lurus" in p for p in persona_list))

    is_kat_rokok = any(k in k_lower for k in ["rokok", "vape"])
    is_kat_game = any(k in k_lower for k in ["game", "top-up", "topup", "diamond"])
    is_kat_kopi = any(k in k_lower for k in ["kopi", "nongkrong", "cafe", "kafe"])
    is_kat_skincare = any(k in k_lower for k in ["skincare", "makeup", "kosmetik"])
    is_kat_belanja = any(k in k_lower for k in ["belanja online", "olshop", "shopee", "tokped", "belanja"])
    is_kat_konser = any(k in k_lower for k in ["konser", "hiburan", "tiket", "bioskop", "gaya hidup"])
    is_konsumtif = (is_kat_rokok or is_kat_game or is_kat_kopi or is_kat_skincare or is_kat_belanja or is_kat_konser)

    is_kat_makan = any(k in k_lower for k in ["makan", "f&b", "berat", "nasi", "warteg", "padang"])
    is_kat_infra = any(k in k_lower for k in ["infrastruktur", "inventaris", "sapu", "pel", "lampu"])
    is_kat_tagihan = any(k in k_lower for k in ["tagihan", "token", "air", "galon", "listrik", "sewa kos", "kos"]) and not is_kat_infra
    is_kat_tugas = any(k in k_lower for k in ["tugas", "print", "fotokopi", "makalah", "skripsi", "kuliah"])
    is_kat_mandi = any(k in k_lower for k in ["mandi", "sabun", "odol", "shampoo", "sampo", "sikat gigi"])
    is_kat_transport = any(k in k_lower for k in ["transport", "ojol", "bensin", "ongkos", "gojek", "grab", "maxim", "angkot"])

    KATEGORI_WAJIB = [
        "tagihan kos", "sewa kos", "tagihan (token",
        "tugas/print", "kebutuhan mandi", "infrastruktur kos", "kesehatan"
    ]
    is_wajib = any(kw in k_lower for kw in KATEGORI_WAJIB)

    roast_msg = None

    combo_options = []
    if has_perokok and has_nongkrong and (is_kat_rokok or is_kat_kopi):
        combo_options.extend([
            f"Keluar {nominal_str} lagi. Kombinasi maut: paru-paru diasapin, dompet dikeringin di kafe. Sampai akhir bulan nanti kamu bernapas pakai tenaga surya aja.",
            f"Nongkrong sambil ngebul habis {nominal_str}. Gaya udah kayak CEO startup, padahal saldo rekening tinggal angka cantik doang.",
            f"Duit {nominal_str} menguap jadi asap dan es kopi susu. Ginjal dan paru-paru kerja lembur, dompet langsung masuk UGD."
        ])
    if has_gamer and has_shopaholic and (is_kat_game or is_kat_belanja):
        combo_options.extend([
            f"Melayang {nominal_str}! Di game beli skin biar kelihatan sultan, di dunia nyata checkout keranjang sampai kurir hafal muka melasmu.",
            f"Duit {nominal_str} habis buat barang virtual dan paket COD. Karakter game-mu makin GG, karakter aslimu di kos makin kurus."
        ])
    if has_skincare and has_nongkrong and (is_kat_skincare or is_kat_kopi):
        combo_options.extend([
            f"Gesek {nominal_str} demi muka glowing dan foto estetik di kafe. Percuma feed Instagram rapi kalau isi kulkas kos cuma air putih dan es batu.",
            f"Keluar {nominal_str} lagi. Muka dirawat pakai serum mahal, tapi lambung disiksa pakai mie instan kuah dibagi dua."
        ])
    if has_perokok and has_gamer and (is_kat_rokok or is_kat_game):
        combo_options.append(
            f"Habis {nominal_str}. Tangan mabar, mulut ngebul, dompet sekarat. Lengkap sudah paket komplit penghancur dana bulanan anak kos."
        )
    if len(active_personas) >= 3 and is_konsumtif:
        combo_options.extend([
            f"Persona kamu diborong semua, sekarang keluar {nominal_str} lagi! Kamu ini mahasiswa atau mesin pembakar uang?",
            f"Semua hobi mahal dicentang, sekarang {nominal_str} melayang. Nanti akhir bulan jangan nangis di pojokan kamar kos ya!"
        ])

    if combo_options:
        roast_msg = random.choice(combo_options)

    if not roast_msg:
        if is_kat_rokok:
            if has_perokok:
                roast_msg = random.choice([
                    f"Penyakit lama kambuh! Keluar {nominal_str} buat beli asap. Beli nasi sayur 12 ribu mikirnya kayak mau KPR rumah, beli rokok tanpa kedip.",
                    f"Bakar duit {nominal_str} lagi. Paru-paru elit, lambung menjerit, akhir bulan ngemis korek sekaligus ngemis makan ke teman.",
                    f"Selamat, {nominal_str} resmi berubah jadi abu. Semoga kenyang menghirup nikotin pas tanggal tua nanti.",
                    f"Lancar banget keluar {nominal_str} buat sebat/liquid. Giliran patungan galon kos tiba-tiba hilang sinyal."
                ])
            elif is_only_lurus:
                roast_msg = random.choice([
                    f"Waduh! Anak kos lurus-lurus aja mulai terjerumus beli rokok/vape {nominal_str}? Awalnya 'coba-coba', ujung-ujungnya akhir bulan pinjam duit teman!",
                    f"Katanya anak baik-baik, kok keluar {nominal_str} buat urusan asap? Dompetmu belum siap menanggung pergaulan bebas ini."
                ])
            else:
                roast_msg = f"Beli rokok/vape {nominal_str} langsung bayar tanpa mikir. Paru-paru elit, lambung menjerit!"

        elif is_kat_kopi:
            if has_nongkrong:
                roast_msg = random.choice([
                    f"Kambuh lagi! Habis {nominal_str} di kafe. Ngopi 35 ribu demi numpang Wi-Fi dan colokan, padahal di kos air galon aja udah miring.",
                    f"Keluar {nominal_str} cuma buat es kopi yang 70%-nya es batu. Nongkrong elit, bayar kos pamit!",
                    f"Duit {nominal_str} melayang demi suasana estetik. Ingat, aesthetic nggak bisa dipakai bayar token listrik.",
                    f"Nongkrong lagi habis {nominal_str}. Kamu ini mahasiswa atau duta besar kedai kopi lokal?"
                ])
            elif is_only_lurus:
                roast_msg = random.choice([
                    f"Tumben anak alim mulai terjerumus ngopi estetik {nominal_str}? Sekali kena racun kafe, besok-besok air putih kos berasa hambar.",
                    f"Keluar {nominal_str} buat nongkrong. Hati-hati, dompetmu tipis kayak tisu kena kuah bakso."
                ])
            else:
                roast_msg = f"Ngopi estetik {nominal_str}, padahal sabun mandi di kosan udah dicampur air. Nongkrong elit, bayar kos pamit!"

        elif is_kat_game:
            if has_gamer:
                roast_msg = random.choice([
                    f"Penyakit lama kambuh! {nominal_str} hilang ditelan gacha. Skin baru nggak bikin IPK naik dan nggak bikin kenyang pas tanggal 25!",
                    f"Top-up {nominal_str} lancar jaya, giliran disuruh bayar kas kelas atau patungan print tugas pura-pura AFK.",
                    f"Duit {nominal_str} jadi pixel doang. Musuh di game ketar-ketir, ibu kos juga ketar-ketir nungguin uang sewa.",
                    f"Keluar {nominal_str} demi diamond. Selamat, kamu makin jago di land of dawn tapi makin kroco di dunia nyata."
                ])
            elif is_only_lurus:
                roast_msg = f"Astaga! Anak kos rajin mulai terjerumus top-up game {nominal_str}? Tobat sebelum saldo rekeningmu kena wipe out!"
            else:
                roast_msg = f"Top-up diamond {nominal_str} lancar jaya. Skin baru nggak bikin kenyang di akhir bulan!"

        elif is_kat_skincare:
            if has_skincare:
                roast_msg = random.choice([
                    f"Gesek {nominal_str} lagi demi kulit glass skin! Percuma muka memantulkan cahaya kalau saldo ATM memantulkan kesedihan.",
                    f"Habis {nominal_str} buat skincare. Skin barrier terjaga, financial barrier jebol total.",
                    f"Keluar {nominal_str} lagi. Muka glowing bersinar, masa depan dompet gelap gulita mode hemat daya.",
                    f"Beli skincare {nominal_str} langsung checkout, giliran beli lauk bergizi bilangnya 'lagi diet'."
                ])
            elif is_only_lurus:
                roast_msg = f"Lho! Anak kos lurus mulai terjerumus racun skincare {nominal_str}? Jangan sampai muka kinclong tapi lambung kena mental makan mie doang!"
            else:
                roast_msg = f"Beli skincare {nominal_str} buat glowingin muka. Percuma muka glowing kalau dompetmu dark mode!"

        elif is_kat_belanja:
            roast_msg = random.choice([
                f"Checkout {nominal_str} lagi! Dopamin belanja cuma 5 menit, penyesalannya awet sampai gajian bulan depan.",
                f"Keluar {nominal_str} buat paket online. Kurir ekspedisi senyum lebar, dompetmu nangis darah.",
                f"Bilangnya 'cuma lihat-lihat keranjang', tahu-tahu melayang {nominal_str}. Diskon tanggal kembar memang jebakan batman.",
                f"Duit {nominal_str} habis buat barang yang seminggu lagi cuma jadi pajangan di pojok kamar kos."
            ])

        elif is_kat_konser or (has_konser and any(k in k_lower for k in ["gaya hidup", "lifestyle"])):
            roast_msg = random.choice([
                f"Melayang {nominal_str} demi hiburan dan tiket! Suara habis buat sing-along, duit habis buat makan seminggu ke depan.",
                f"Keluar {nominal_str} buat senang-senang. Healing-nya dapet, tapi habis ini pusing mikirin cara bertahan hidup.",
                f"FOMO dibayar lunas sebesar {nominal_str}. Story Instagram rame, mutasi rekening sepi."
            ])

    if not roast_msg:
        if is_kat_makan:
            if nom_val <= 18000:
                roast_msg = f"Makan hemat {nominal_str}. Ini baru mental pejuang kos sejati—kenyang tanpa mengkhianati saldo."
            elif 18000 < nom_val <= 40000:
                roast_msg = f"Makan enak habis {nominal_str}. Syukurlah dipakai isi perut bukan isi gengsi, awet-awet ya kenyangnya."
            else:
                roast_msg = f"Sekali makan {nominal_str}?! Kamu makan nasi padang pakai lauk rendang 3 potong atau makan emas batangan?"

        elif is_kat_tagihan:
            roast_msg = random.choice([
                f"Bayar tagihan {nominal_str}. Selamat, kamu baru saja merasakan pahitnya simulasi menjadi orang dewasa.",
                f"Keluar {nominal_str} buat token/air. Tanpa ini kamar kosmu berubah jadi gua prasejarah.",
                f"Duit {nominal_str} melayang buat tagihan wajib. Nggak bisa di-skip kayak iklan YouTube."
            ])

        elif is_kat_tugas:
            roast_msg = random.choice([
                f"Tumben keluar {nominal_str} buat kuliah. Biasanya juga numpang nama doang di makalah kelompok.",
                f"Habis {nominal_str} buat print/tugas. Anggap saja investasi biar cepat lulus dan nggak jadi beban orang tua."
            ])

        elif is_kat_mandi:
            roast_msg = random.choice([
                f"Akhirnya beli sabun {nominal_str}. Kirain bulan ini niat mandi pakai air hujan dan doa.",
                f"Keluar {nominal_str} buat alat mandi. Bagus, miskin boleh tapi jangan sampai bau apek."
            ])

        elif is_kat_transport:
            roast_msg = random.choice([
                f"Keluar {nominal_str} buat transport. Jarak dekat aja naik ojol, kaki dikasih Tuhan buat jalan malah dianggurin.",
                f"Habis {nominal_str} di jalan. Ongkosnya lebih mahal daripada harga makan siangmu sendiri."
            ])

        elif is_kat_infra:
            roast_msg = f"Beli inventaris kos {nominal_str}. Mulia sekali, kamu mahasiswa apa merangkap marbot kosan?"

        else:
            roast_msg = f"Pengeluaran {nominal_str} buat '{nama_kategori}' tercatat. Ingat sisa hari bulan ini masih panjang, rem nafsumu!"

    modifiers = ""
    if not is_wajib:
        sisa_saldo_val = int(round(user["sisa_saldo"])) if user and user["sisa_saldo"] is not None else 0
        saldo_str = f"Rp {sisa_saldo_val:,}".replace(",", ".")

        if sisa_saldo_val <= 100000:
            modifiers += random.choice([
                f" [⚠️ WARNING: Sisa saldomu tinggal {saldo_str}, ini bukan transaksi, ini aksi bunuh diri finansial!]",
                f" [🚨 SADAR DIRI: Duit tinggal {saldo_str} masih aja jajan!]"
            ])

        if frekuensi >= 3:
            modifiers += f" (Catatan: Ini udah ke-{frekuensi} kalinya bulan ini kamu jajan di kategori ini!)"

        now = datetime.now()
        if now.day >= 20:
            modifiers += f" (Padahal udah tanggal {now.day}, nyali kamu gede banget jajan di tanggal tua!)"

        if now.hour >= 23 or now.hour <= 4:
            modifiers += f" (Transaksi jam {now.strftime('%H:%M')} malam—fix ini korban lapar tengah malam atau checkout impulsif!)"

    return roast_msg + modifiers

@eel.expose
def audit_dosa(user_id=None):
    """
    Audit dosa finansial cerdas: memisahkan pengeluaran wajib vs. konsumtif,
    mendeteksi bocor halus, dan menyesuaikan vonis dengan persona user.
    """
    if user_id is None:
        user_id = ACTIVE_USER_ID
    if user_id is None:
        return "Silakan login terlebih dahulu untuk audit dosa."

    user_id = int(user_id)
    conn = get_connection()
    bulan_ini = datetime.now().strftime("%Y-%m")

    user = conn.execute(
        "SELECT sisa_saldo, budget_bulanan, persona, COALESCE(last_reset_at, '') as batas_reset FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if not user:
        conn.close()
        return "User tidak ditemukan."

    sisa_saldo     = int(round(user["sisa_saldo"]))
    budget_bulanan = float(user["budget_bulanan"])
    persona_str    = (user["persona"] or "Anak Kos Lurus-Lurus Aja").strip()
    batas_reset    = user["batas_reset"] or ""

    saldo_str = f"Rp {sisa_saldo:,}".replace(",", ".")

    rows = conn.execute(
        """SELECT k.nama_kategori,
                  COALESCE(k.nama_kategori, 'Tanpa Kategori') as nama_kat,
                  SUM(t.nominal)  AS total_nominal,
                  COUNT(t.id)     AS frekuensi
           FROM transaksi t
           LEFT JOIN kategori k ON t.kategori_id = k.id
           WHERE t.user_id = ?
             AND t.tipe = 'pengeluaran'
             AND t.tanggal LIKE ?
             AND t.tanggal >= ?
           GROUP BY t.kategori_id
           ORDER BY total_nominal DESC""",
        (user_id, f"{bulan_ini}%", batas_reset)
    ).fetchall()

    conn.close()

    KATEGORI_WAJIB_KEYWORDS = [
        "tagihan kos", "sewa kos", "tagihan (token",
        "tugas/print", "kebutuhan mandi", "infrastruktur kos", "kesehatan"
    ]

    def is_wajib(nama):
        n = (nama or "").lower()
        return any(k in n for k in KATEGORI_WAJIB_KEYWORDS)

    list_wajib = []
    list_dosa  = []
    for r in rows:
        nama = r["nama_kat"] or "Tanpa Kategori"
        item = {
            "nama": nama,
            "total": int(r["total_nominal"]),
            "frekuensi": int(r["frekuensi"])
        }
        if is_wajib(nama):
            list_wajib.append(item)
        else:
            list_dosa.append(item)

    if not list_wajib and not list_dosa:
        return random.choice([
            "📋 HASIL AUDIT: Nihil! Belum ada pengeluaran tercatat. Kamu beneran bertapa di kamar kos atau emang saldo udah 0 dari lahir?",
            "📋 HASIL AUDIT: Kosong melompong! Dompetmu suci tanpa noda transaksi—entah karena super hemat atau karena nggak ada yang bisa dibelanjakan."
        ])

    if not list_dosa:
        total_wajib = sum(w["total"] for w in list_wajib)
        total_wajib_str = f"Rp {total_wajib:,}".replace(",", ".")
        return random.choice([
            f"😇 SERTIFIKAT ANAK KOS SUCI!\nTotal pengeluaranmu ({total_wajib_str}) murni buat kebutuhan wajib doang. Nggak ada dosa konsumtif tercatat! Ibu kos dan orang tuamu pasti bangga.",
            f"✨ AUDIT BERSIH TANPA DOSA!\nSemua duitmu ({total_wajib_str}) lari ke urusan wajib bertahan hidup. Pertahankan, jangan sampai tergoda promo tanggal kembar!"
        ])

    total_dosa = sum(d["total"] for d in list_dosa)

    top = list_dosa[0]
    kat_top  = top["nama"]
    nom_top  = top["total"]
    frek_top = top["frekuensi"]
    nom_top_str = f"Rp {nom_top:,}".replace(",", ".")
    persen   = int((nom_top / total_dosa) * 100) if total_dosa > 0 else 100

    bocor = None
    sorted_by_freq = sorted(list_dosa, key=lambda x: x["frekuensi"], reverse=True)
    for item in sorted_by_freq:
        if item["nama"].lower() != kat_top.lower() and item["frekuensi"] >= 3:
            bocor = item
            break

    persona_list = [p.strip().lower() for p in persona_str.split(",") if p.strip()]
    is_only_lurus = (len(persona_list) == 0 or
                     (len(persona_list) == 1 and "lurus" in persona_list[0]))
    kat_top_lower = kat_top.lower()

    PERSONA_MATCH = {
        "perokok": ["rokok", "vape"],
        "gamer":   ["game", "top-up", "topup", "diamond"],
        "nongkrong": ["kopi", "nongkrong", "cafe", "kafe"],
        "skincare": ["skincare", "makeup", "kosmetik"],
        "shopaholic": ["belanja online", "olshop", "shopee", "tokped", "belanja"],
        "konser": ["konser", "hiburan", "tiket", "bioskop"],
    }
    KONSUMTIF_KEYWORDS = ["rokok", "vape", "game", "top-up", "topup", "diamond",
                          "kopi", "nongkrong", "cafe", "kafe", "skincare", "makeup",
                          "belanja online", "belanja", "olshop"]

    persona_cocok = False
    for persona_key, keywords in PERSONA_MATCH.items():
        if any(persona_key in p for p in persona_list):
            if any(kw in kat_top_lower for kw in keywords):
                persona_cocok = True
                break

    is_kat_top_konsumtif = any(kw in kat_top_lower for kw in KONSUMTIF_KEYWORDS)

    pesan = random.choice([
        f"🔥 HASIL AUDIT DOSA FINANSIAL:\n1. Dosa Terbesar: '{kat_top}' — habis {nom_top_str} ({frek_top}x transaksi, {persen}% dari total jajanmu).",
        f"🚨 RAPOR MERAH DOMPETMU:\n1. Penyedot Saldo Utama: '{kat_top}' — melayang {nom_top_str} ({frek_top}x transaksi, makan porsi {persen}% dari pengeluaran konsumtifmu)."
    ])

    if bocor:
        kat_freq  = bocor["nama"]
        frek_freq = bocor["frekuensi"]
        nom_freq_str = f"Rp {bocor['total']:,}".replace(",", ".")
        pesan += f"\n2. Bocor Halus Paling Sering: '{kat_freq}' ({frek_freq}x transaksi, total {nom_freq_str}). Kecil-kecil tapi menggerogoti pelan-pelan!"

    if persona_cocok:
        pesan += f"\n3. Vonis Persona: Terbukti sah! Persona '{kat_top}' kamu bukan sekadar label, tapi memang sumber kebangkrutan utama."
    elif is_only_lurus and is_kat_top_konsumtif:
        pesan += f"\n3. Plot Twist: Ngakunya anak kos lurus-lurus aja, tapi catatan dosa terbesarnya malah di '{kat_top}'. Tobat sebelum terlambat!"

    if sisa_saldo <= 100000 or (budget_bulanan > 0 and sisa_saldo <= budget_bulanan * 0.2):
        pesan += f"\n💀 Status Akhir: Sisa saldomu tinggal {saldo_str}. Pantesan dompetmu sakaratul maut, rem total kategori '{kat_top}' sekarang juga!"
    elif budget_bulanan > 0 and sisa_saldo >= budget_bulanan * 0.5:
        pesan += f"\n⚠️ Status Akhir: Sisa saldo masih {saldo_str}. Mumpung belum sekarat, jangan sampai '{kat_top}' bikin kamu makan mie instan di akhir bulan!"
    else:
        pesan += f"\n⚡ Status Akhir: Sisa saldo tinggal {saldo_str}. Kurangi jajan di '{kat_top}' kalau masih mau bertahan sampai tanggal target!"

    if list_wajib:
        total_wajib = sum(w["total"] for w in list_wajib)
        total_wajib_str = f"Rp {total_wajib:,}".replace(",", ".")
        pesan += f"\n(Info: Pengeluaran wajib sebesar {total_wajib_str} seperti kos/tagihan/tugas tidak dihitung sebagai dosa.)"

    return pesan

@eel.expose
def tambah_transaksi(nominal, kategori_id, tipe, catatan=""):
    """
    Tambahkan transaksi baru dengan validasi sesi dan nominal > 0.
    Menyimpan catatan opsional.
    """
    global ACTIVE_USER_ID
    if ACTIVE_USER_ID is None:
        return {"status": "error", "pesan": "Sesi habis atau belum login."}

    try:
        nominal_val = float(nominal)
        if nominal_val <= 0:
            return {"status": "error", "pesan": "Nominal transaksi harus lebih dari 0."}
    except (ValueError, TypeError):
        return {"status": "error", "pesan": "Nominal transaksi tidak valid."}

    tipe_str = str(tipe).strip().lower()
    if tipe_str not in ["pengeluaran", "pemasukan"]:
        return {"status": "error", "pesan": "Tipe transaksi harus pengeluaran atau pemasukan."}

    catatan_clean = str(catatan).strip() if catatan else ""

    conn = get_connection()
    try:
        resolved_kat_id = None
        if isinstance(kategori_id, str) and not kategori_id.isdigit():
            kat_row = conn.execute("SELECT id FROM kategori WHERE nama_kategori = ?", (kategori_id,)).fetchone()
            if kat_row:
                resolved_kat_id = kat_row["id"]
            else:
                cur = conn.execute("INSERT INTO kategori (nama_kategori, tipe) VALUES (?, ?)", (kategori_id, tipe_str))
                resolved_kat_id = cur.lastrowid
        else:
            resolved_kat_id = int(kategori_id)

        tanggal = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn.execute(
            """INSERT INTO transaksi (user_id, kategori_id, nominal, tipe, tanggal, catatan)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (ACTIVE_USER_ID, resolved_kat_id, nominal_val, tipe_str, tanggal, catatan_clean if catatan_clean else None)
        )

        if tipe_str == "pengeluaran":
            conn.execute(
                "UPDATE users SET sisa_saldo = sisa_saldo - ? WHERE id = ?",
                (nominal_val, ACTIVE_USER_ID)
            )
        elif tipe_str == "pemasukan":
            conn.execute(
                "UPDATE users SET sisa_saldo = sisa_saldo + ? WHERE id = ?",
                (nominal_val, ACTIVE_USER_ID)
            )

        conn.commit()

        roasting = dapatkan_roasting(ACTIVE_USER_ID, resolved_kat_id, tipe_str, nominal=nominal_val)
        pesan_transaksi = (
            "Transaksi tercatat. Dompetmu menangis."
            if tipe_str == "pengeluaran"
            else "Pemasukan tercatat. Dompetmu sedikit bernapas."
        )

        return {
            "status": "ok",
            "pesan": pesan_transaksi,
            "roasting": roasting
        }
    except Exception as e:
        return {"status": "error", "pesan": str(e)}
    finally:
        conn.close()

@eel.expose
def edit_transaksi(tx_id, nominal, kategori_id, tipe, catatan=""):
    """
    Edit transaksi yang sudah ada:
    1. Validasi user aktif dan nominal > 0.
    2. Ambil transaksi lama milik user.
    3. Hitung selisih saldo (delta):
       batalkan lama (+old_nom jika keluar, -old_nom jika masuk)
       terapkan baru (-new_nom jika keluar, +new_nom jika masuk).
    4. Update baris transaksi dan users.sisa_saldo.
    """
    global ACTIVE_USER_ID
    if ACTIVE_USER_ID is None:
        return {"status": "error", "pesan": "Sesi habis atau belum login."}

    try:
        nominal_val = float(nominal)
        if nominal_val <= 0:
            return {"status": "error", "pesan": "Nominal transaksi harus lebih dari 0."}
    except (ValueError, TypeError):
        return {"status": "error", "pesan": "Nominal transaksi tidak valid."}

    tipe_str = str(tipe).strip().lower()
    if tipe_str not in ["pengeluaran", "pemasukan"]:
        return {"status": "error", "pesan": "Tipe transaksi harus pengeluaran atau pemasukan."}

    catatan_clean = str(catatan).strip() if catatan else ""

    conn = get_connection()
    try:
        old_tx = conn.execute(
            "SELECT id, nominal, tipe FROM transaksi WHERE id = ? AND user_id = ?",
            (int(tx_id), ACTIVE_USER_ID)
        ).fetchone()

        if not old_tx:
            return {"status": "error", "pesan": "Transaksi tidak ditemukan atau bukan milikmu."}

        old_nominal = float(old_tx["nominal"])
        old_tipe = str(old_tx["tipe"]).lower()

        resolved_kat_id = None
        if isinstance(kategori_id, str) and not kategori_id.isdigit():
            kat_row = conn.execute("SELECT id FROM kategori WHERE nama_kategori = ?", (kategori_id,)).fetchone()
            if kat_row:
                resolved_kat_id = kat_row["id"]
            else:
                cur = conn.execute("INSERT INTO kategori (nama_kategori, tipe) VALUES (?, ?)", (kategori_id, tipe_str))
                resolved_kat_id = cur.lastrowid
        else:
            resolved_kat_id = int(kategori_id)

        reversal = old_nominal if old_tipe == "pengeluaran" else -old_nominal
        impact = -nominal_val if tipe_str == "pengeluaran" else nominal_val
        delta = reversal + impact

        conn.execute(
            """UPDATE transaksi
               SET nominal = ?, kategori_id = ?, tipe = ?, catatan = ?
               WHERE id = ? AND user_id = ?""",
            (nominal_val, resolved_kat_id, tipe_str, catatan_clean if catatan_clean else None, int(tx_id), ACTIVE_USER_ID)
        )

        conn.execute(
            "UPDATE users SET sisa_saldo = sisa_saldo + ? WHERE id = ?",
            (delta, ACTIVE_USER_ID)
        )

        conn.commit()
        return {"status": "ok", "pesan": "Transaksi berhasil diperbarui."}
    except Exception as e:
        return {"status": "error", "pesan": str(e)}
    finally:
        conn.close()

@eel.expose
def hapus_transaksi(tx_id):
    """
    Hapus transaksi milik user aktif dan pulihkan sisa_saldo ke tabel users.
    """
    global ACTIVE_USER_ID
    if ACTIVE_USER_ID is None:
        return {"status": "error", "pesan": "Sesi habis atau belum login."}

    conn = get_connection()
    try:
        tx = conn.execute(
            "SELECT id, nominal, tipe FROM transaksi WHERE id = ? AND user_id = ?",
            (int(tx_id), ACTIVE_USER_ID)
        ).fetchone()

        if not tx:
            return {"status": "error", "pesan": "Transaksi tidak ditemukan atau bukan milikmu."}

        nominal = float(tx["nominal"])
        tipe = str(tx["tipe"]).lower()

        conn.execute("DELETE FROM transaksi WHERE id = ? AND user_id = ?", (int(tx_id), ACTIVE_USER_ID))

        if tipe == "pengeluaran":
            conn.execute("UPDATE users SET sisa_saldo = sisa_saldo + ? WHERE id = ?", (nominal, ACTIVE_USER_ID))
        elif tipe == "pemasukan":
            conn.execute("UPDATE users SET sisa_saldo = sisa_saldo - ? WHERE id = ?", (nominal, ACTIVE_USER_ID))

        conn.commit()
        return {"status": "ok", "pesan": "Transaksi berhasil dihapus dan saldo telah dipulihkan."}
    except Exception as e:
        return {"status": "error", "pesan": str(e)}
    finally:
        conn.close()

@eel.expose
def reset_budget(budget_baru, hapus_riwayat=False):
    """
    Reset budget bulanan.
    Jika hapus_riwayat True: hapus bersih riwayat transaksi user.
    Jika False: simpan last_reset_at di users agar riwayat lama diarsipkan.
    """
    global ACTIVE_USER_ID
    if ACTIVE_USER_ID is None:
        return {"status": "error", "pesan": "Sesi habis atau belum login."}

    try:
        budget_val = float(budget_baru)
        if budget_val < 0:
            return {"status": "error", "pesan": "Budget tidak boleh bernilai negatif."}
    except (ValueError, TypeError):
        return {"status": "error", "pesan": "Nominal budget tidak valid."}

    is_hapus = (hapus_riwayat is True or str(hapus_riwayat).lower() in ["true", "1"])
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    try:
        if is_hapus:
            conn.execute("DELETE FROM transaksi WHERE user_id = ?", (ACTIVE_USER_ID,))
            conn.execute(
                "UPDATE users SET budget_bulanan = ?, sisa_saldo = ?, last_reset_at = ? WHERE id = ?",
                (budget_val, budget_val, now_str, ACTIVE_USER_ID)
            )
            pesan = f"Budget di-reset ke Rp {int(budget_val):,}. Seluruh riwayat transaksi telah dihapus.".replace(",", ".")
        else:
            conn.execute(
                "UPDATE users SET budget_bulanan = ?, sisa_saldo = ?, last_reset_at = ? WHERE id = ?",
                (budget_val, budget_val, now_str, ACTIVE_USER_ID)
            )
            pesan = f"Budget di-reset ke Rp {int(budget_val):,}. Riwayat transaksi lama diarsipkan.".replace(",", ".")

        conn.commit()
        return {"status": "ok", "pesan": pesan}
    except Exception as e:
        return {"status": "error", "pesan": str(e)}
    finally:
        conn.close()

@eel.expose
def ambil_semua_transaksi():
    """Ambil semua transaksi milik user aktif setelah batas last_reset_at."""
    if ACTIVE_USER_ID is None:
        return []

    conn = get_connection()
    rows = conn.execute(
        """SELECT t.id, t.kategori_id, t.nominal, t.tipe, t.tanggal,
                  COALESCE(t.catatan, '') AS catatan,
                  k.nama_kategori, k.tipe AS kategori_tipe
           FROM transaksi t
           JOIN users u ON t.user_id = u.id
           LEFT JOIN kategori k ON t.kategori_id = k.id
           WHERE t.user_id = ?
             AND t.tanggal >= COALESCE(u.last_reset_at, '')
           ORDER BY t.tanggal DESC""",
        (ACTIVE_USER_ID,)
    ).fetchall()
    conn.close()

    return [dict(row) for row in rows]

@eel.expose
def export_csv(bulan="all", kategori="all"):
    """
    Export riwayat transaksi milik user aktif ke format CSV (mengikuti filter bulan & kategori).
    Mengembalikan string CSV beserta nama file untuk diunduh oleh frontend.
    """
    if ACTIVE_USER_ID is None:
        return {"status": "error", "pesan": "Sesi habis atau belum login."}

    conn = get_connection()
    try:
        user = conn.execute("SELECT username FROM users WHERE id = ?", (ACTIVE_USER_ID,)).fetchone()
        username = user["username"] if user else "user"

        query = """
            SELECT t.tanggal,
                   COALESCE(k.nama_kategori, '-') AS nama_kategori,
                   COALESCE(t.catatan, '') AS catatan,
                   t.tipe,
                   t.nominal
            FROM transaksi t
            JOIN users u ON t.user_id = u.id
            LEFT JOIN kategori k ON t.kategori_id = k.id
            WHERE t.user_id = ?
              AND t.tanggal >= COALESCE(u.last_reset_at, '')
        """
        params = [ACTIVE_USER_ID]

        bulan_clean = str(bulan).strip() if bulan else "all"
        kategori_clean = str(kategori).strip() if kategori else "all"

        if bulan_clean and bulan_clean != "all":
            query += " AND t.tanggal LIKE ?"
            params.append(f"{bulan_clean}%")

        if kategori_clean and kategori_clean != "all":
            query += " AND k.nama_kategori = ?"
            params.append(kategori_clean)

        query += " ORDER BY t.tanggal DESC"
        rows = conn.execute(query, tuple(params)).fetchall()

        if not rows:
            return {"status": "error", "pesan": "Tidak ada riwayat transaksi untuk di-export."}

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["No", "Tanggal", "Kategori", "Catatan", "Tipe", "Nominal (Rp)"])

        for idx, r in enumerate(rows, start=1):
            nom = float(r["nominal"])
            nom_clean = int(nom) if nom.is_integer() else nom
            writer.writerow([
                idx,
                r["tanggal"],
                r["nama_kategori"],
                r["catatan"],
                str(r["tipe"]).capitalize(),
                nom_clean
            ])

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_user = "".join(c for c in username if c.isalnum() or c in ("_", "-")) or "user"
        filename = f"BERTAHAN_riwayat_{safe_user}_{timestamp}.csv"

        return {
            "status": "ok",
            "filename": filename,
            "csv": buf.getvalue(),
            "count": len(rows),
            "pesan": f"Berhasil mengexport {len(rows)} transaksi ke {filename}!"
        }
    except Exception as e:
        return {"status": "error", "pesan": f"Gagal export CSV: {str(e)}"}
    finally:
        conn.close()

@eel.expose
def ambil_kategori():
    """Return semua kategori beserta tipe (pemasukan/pengeluaran)."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, nama_kategori, tipe FROM kategori "
        "ORDER BY CASE WHEN LOWER(TRIM(nama_kategori)) IN ('lain-lain', 'lainnya') THEN 1 ELSE 0 END, id ASC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@eel.expose
def hitung_status_bertahan(user_id=None):
    """
    Hitung status kemampuan bertahan hidup user berdasarkan target tanggal dan sisa saldo.
    - Jika target_date < today: peringatan target sudah lewat.
    - 4 Kondisi berurutan (Sultan, Aman, Warning, Kritis).
    """
    if user_id is None:
        user_id = ACTIVE_USER_ID
    if user_id is None:
        return "Silakan login terlebih dahulu untuk menghitung status bertahan."

    user_id = int(user_id)
    conn = get_connection()
    user = conn.execute(
        "SELECT sisa_saldo, budget_bulanan, target_tanggal FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()
    conn.close()

    if not user:
        return "User tidak ditemukan."

    sisa_saldo = int(round(user["sisa_saldo"]))
    today = date.today()

    target_str = user["target_tanggal"] if "target_tanggal" in user.keys() else None
    if target_str and str(target_str).strip():
        try:
            target_date = datetime.strptime(str(target_str).strip(), "%Y-%m-%d").date()
        except Exception:
            _, last_day = calendar.monthrange(today.year, today.month)
            target_date = date(today.year, today.month, last_day)
    else:
        _, last_day = calendar.monthrange(today.year, today.month)
        target_date = date(today.year, today.month, last_day)

    selisih = (target_date - today).days

    if target_date < today:
        return f"⏰ TARGET LEWAT! Tanggal targetmu sudah lewat {abs(selisih)} hari yang lalu. Segera klik 'ubah tanggal' di atas biar hitungan nggak ngaco!"

    sisa_hari_target = selisih if selisih > 0 else 1

    mampu_normal = sisa_saldo // 50000 if sisa_saldo > 0 else 0
    mampu_survival = sisa_saldo // 20000 if sisa_saldo > 0 else 0

    if mampu_normal >= sisa_hari_target * 2 and sisa_saldo > 0:
        return (
            f"👑 SULTAN DETECTED! Sisa {sisa_hari_target} hari lagi menuju tanggal target, "
            f"tapi uangmu cukup buat {mampu_normal} hari! Kamu sultan banget, ingat untuk nabung, sedekah, atau beli Bitcoin wkwk."
        )
    elif mampu_normal >= sisa_hari_target and sisa_saldo > 0:
        return (
            f"😎 Aman bos! Sisa {sisa_hari_target} hari lagi menuju tanggal target, "
            f"uangmu cukup untuk gaya hidup Nasi Padang tiap hari ({mampu_normal} hari)."
        )
    elif mampu_survival >= sisa_hari_target and sisa_saldo > 0:
        return (
            f"⚠️ Warning! Sisa {sisa_hari_target} hari lagi, "
            f"tapi kalau maksa makan luar terus uangmu cuma tahan {mampu_normal} hari. "
            f"Segera turun kasta masak sendiri biar bisa BERTAHAN!"
        )
    else:
        return (
            f"🚨 KRITIS! Sisa {sisa_hari_target} hari lagi, "
            f"tapi uangmu cuma tahan {mampu_survival} hari walau cuma makan mie instan. "
            f"Siap-siap puasa Daud atau ngutang teman!"
        )

@eel.expose
def update_target_tanggal(user_id=None, tanggal_baru=None):
    """Memperbarui target tanggal bertahan hidup user di database."""
    global ACTIVE_USER_ID
    if tanggal_baru is None:
        tanggal_baru = user_id
        user_id = ACTIVE_USER_ID
    elif user_id is None:
        user_id = ACTIVE_USER_ID

    if user_id is None:
        return {"status": "error", "pesan": "Sesi habis atau belum login."}

    user_id = int(user_id)
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE users SET target_tanggal = ? WHERE id = ?",
            (str(tanggal_baru).strip(), user_id)
        )
        conn.commit()
        return {"status": "ok", "pesan": f"Target tanggal berhasil diperbarui ke {tanggal_baru}."}
    except Exception as e:
        return {"status": "error", "pesan": str(e)}
    finally:
        conn.close()

@eel.expose
def hitung_sisa_hari():
    """Alias pemanggil hitung_status_bertahan untuk kompatibilitas frontend."""
    return hitung_status_bertahan(ACTIVE_USER_ID)

@eel.expose
def get_user_info():
    """Return info user aktif termasuk persona, target_tanggal, dan last_reset_at."""
    if ACTIVE_USER_ID is None:
        return None

    conn = get_connection()
    user = conn.execute(
        "SELECT id, username, budget_bulanan, sisa_saldo, persona, target_tanggal, last_reset_at FROM users WHERE id = ?",
        (ACTIVE_USER_ID,)
    ).fetchone()
    conn.close()

    if user:
        return dict(user)
    return None

@eel.expose
def set_persona(user_id=None, persona="Anak Kos Lurus-Lurus Aja"):
    """Update persona user di database (mendukung multi-persona string dipisahkan koma)."""
    global ACTIVE_USER_ID
    if user_id is None:
        user_id = ACTIVE_USER_ID
    if user_id is None:
        return {"status": "error", "pesan": "Belum login."}

    user_id = int(user_id)
    persona_str = str(persona).strip() if persona else "Anak Kos Lurus-Lurus Aja"

    conn = get_connection()
    conn.execute("UPDATE users SET persona = ? WHERE id = ?", (persona_str, user_id))
    conn.commit()
    conn.close()
    return {"status": "ok", "pesan": f"Persona berhasil diperbarui: {persona_str}."}

if __name__ == "__main__":
    init_db()

    print("🔥 BERTAHAN.ID siap meluncur...")
    print("   Menutup browser = menutup aplikasi.")

    eel.start(
        "index.html",
        size=(1000, 720),
        port=8069,
        mode="chrome"
    )
