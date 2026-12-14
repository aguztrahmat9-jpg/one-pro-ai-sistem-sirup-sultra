import requests
import pandas as pd
import time
import math
from datetime import datetime

FILE_DATA = "data_sirup_sultra.csv.gz"

def normalisasi_pemda(kldi_asli):
    """Memetakan nama instansi dari SiRUP ke 18 daftar resmi Pemda Sultra"""
    if not kldi_asli:
        return "Instansi Vertikal / Kementerian / Lembaga"
    k = str(kldi_asli).lower().strip()
    
    pemetaan = [
        ("provinsi sulawesi tenggara", "1. Provinsi Sulawesi Tenggara"),
        ("bombana", "2. Kabupaten Bombana"),
        ("buton selatan", "4. Kabupaten Buton Selatan"),
        ("buton tengah", "5. Kabupaten Buton Tengah"),
        ("buton utara", "6. Kabupaten Buton Utara"),
        ("kab. buton", "3. Kabupaten Buton"),
        ("kolaka timur", "8. Kabupaten Kolaka Timur"),
        ("kolaka utara", "9. Kabupaten Kolaka Utara"),
        ("kab. kolaka", "7. Kabupaten Kolaka"),
        ("konawe kepulauan", "11. Kabupaten Konawe Kepulauan"),
        ("konawe selatan", "12. Kabupaten Konawe Selatan"),
        ("konawe utara", "13. Kabupaten Konawe Utara"),
        ("kab. konawe", "10. Kabupaten Konawe"),
        ("muna barat", "15. Kabupaten Muna Barat"),
        ("kab. muna", "14. Kabupaten Muna"),
        ("wakatobi", "16. Kabupaten Wakatobi"),
        ("bau-bau", "17. Kota Baubau"),
        ("baubau", "17. Kota Baubau"),
        ("kendari", "18. Kota Kendari"),
    ]
    
    if k.startswith(("provinsi ", "kab.", "kota ")):
        for kunci, label in pemetaan:
            if kunci in k:
                return label
    return "Instansi Vertikal / Kementerian / Lembaga"

def klasifikasi_sektor(nama_paket, jenis_pengadaan):
    """Klasifikasi kategori item pekerjaan otomatis"""
    teks = f"{nama_paket} {jenis_pengadaan}".lower()
    if any(w in teks for w in ["jalan", "jembatan", "gedung", "rehabilitasi", "pembangunan", "irigasi", "drainase", "konstruksi", "aspal", "talud", "sumur bor", "pagar", "ruang kelas"]):
        return "Konstruksi & Infrastruktur"
    elif any(w in teks for w in ["obat", "alkes", "alat kesehatan", "medis", "laboratorium", "puskesmas", "rumah sakit", "rsud", "reagen", "bmhp"]):
        return "Kesehatan & Alkes"
    elif any(w in teks for w in ["laptop", "komputer", "pc", "printer", "server", "aplikasi", "jaringan", "internet", "software", "elektronik", "cctv", "ups"]):
        return "IT, Komputer & Elektronik"
    elif any(w in teks for w in ["makan", "minum", "atk", "alat tulis", "cetak", "fotokopi", "perjalanan dinas", "bbm", "bahan bakar", "kebersihan", "kertas"]):
        return "Operasional, ATK & Makan Minum"
    elif any(w in teks for w in ["konsultan", "pengawasan", "perencanaan", "kajian", "studi", "pelatihan", "bimtek", "ded "]):
        return "Jasa Konsultansi & Pelatihan"
    elif any(w in teks for w in ["bibit", "pupuk", "benih", "ternak", "perikanan", "nelayan", "pertanian", "traktor", "perkebunan"]):
        return "Pertanian, Perikanan & Kelautan"
    elif any(w in teks for w in ["kendaraan", "mobil", "motor", "sewa", "meubelair", "mebel", "furniture", "ac ", "kursi", "meja"]):
        return "Kendaraan, Sewa & Sarana Kantor"
    else:
        return "Belanja Umum / Lainnya"

def tarik_data_sirup(tahun="2026", progress_callback=None):
    """
    Menarik seluruh paket PENYEDIA (non-swakelola), semua kategori, semua pagu
    untuk wilayah Sulawesi Tenggara.
    """
    batch_size = 1000
    session = requests.Session()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://sirup.inaproc.id/sirup/caripaketctr/index"
    }

    if progress_callback:
        progress_callback(0.02, "Menghubungkan ke server SiRUP Inaproc...")
    session.get("https://sirup.inaproc.id/sirup/caripaketctr/index", headers=headers, timeout=25)

    url_search = "https://sirup.inaproc.id/sirup/caripaketctr/search"
    base_params = {
        "tahunAnggaran": str(tahun),
        "jenisPengadaan": "",
        "metodePengadaan": "",
        "minPagu": "",
        "maxPagu": "",
        "bulan": "",
        "lokasi": "",
        "kldi": "",
        "pdn": "",
        "ukm": "",
        "search[value]": "Sulawesi Tenggara",
        "search[regex]": "false",
        "order[0][column]": "2",
        "order[0][dir]": "desc",
        "columns[0][data]": "",
        "columns[1][data]": "paket",
        "columns[2][data]": "pagu",
        "columns[3][data]": "jenisPengadaan",
        "columns[4][data]": "metode",
        "columns[5][data]": "pemilihan",
        "columns[6][data]": "kldi",
        "columns[7][data]": "satuanKerja",
        "columns[8][data]": "lokasi",
        "columns[9][data]": "id"
    }

    cek_params = base_params.copy()
    cek_params.update({"draw": "1", "start": "0", "length": "1"})
    res_awal = session.get(url_search, headers=headers, params=cek_params, timeout=30).json()
    total_records = res_awal.get("recordsFiltered", 0)
    total_batch = math.ceil(total_records / batch_size)

    semua_data = []
    for batch in range(total_batch):
        start_idx = batch * batch_size
        params = base_params.copy()
        params.update({
            "draw": str(batch + 1),
            "start": str(start_idx),
            "length": str(batch_size)
        })

        for percobaan in range(3):
            try:
                r = session.get(url_search, headers=headers, params=params, timeout=45)
                hasil = r.json().get("data", [])
                semua_data.extend(hasil)
                rasio = min(0.95, (batch + 1) / max(1, total_batch))
                pesan = f"Menarik paket penyedia: {len(semua_data):,} / {total_records:,} paket ({rasio*100:.1f}%)"
                if progress_callback:
                    progress_callback(rasio, pesan)
                else:
                    print(pesan)
                break
            except Exception:
                time.sleep(2)

        time.sleep(0.35)

    if progress_callback:
        progress_callback(0.97, "Merapikan data 18 Pemda & klasifikasi item pekerjaan...")

    df = pd.DataFrame(semua_data)
    if "id" in df.columns:
        df = df.drop_duplicates(subset=["id"])

    df["pagu"] = pd.to_numeric(df["pagu"], errors="coerce").fillna(0)
    df["wilayah_pemda"] = df["kldi"].apply(normalisasi_pemda)
    df["sektor_pekerjaan"] = df.apply(
        lambda row: klasifikasi_sektor(row.get("paket", ""), row.get("jenisPengadaan", "")), axis=1
    )
    df["link_sirup"] = "https://sirup.inaproc.id/sirup/rup/detailPaketPenyedia2020?idPaket=" + df["id"].astype(str)
    df["waktu_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    df.to_csv(FILE_DATA, index=False, encoding="utf-8-sig")
    if progress_callback:
        progress_callback(1.0, f"Selesai! {len(df):,} paket penyedia tersimpan.")
    return df

if __name__ == "__main__":
    print("Memulai penarikan awal seluruh Paket Penyedia Sulawesi Tenggara (2026)...")
    df_hasil = tarik_data_sirup("2026")
    print(f"\nBERHASIL! Total {len(df_hasil):,} paket penyedia disimpan ke '{FILE_DATA}'.")
