

var ROAST_LINES = [
    "Beli kopi lagi? Mesin espresso aja nggak semahal kebiasaanmu.",
    "Gajian tanggal 1, tanggal 5 udah makan indomie. Speedrun kemiskinan.",
    "Saldo kamu lebih tipis dari dinding kos.",
    "Pengeluaran 'Gaya Hidup'-mu tinggi banget buat orang yang gayanya gitu-gitu aja.",
    "Nabung? Kamu? Hahaha. Lelucon terbaik hari ini.",
    "Kalau uang bisa bicara, punyamu udah teriak minta tolong dari kemarin.",
    "Transport Rp50.000? Kamu naik apa, helikopter ojol?",
    "Kategori 'Lain-lain' itu alibi buat pengeluaran yang malu kamu akui, kan?",
    "Budget bulananmu aja nggak cukup buat langganan streaming. Priorities, bestie.",
    "Orang bilang uang bukan segalanya. Tapi kamu emang nggak punya dua-duanya.",
    "Struk belanjamu lebih panjang dari daftar prestasimu.",
    "Kamu nggak miskin, cuma sedang berlatih jadi minimalis. Secara paksa.",
    "Dompetmu kayak hatimu — kosong dan penuh penyesalan.",
    "Kalau hemat itu olahraga, kamu nggak pernah ngangkat beban.",
    "Setiap kali kamu bilang 'sekali ini aja', malaikat pencatat keuangan menangis.",
    "F&B lagi, F&B lagi. Kamu makan kayak besok nggak ada.",
    "Baru gajian udah belanja online? Dopamine-mu mahal juga ya.",
    "Status finansialmu: antara 'makan nasi putih doang' dan 'pinjam temen'.",
    "Wi-Fi kos lemot dikit langsung lari ke kafe, padahal saldo ATM lebih lemot lagi.",
    "Tanggal tua adalah waktu di mana air galon terasa seperti minuman isotonik mewah.",
    "Kamu bukan lagi hemat, kamu memang sedang diblokir oleh keadaan ekonomi.",
    "Notifikasi paling horor bukan chat dosen, tapi notif m-banking saldo di bawah Rp 50.000.",
    "Beli es kopi susu setiap hari, lalu heran kenapa akhir bulan cuma sanggup beli nasi garam.",
    "Dompetmu butuh CPR, tapi kamu malah ngajak dia jalan-jalan ke pusat perbelanjaan.",
    "Cita-cita financial freedom, kelakuan masih budak promo gratis ongkir.",
    "Setiap kamu scan QRIS, malaikat pencatat anggaran langsung menghela napas panjang.",
    "Anak kos sejati tahu rasanya menghitung koin receh di saku celana demi beli mie instan.",
    "Jangan sok traktir teman kalau token listrik kosmu aja udah bunyi tit-tit-tit!"
];

var DAFTAR_KATEGORI = [];
var RAW_TRANSAKSI_DATA = [];
var EDITING_TX_ID = null;

function formatRupiah(angka) {
    var num = parseFloat(angka) || 0;
    return "Rp " + num.toLocaleString("id-ID", {
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    });
}

function formatTanggal(str) {
    if (!str) return "-";
    var d = new Date(str.replace(" ", "T"));
    var bulan = ["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"];
    return d.getDate() + " " + bulan[d.getMonth()] + " " + d.getFullYear()
         + ", " + String(d.getHours()).padStart(2, "0")
         + ":" + String(d.getMinutes()).padStart(2, "0");
}

function formatTanggalTarget(str) {
    if (!str) return "-";
    var parts = str.split("-");
    if (parts.length === 3) {
        var d = parseInt(parts[2], 10);
        var m = parseInt(parts[1], 10) - 1;
        var y = parts[0];
        var bulan = ["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"];
        return d + " " + (bulan[m] || parts[1]) + " " + y;
    }
    return str;
}

function showMessage(elementId, text, isError) {
    var el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = text;
    el.className = "message-box show" + (isError ? " error" : "");
    setTimeout(function() {
        el.className = "message-box";
        el.textContent = "";
    }, 4000);
}

function setupPersonaCheckboxes(containerId) {
    var container = document.getElementById(containerId);
    if (!container) return;
    var cbs = container.querySelectorAll('input[type="checkbox"]');
    var lurusCb = container.querySelector('input[value="Anak Kos Lurus-Lurus Aja"]');

    cbs.forEach(function(cb) {
        cb.addEventListener("change", function() {
            if (cb === lurusCb && cb.checked) {

                cbs.forEach(function(other) {
                    if (other !== lurusCb) other.checked = false;
                });
            } else if (cb !== lurusCb && cb.checked) {

                if (lurusCb) lurusCb.checked = false;
            }
        });
    });
}

function getSelectedPersonas(containerId) {
    var container = document.getElementById(containerId);
    if (!container) return "Anak Kos Lurus-Lurus Aja";
    var checked = container.querySelectorAll('input[type="checkbox"]:checked');
    var values = [];
    checked.forEach(function(cb) { values.push(cb.value); });
    if (values.length === 0) return "Anak Kos Lurus-Lurus Aja";
    return values.join(", ");
}

function setSelectedPersonas(containerId, personaStr) {
    var container = document.getElementById(containerId);
    if (!container) return;
    var list = (personaStr || "Anak Kos Lurus-Lurus Aja").split(",").map(function(s) {
        return s.trim().toLowerCase();
    });
    var cbs = container.querySelectorAll('input[type="checkbox"]');

    cbs.forEach(function(cb) {
        var valLower = cb.value.toLowerCase();
        var isMatch = list.some(function(item) {
            return item === valLower || valLower.indexOf(item) !== -1 || item.indexOf(valLower) !== -1;
        });
        cb.checked = isMatch;
    });
}

async function handleSavePersona() {
    var personas = getSelectedPersonas("dash-persona-group");
    var user = await eel.get_user_info()();
    var userId = user ? user.id : null;
    var res = await eel.set_persona(userId, personas)();
    if (res && res.status === "ok") {
        showMessage("persona-message", res.pesan, false);
        await renderDashboard();
    } else {
        showMessage("persona-message", (res ? res.pesan : "Gagal memperbarui persona"), true);
    }
}

function togglePersona() {
    var el = document.getElementById("persona-content");
    var arrow = document.getElementById("persona-arrow");
    if (!el) return;
    if (el.classList.contains("hidden")) {
        el.classList.remove("hidden");
        if (arrow) arrow.textContent = "▲";
    } else {
        el.classList.add("hidden");
        if (arrow) arrow.textContent = "▼";
    }
}

async function loadKategori() {
    var data = await eel.ambil_kategori()();
    if (data && data.length > 0) {
        DAFTAR_KATEGORI = data;
    }
    updateKategoriDinamis();
    populateFilterKategori();
}

function updateKategoriDinamis() {
    var tipeEl = document.getElementById("tipe") || document.getElementById("input-tipe");
    if (!tipeEl) return;
    var tipe = tipeEl.value.toLowerCase();

    var selKat = document.getElementById("input-kategori");
    var btnSubmit = document.getElementById("btn-tambah-transaksi");
    if (!selKat) return;

    selKat.innerHTML = "";

    var filtered = DAFTAR_KATEGORI.filter(function(k) {
        return (k.tipe || "pengeluaran").toLowerCase() === tipe;
    });

    filtered.sort(function(a, b) {
        var nameA = (a.nama_kategori || "").toLowerCase().trim();
        var nameB = (b.nama_kategori || "").toLowerCase().trim();
        var isOtherA = nameA.includes("lain-lain") || nameA.includes("lainnya");
        var isOtherB = nameB.includes("lain-lain") || nameB.includes("lainnya");
        if (isOtherA && !isOtherB) return 1;
        if (!isOtherA && isOtherB) return -1;
        return 0;
    });

    filtered.forEach(function(k) {
        var opt = document.createElement("option");
        opt.value = k.id;
        opt.textContent = k.nama_kategori;
        selKat.appendChild(opt);
    });

    if (EDITING_TX_ID !== null) {
        if (btnSubmit) btnSubmit.textContent = "SIMPAN PERUBAHAN ✏️";
    } else if (tipe === "pemasukan") {
        if (btnSubmit) btnSubmit.textContent = "CATAT PEMASUKANMU 💰";
    } else {
        if (btnSubmit) btnSubmit.textContent = "CATAT PENGELUARANMU 💸";
    }
}

async function renderDashboard(customRoast) {

    var user = await eel.get_user_info()();
    if (user) {
        document.getElementById("saldo-display").textContent  = formatRupiah(user.sisa_saldo);
        document.getElementById("budget-display").textContent = formatRupiah(user.budget_bulanan);
        if (user.persona) {
            document.getElementById("nav-username").textContent = "@" + user.username + " [" + user.persona + "]";
            setSelectedPersonas("dash-persona-group", user.persona);
        }
        if (user.target_tanggal) {
            var targetDisplay = document.getElementById("target-display");
            if (targetDisplay) targetDisplay.textContent = formatTanggalTarget(user.target_tanggal);
            var dashInput = document.getElementById("dashTargetTanggal");
            if (dashInput) dashInput.value = user.target_tanggal;
        }

        var persen = 0;
        if (user.budget_bulanan > 0) {
            persen = (user.sisa_saldo / user.budget_bulanan) * 100;
            if (persen < 0) persen = 0;
            if (persen > 100) persen = 100;
        }
        var bar = document.getElementById("saldo-bar");
        bar.style.width = persen + "%";
        bar.className = "saldo-bar-fill";
        if (persen <= 25)      bar.classList.add("low");
        else if (persen <= 55) bar.classList.add("mid");
        else                   bar.classList.add("ok");
    }

    var banner     = document.getElementById("banner-survival");
    var bannerIcon = document.getElementById("banner-icon");
    var bannerText = document.getElementById("banner-text");

    bannerIcon.textContent = "⏳";
    bannerText.textContent = "Menghitung sisa hidupmu...";

    var hasilRoast = await eel.hitung_status_bertahan()();
    bannerText.textContent = hasilRoast;

    banner.className = "banner-survival";
    if (hasilRoast.indexOf("TARGET LEWAT") !== -1 || hasilRoast.indexOf("KEDALUWARSA") !== -1 || hasilRoast.indexOf("⏰") !== -1 || hasilRoast.indexOf("⛔") !== -1) {
        banner.classList.add("danger");
        bannerIcon.textContent = "⏰";
    } else if (hasilRoast.indexOf("KRITIS!") !== -1 || hasilRoast.indexOf("Kritis!") !== -1 || hasilRoast.indexOf("🚨") !== -1 || hasilRoast.indexOf("💀") !== -1) {
        banner.classList.add("danger");
        bannerIcon.textContent = "🚨";
    } else if (hasilRoast.indexOf("Warning!") !== -1 || hasilRoast.indexOf("⚠️") !== -1) {
        banner.classList.add("warn");
        bannerIcon.textContent = "⚠️";
    } else if (hasilRoast.indexOf("SULTAN") !== -1 || hasilRoast.indexOf("👑") !== -1) {
        banner.classList.add("chill");
        bannerIcon.textContent = "👑";
    } else if (hasilRoast.indexOf("Aman bos!") !== -1 || hasilRoast.indexOf("😎") !== -1) {
        banner.classList.add("safe");
        bannerIcon.textContent = "😎";
    } else {
        bannerIcon.textContent = "🤔";
    }

    RAW_TRANSAKSI_DATA = await eel.ambil_semua_transaksi()() || [];
    populateFilterBulan(RAW_TRANSAKSI_DATA);
    populateFilterKategori();
    applyTableFilter();

    var totalMasuk  = 0;
    var totalKeluar = 0;
    RAW_TRANSAKSI_DATA.forEach(function(t) {
        if (t.tipe === "pemasukan") totalMasuk  += t.nominal;
        else                        totalKeluar += t.nominal;
    });

    document.getElementById("total-masuk").textContent  = formatRupiah(totalMasuk);
    document.getElementById("total-keluar").textContent = formatRupiah(totalKeluar);

    if (customRoast) {
        document.getElementById("roast-text").textContent = customRoast;
    } else {
        randomRoast();
    }
}

function populateFilterBulan(data) {
    var filterBulan = document.getElementById("filter-bulan");
    if (!filterBulan) return;
    var currentVal = filterBulan.value;
    var months = new Set();
    data.forEach(function(t) {
        if (t.tanggal && t.tanggal.length >= 7) {
            months.add(t.tanggal.substring(0, 7));
        }
    });

    var sortedMonths = Array.from(months).sort().reverse();
    filterBulan.innerHTML = '<option value="all">Semua Bulan</option>';
    sortedMonths.forEach(function(m) {
        var opt = document.createElement("option");
        opt.value = m;
        opt.textContent = m;
        filterBulan.appendChild(opt);
    });

    if (months.has(currentVal)) {
        filterBulan.value = currentVal;
    } else {
        filterBulan.value = "all";
    }
}

function populateFilterKategori() {
    var filterKat = document.getElementById("filter-kategori");
    if (!filterKat) return;
    var currentVal = filterKat.value;
    filterKat.innerHTML = '<option value="all">Semua Kategori</option>';

    var sortedKat = DAFTAR_KATEGORI.slice().sort(function(a, b) {
        var nameA = (a.nama_kategori || "").toLowerCase().trim();
        var nameB = (b.nama_kategori || "").toLowerCase().trim();
        var isOtherA = nameA.includes("lain-lain") || nameA.includes("lainnya");
        var isOtherB = nameB.includes("lain-lain") || nameB.includes("lainnya");
        if (isOtherA && !isOtherB) return 1;
        if (!isOtherA && isOtherB) return -1;
        return 0;
    });

    sortedKat.forEach(function(k) {
        var opt = document.createElement("option");
        opt.value = k.nama_kategori;
        opt.textContent = k.nama_kategori;
        filterKat.appendChild(opt);
    });
    if (currentVal && currentVal !== "all") {
        filterKat.value = currentVal;
    }
}

function applyTableFilter() {
    var fMonth = document.getElementById("filter-bulan") ? document.getElementById("filter-bulan").value : "all";
    var fKat = document.getElementById("filter-kategori") ? document.getElementById("filter-kategori").value : "all";

    var filtered = RAW_TRANSAKSI_DATA.filter(function(t) {
        var matchMonth = (fMonth === "all") || (t.tanggal && t.tanggal.startsWith(fMonth));
        var matchKat = (fKat === "all") || (t.nama_kategori === fKat);
        return matchMonth && matchKat;
    });

    renderTableRows(filtered);
}

function renderTableRows(data) {
    var tbody   = document.getElementById("tbody-transaksi");
    var countEl = document.getElementById("table-count");
    tbody.innerHTML = "";

    if (!data || data.length === 0) {
        tbody.innerHTML =
            '<tr><td colspan="6" class="empty-state">'
            + 'Belum ada transaksi yang sesuai. Hidup tanpa jejak finansial. 👻'
            + '</td></tr>';
        countEl.textContent = "0 transaksi";
        return;
    }

    countEl.textContent = data.length + " transaksi";

    data.forEach(function(t, i) {
        var tr = document.createElement("tr");

        var tdNo = document.createElement("td");
        tdNo.className = "td-no";
        tdNo.textContent = i + 1;
        tr.appendChild(tdNo);

        var tdTgl = document.createElement("td");
        tdTgl.textContent = formatTanggal(t.tanggal);
        tr.appendChild(tdTgl);

        var tdKat = document.createElement("td");
        var katName = document.createElement("div");
        katName.textContent = t.nama_kategori || "—";
        tdKat.appendChild(katName);
        if (t.catatan && t.catatan.trim()) {
            var katCatatan = document.createElement("div");
            katCatatan.className = "td-catatan";
            katCatatan.textContent = t.catatan.trim();
            tdKat.appendChild(katCatatan);
        }
        tr.appendChild(tdKat);

        var tdTipe = document.createElement("td");
        var badge  = document.createElement("span");
        badge.className  = "tipe-badge " + (t.tipe === "pemasukan" ? "masuk" : "keluar");
        badge.textContent = t.tipe === "pemasukan" ? "MASUK" : "KELUAR";
        tdTipe.appendChild(badge);
        tr.appendChild(tdTipe);

        var tdNom = document.createElement("td");
        var prefix = t.tipe === "pemasukan" ? "+" : "-";
        tdNom.className   = "td-nominal " + (t.tipe === "pemasukan" ? "nominal-masuk" : "nominal-keluar");
        tdNom.textContent = prefix + " " + formatRupiah(t.nominal);
        tr.appendChild(tdNom);

        var tdAct = document.createElement("td");
        tdAct.className = "td-action";

        var btnEdit = document.createElement("button");
        btnEdit.className = "btn-edit";
        btnEdit.title = "Edit transaksi ini";
        btnEdit.textContent = "✏️";
        btnEdit.onclick = function() {
            handleStartEditTransaksi(t);
        };
        tdAct.appendChild(btnEdit);

        var btnDel = document.createElement("button");
        btnDel.className = "btn-del";
        btnDel.title = "Hapus transaksi ini";
        btnDel.textContent = "🗑️";
        btnDel.onclick = function() {
            handleHapusTransaksi(t.id);
        };
        tdAct.appendChild(btnDel);
        tr.appendChild(tdAct);

        tbody.appendChild(tr);
    });
}

function handleStartEditTransaksi(t) {
    EDITING_TX_ID = t.id;
    document.getElementById("input-nominal").value = t.nominal;

    var tipeEl = document.getElementById("tipe") || document.getElementById("input-tipe");
    if (tipeEl) {
        tipeEl.value = (t.tipe || "pengeluaran").toLowerCase();
    }
    updateKategoriDinamis();

    var selKat = document.getElementById("input-kategori");
    if (selKat && t.kategori_id) {
        selKat.value = t.kategori_id;
    }

    var catEl = document.getElementById("input-catatan");
    if (catEl) {
        catEl.value = t.catatan || "";
    }

    var btnSubmit = document.getElementById("btn-tambah-transaksi");
    if (btnSubmit) {
        btnSubmit.textContent = "SIMPAN PERUBAHAN ✏️";
    }

    var btnBatal = document.getElementById("btn-batal-edit");
    if (btnBatal) {
        btnBatal.style.display = "inline-block";
    }

    var formLabel = document.getElementById("form-transaksi-label");
    if (formLabel) {
        formLabel.textContent = "✏️ EDIT TRANSAKSI #" + t.id;
    }

    var secForm = document.querySelector(".section-form");
    if (secForm) {
        secForm.scrollIntoView({ behavior: "smooth", block: "center" });
    }
}

function resetFormTransaksi() {
    EDITING_TX_ID = null;
    document.getElementById("input-nominal").value = "";
    var catEl = document.getElementById("input-catatan");
    if (catEl) catEl.value = "";

    var btnBatal = document.getElementById("btn-batal-edit");
    if (btnBatal) btnBatal.style.display = "none";

    var formLabel = document.getElementById("form-transaksi-label");
    if (formLabel) formLabel.textContent = "+ CATAT TRANSAKSI BARU";

    updateKategoriDinamis();
}

async function handleHapusTransaksi(txId) {
    if (confirm("Yakin ingin menghapus transaksi ini? Sisa saldo akan dipulihkan secara otomatis.")) {
        var res = await eel.hapus_transaksi(txId)();
        if (res && res.status === "ok") {
            if (EDITING_TX_ID === txId) {
                resetFormTransaksi();
            }
            await renderDashboard();
        } else {
            alert(res ? res.pesan : "Gagal menghapus transaksi.");
        }
    }
}

async function handleExportCSV() {
    var fMonth = document.getElementById("filter-bulan") ? document.getElementById("filter-bulan").value : "all";
    var fKat = document.getElementById("filter-kategori") ? document.getElementById("filter-kategori").value : "all";

    var res = await eel.export_csv(fMonth, fKat)();
    if (res && res.status === "ok") {
        var blob = new Blob(["\uFEFF" + res.csv], { type: "text/csv;charset=utf-8;" });
        var url = URL.createObjectURL(blob);
        var link = document.createElement("a");
        link.href = url;
        link.setAttribute("download", res.filename || "riwayat_transaksi.csv");
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setTimeout(function() { URL.revokeObjectURL(url); }, 1000);

        showMessage("table-message", res.pesan, false);
    } else {
        showMessage("table-message", (res ? res.pesan : "Gagal mengexport CSV."), true);
    }
}

function randomRoast() {
    var idx = Math.floor(Math.random() * ROAST_LINES.length);
    document.getElementById("roast-text").textContent = ROAST_LINES[idx];
}

function switchAuthTab(tab) {
    var tabs = document.querySelectorAll(".tab-btn");
    tabs.forEach(function(b) { b.classList.remove("active"); });

    var loginForm    = document.getElementById("login-form");
    var registerForm = document.getElementById("register-form");

    if (tab === "login") {
        tabs[0].classList.add("active");
        loginForm.classList.add("active");
        registerForm.classList.remove("active");
    } else {
        tabs[1].classList.add("active");
        registerForm.classList.add("active");
        loginForm.classList.remove("active");
    }
}

async function doLogin() {
    var username = document.getElementById("login-user").value.trim();
    var pin      = document.getElementById("login-pin").value.trim();

    if (!username || !pin) {
        showMessage("auth-message", "Isi dulu, jangan kayak saldomu — kosong.", true);
        return;
    }

    var result = await eel.login(username, pin)();
    if (result.status === "ok") {
        showMessage("auth-message", "Berhasil masuk! Loading penderitaan...", false);
        setTimeout(function() { enterDashboard(result.username, result.persona); }, 700);
    } else {
        showMessage("auth-message", result.pesan, true);
    }
}

async function doRegister() {
    var username      = document.getElementById("reg-user").value.trim();
    var pin           = document.getElementById("reg-pin").value.trim();
    var budget        = document.getElementById("reg-budget").value.trim();
    var persona       = getSelectedPersonas("reg-persona-group");
    var targetTglEl   = document.getElementById("regTargetTanggal");
    var targetTanggal = targetTglEl ? targetTglEl.value.trim() : "";

    if (!username || !pin || !budget || !targetTanggal) {
        showMessage("auth-message", "Lengkapi data termasuk tanggal target. Hidup udah susah, jangan bikin form pun gagal.", true);
        return;
    }
    if (pin.length < 4) {
        showMessage("auth-message", "PIN minimal 4 digit. Ini keamanan, bukan tebak-tebakan.", true);
        return;
    }

    var result = await eel.registrasi(username, pin, parseFloat(budget), persona, targetTanggal)();
    if (result.status === "ok") {
        showMessage("auth-message", result.pesan, false);
        setTimeout(function() {
            switchAuthTab("login");
            document.getElementById("login-user").value = username;
            document.getElementById("login-pin").value = "";
        }, 1500);
    } else {
        showMessage("auth-message", result.pesan, true);
    }
}

async function doLogout() {
    await eel.logout()();
    document.getElementById("dashboard-screen").classList.remove("active");
    document.getElementById("auth-screen").classList.add("active");
    document.getElementById("login-user").value = "";
    document.getElementById("login-pin").value = "";
}

async function handleUpdateTargetTanggal() {
    var input = document.getElementById("dashTargetTanggal");
    if (!input || !input.value) return;
    var tanggalBaru = input.value;
    var user = await eel.get_user_info()();
    var userId = user ? user.id : null;
    var res = await eel.update_target_tanggal(userId, tanggalBaru)();
    if (res && res.status === "ok") {
        await renderDashboard();
    }
}

function enterDashboard(username, persona) {
    document.getElementById("auth-screen").classList.remove("active");
    document.getElementById("dashboard-screen").classList.add("active");
    var label = "@" + username;
    if (persona) label += " [" + persona + "]";
    document.getElementById("nav-username").textContent = label;

    loadKategori();

    renderDashboard();
}

async function handleTambahTransaksi() {
    var nominal    = document.getElementById("input-nominal").value.trim();
    var tipeEl     = document.getElementById("tipe") || document.getElementById("input-tipe");
    var tipe       = tipeEl ? tipeEl.value : "pengeluaran";
    var kategoriId = document.getElementById("input-kategori").value;
    var catatanEl  = document.getElementById("input-catatan");
    var catatan    = catatanEl ? catatanEl.value.trim() : "";

    if (!nominal || parseFloat(nominal) <= 0) {
        showMessage("transaksi-message", "Isi nominal yang bener. 0 Rupiah bukan transaksi, itu melamun.", true);
        return;
    }

    if (EDITING_TX_ID !== null) {

        var resEdit = await eel.edit_transaksi(
            EDITING_TX_ID,
            parseFloat(nominal),
            kategoriId,
            tipe,
            catatan
        )();

        if (resEdit && resEdit.status === "ok") {
            showMessage("transaksi-message", resEdit.pesan, false);
            resetFormTransaksi();
            await renderDashboard();
        } else {
            showMessage("transaksi-message", (resEdit ? resEdit.pesan : "Gagal mengedit transaksi."), true);
        }
        return;
    }

    var result = await eel.tambah_transaksi(
        parseFloat(nominal),
        kategoriId,
        tipe,
        catatan
    )();

    if (result.status === "ok") {
        showMessage("transaksi-message", result.pesan, false);

        var roastMsg = result.roasting;
        if (!roastMsg) {
            roastMsg = await eel.dapatkan_roasting(null, kategoriId, tipe, parseFloat(nominal))();
        }

        document.getElementById("input-nominal").value = "";
        if (catatanEl) catatanEl.value = "";
        await renderDashboard(roastMsg);
    } else {
        showMessage("transaksi-message", result.pesan, true);
    }
}

async function handleAuditDosa() {
    var roastText = document.getElementById("roast-text");
    if (roastText) {
        roastText.textContent = "Sedang mengaudit dosa-dosa finansialmu bulan ini...";
    }
    var hasilAudit = await eel.audit_dosa()();
    if (roastText) {
        roastText.textContent = hasilAudit;
    }
}

async function handleResetBudget() {
    var budget = document.getElementById("reset-budget-input").value.trim();
    if (!budget || parseFloat(budget) < 0) {
        alert("Budget nggak boleh kosong atau negatif. Kayak masa depanmu.");
        return;
    }

    var hapusRiwayat = confirm(
        "Apakah kamu ingin MENGHAPUS SEMUA riwayat transaksi lama?\n\n" +
        "[OK] = Hapus bersih semua riwayat transaksi\n" +
        "[Cancel / Batal] = Arsipkan riwayat lama (hanya transaksi setelah reset ini yang dihitung)"
    );

    var result = await eel.reset_budget(parseFloat(budget), hapusRiwayat)();
    if (result.status === "ok") {
        document.getElementById("reset-budget-input").value = "";
        await renderDashboard();
        alert(result.pesan);
    } else {
        alert(result.pesan);
    }
}

function toggleReset() {
    var el    = document.getElementById("reset-content");
    var arrow = document.getElementById("reset-arrow");
    if (!el) return;
    if (el.classList.contains("hidden")) {
        el.classList.remove("hidden");
        if (arrow) arrow.textContent = "▲";
    } else {
        el.classList.add("hidden");
        if (arrow) arrow.textContent = "▼";
    }
}

window.addEventListener("load", async function() {

    try {
        var user = await eel.get_user_info()();
        if (user && user.id) {
            enterDashboard(user.username, user.persona);
        }
    } catch(err) {
        console.error("Gagal auto-login saat refresh:", err);
    }

    setupPersonaCheckboxes("reg-persona-group");
    setupPersonaCheckboxes("dash-persona-group");

    var regDate = document.getElementById("regTargetTanggal");
    if (regDate && !regDate.value) {
        var d = new Date();
        var lastDay = new Date(d.getFullYear(), d.getMonth() + 1, 0);
        var yyyy = lastDay.getFullYear();
        var mm = String(lastDay.getMonth() + 1).padStart(2, "0");
        var dd = String(lastDay.getDate()).padStart(2, "0");
        regDate.value = yyyy + "-" + mm + "-" + dd;
        regDate.min = d.toISOString().split("T")[0];
    }

    var btnTambah = document.getElementById("btn-tambah-transaksi");
    if (btnTambah) {
        btnTambah.addEventListener("click", handleTambahTransaksi);
    }

    var btnBatal = document.getElementById("btn-batal-edit");
    if (btnBatal) {
        btnBatal.addEventListener("click", resetFormTransaksi);
    }

    var btnExportCsv = document.getElementById("btn-export-csv");
    if (btnExportCsv) {
        btnExportCsv.addEventListener("click", handleExportCSV);
    }

    var btnReset = document.getElementById("btn-reset-budget");
    if (btnReset) {
        btnReset.addEventListener("click", handleResetBudget);
    }

    var banner = document.getElementById("banner-survival");
    if (banner) {
        banner.addEventListener("click", function() {
            renderDashboard();
        });
    }

    var btnAudit = document.getElementById("btn-roast-refresh");
    if (btnAudit) {
        btnAudit.addEventListener("click", handleAuditDosa);
    }

    var btnSavePersona = document.getElementById("btn-save-persona");
    if (btnSavePersona) {
        btnSavePersona.addEventListener("click", handleSavePersona);
    }

    var btnLogin    = document.getElementById("btn-login");
    var btnRegister = document.getElementById("btn-register");
    var btnLogout   = document.getElementById("btn-logout");

    if (btnLogin)    btnLogin.addEventListener("click", doLogin);
    if (btnRegister) btnRegister.addEventListener("click", doRegister);
    if (btnLogout)   btnLogout.addEventListener("click", doLogout);

    var tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(function(btn, idx) {
        btn.addEventListener("click", function() {
            switchAuthTab(idx === 0 ? "login" : "register");
        });
    });

    var resetLabel = document.getElementById("reset-toggle-label");
    if (resetLabel) {
        resetLabel.addEventListener("click", toggleReset);
    }

    var personaLabel = document.getElementById("persona-toggle-label");
    if (personaLabel) {
        personaLabel.addEventListener("click", togglePersona);
    }

    var btnGantiTanggal = document.querySelector(".btn-ganti-tanggal");
    if (btnGantiTanggal) {
        btnGantiTanggal.addEventListener("click", function() {
            var picker = document.getElementById("dashTargetTanggal");
            if (picker && typeof picker.showPicker === "function") {
                try {
                    picker.showPicker();
                } catch(err) {
                    picker.focus();
                }
            }
        });
    }

    document.addEventListener("keydown", function(e) {
        if (e.key === "Enter" &&
            document.getElementById("auth-screen").classList.contains("active") &&
            document.getElementById("login-form").classList.contains("active")) {
            doLogin();
        }
    });
});
