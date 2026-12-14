import streamlit as st
import pandas as pd
import os
import io
from scraper_sirup import tarik_data_sirup, FILE_DATA

st.set_page_config(
    page_title="Dashboard SiRUP Penyedia - Sulawesi Tenggara",
    page_icon="📊",
    layout="wide"
)

# Daftar resmi 18 Pemda Sultra sesuai urutan
DAFTAR_18_PEMDA = [
    "1. Provinsi Sulawesi Tenggara",
    "2. Kabupaten Bombana",
    "3. Kabupaten Buton",
    "4. Kabupaten Buton Selatan",
    "5. Kabupaten Buton Tengah",
    "6. Kabupaten Buton Utara",
    "7. Kabupaten Kolaka",
    "8. Kabupaten Kolaka Timur",
    "9. Kabupaten Kolaka Utara",
    "10. Kabupaten Konawe",
    "11. Kabupaten Konawe Kepulauan",
    "12. Kabupaten Konawe Selatan",
    "13. Kabupaten Konawe Utara",
    "14. Kabupaten Muna",
    "15. Kabupaten Muna Barat",
    "16. Kabupaten Wakatobi",
    "17. Kota Baubau",
    "18. Kota Kendari",
    "Instansi Vertikal / Kementerian / Lembaga"
]

@st.cache_data
def muat_data():
    if os.path.exists(FILE_DATA):
        return pd.read_csv(FILE_DATA, low_memory=False)
    return None

def konversi_ke_excel(df_export):
    """Mengubah tabel hasil filter menjadi file Excel (.xlsx) siap unduh"""
    output = io.BytesIO()
    kolom_pilihan = [
        "id", "wilayah_pemda", "kldi", "satuanKerja", "paket",
        "jenisPengadaan", "sektor_pekerjaan", "metode", "pagu",
        "pemilihan", "sumberDana", "isPDN", "isUMK", "lokasi", "link_sirup"
    ]
    kolom_ada = [c for c in kolom_pilihan if c in df_export.columns]
    df_clean = df_export[kolom_ada].copy()
    
    # Ganti nama header agar rapi saat dibuka di Excel
    rename_map = {
        "id": "Kode RUP",
        "wilayah_pemda": "Wilayah Pemda",
        "kldi": "Nama Instansi (KLPD)",
        "satuanKerja": "Satuan Kerja / OPD",
        "paket": "Nama Paket Penyedia",
        "jenisPengadaan": "Jenis Pengadaan",
        "sektor_pekerjaan": "Kategori Pekerjaan",
        "metode": "Metode Pemilihan",
        "pagu": "Pagu Anggaran (Rp)",
        "pemilihan": "Jadwal Pemilihan",
        "sumberDana": "Sumber Dana",
        "isPDN": "Produk Dalam Negeri (PDN)",
        "isUMK": "Usaha Mikro/Kecil (UMK)",
        "lokasi": "Lokasi Pekerjaan",
        "link_sirup": "Tautan SiRUP"
    }
    df_clean.rename(columns=rename_map, inplace=True)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_clean.to_excel(writer, index=False, sheet_name="Paket_Penyedia_Sultra")
        worksheet = writer.sheets["Paket_Penyedia_Sultra"]
        # Format kolom Pagu Anggaran dengan pemisah ribuan
        if "Pagu Anggaran (Rp)" in df_clean.columns:
            col_idx = df_clean.columns.get_loc("Pagu Anggaran (Rp)") + 1
            for row in range(2, len(df_clean) + 2):
                worksheet.cell(row=row, column=col_idx).number_format = "#,##0"
    return output.getvalue()

# ================= HEADER & TOMBOL UPDATE =================
col_judul, col_update = st.columns([3, 1])
with col_judul:
    st.title("📊 Dashboard Monitoring Paket Penyedia SiRUP")
    st.caption("Cakupan: Pemerintah Provinsi Sulawesi Tenggara, 15 Pemerintah Kabupaten, 2 Pemerintah Kota & Instansi Vertikal (Paket Penyedia Murni)")

with col_update:
    st.write("")
    tahun_update = st.selectbox("Tahun Anggaran", ["2026", "2025"], index=0, label_visibility="collapsed")
    if st.button("🔄 Update Data Terbaru dari SiRUP", use_container_width=True, type="primary"):
        bar = st.progress(0.0, text="Memulai penarikan data...")
        def update_ui(persen, teks):
            bar.progress(persen, text=teks)
        tarik_data_sirup(tahun=tahun_update, progress_callback=update_ui)
        st.cache_data.clear()
        st.rerun()

df = muat_data()

if df is None or df.empty:
    st.warning("Data lokal belum tersedia. Silakan klik tombol **'🔄 Update Data Terbaru dari SiRUP'** di pojok kanan atas untuk menarik data pertama kali.")
    st.stop()

waktu_terakhir = df["waktu_update"].iloc[0] if "waktu_update" in df.columns else "-"
st.info(f"🕒 Pembaruan data terakhir: **{waktu_terakhir}** | Total database lokal: **{len(df):,} paket penyedia**")

# ================= SIDEBAR FILTER =================
st.sidebar.header("🔍 Filter Pencarian Paket")

# 1. Filter 18 Daerah Pemda
opsi_pemda = [p for p in DAFTAR_18_PEMDA if p in df["wilayah_pemda"].unique()]
pilih_pemda = st.sidebar.multiselect(
    "Pilih Wilayah Pemda (18 Daerah):",
    options=opsi_pemda,
    default=[]
)

# 2. Filter Satuan Kerja / OPD (dinamis mengikuti Pemda yang dipilih)
df_temp = df[df["wilayah_pemda"].isin(pilih_pemda)] if pilih_pemda else df
opsi_satker = sorted(df_temp["satuanKerja"].dropna().unique().tolist())
pilih_satker = st.sidebar.multiselect("Satuan Kerja / OPD:", options=opsi_satker, default=[])

# 3. Filter Jenis Pengadaan & Kategori Pekerjaan
opsi_jenis = sorted(df["jenisPengadaan"].dropna().unique().tolist())
pilih_jenis = st.sidebar.multiselect("Jenis Pengadaan:", options=opsi_jenis, default=[])

opsi_sektor = sorted(df["sektor_pekerjaan"].dropna().unique().tolist())
pilih_sektor = st.sidebar.multiselect("Kategori Item Pekerjaan:", options=opsi_sektor, default=[])

# 4. Filter Metode Pemilihan
opsi_metode = sorted(df["metode"].dropna().unique().tolist())
pilih_metode = st.sidebar.multiselect("Metode Pemilihan:", options=opsi_metode, default=[])

# 5. Filter Rentang Pagu
st.sidebar.subheader("💰 Rentang Pagu Anggaran (Rp)")
min_pagu = st.sidebar.number_input("Pagu Minimal (Rp):", min_value=0, value=0, step=50_000_000)
max_pagu = st.sidebar.number_input("Pagu Maksimal (Rp - 0 = Tanpa Batas):", min_value=0, value=0, step=100_000_000)

# 6. Filter PDN / UMK
col_f1, col_f2 = st.sidebar.columns(2)
hanya_pdn = col_f1.checkbox("Hanya PDN")
hanya_umk = col_f2.checkbox("Hanya UMK")

# 7. Kata Kunci Nama Paket
kata_kunci = st.sidebar.text_input("🔎 Cari Kata Kunci Nama Paket:", placeholder="Contoh: Aspal, Laptop, Obat...")

# ================= PROSES PENYARINGAN DATA =================
df_filtered = df.copy()

if pilih_pemda:
    df_filtered = df_filtered[df_filtered["wilayah_pemda"].isin(pilih_pemda)]
if pilih_satker:
    df_filtered = df_filtered[df_filtered["satuanKerja"].isin(pilih_satker)]
if pilih_jenis:
    df_filtered = df_filtered[df_filtered["jenisPengadaan"].isin(pilih_jenis)]
if pilih_sektor:
    df_filtered = df_filtered[df_filtered["sektor_pekerjaan"].isin(pilih_sektor)]
if pilih_metode:
    df_filtered = df_filtered[df_filtered["metode"].isin(pilih_metode)]
if min_pagu > 0:
    df_filtered = df_filtered[df_filtered["pagu"] >= min_pagu]
if max_pagu > 0:
    df_filtered = df_filtered[df_filtered["pagu"] <= max_pagu]
if hanya_pdn and "isPDN" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["isPDN"] == True]
if hanya_umk and "isUMK" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["isUMK"] == True]
if kata_kunci.strip():
    df_filtered = df_filtered[df_filtered["paket"].astype(str).str.contains(kata_kunci.strip(), case=False, na=False)]

# ================= KARTU RINGKASAN (KPI) =================
st.markdown("---")
k1, k2, k3, k4 = st.columns(4)
total_paket = len(df_filtered)
total_pagu = df_filtered["pagu"].sum()
rata_pagu = df_filtered["pagu"].mean() if total_paket > 0 else 0
jumlah_satker = df_filtered["satuanKerja"].nunique()

k1.metric("Jumlah Paket Ditemukan", f"{total_paket:,} Paket")
k2.metric("Total Nilai Pagu", f"Rp {total_pagu:,.0f}")
k3.metric("Rata-Rata Pagu / Paket", f"Rp {rata_pagu:,.0f}")
k4.metric("Jumlah OPD / Satker", f"{jumlah_satker:,} OPD")

# ================= GRAFIK RINGKASAN =================
tab_tabel, tab_grafik = st.tabs(["📋 Daftar Paket & Export Excel", "📈 Grafik Perbandingan Daerah & Kategori"])

with tab_tabel:
    col_info, col_dl = st.columns([3, 1])
    with col_info:
        st.subheader(f"Hasil Pencarian ({total_paket:,} Paket)")
    with col_dl:
        if total_paket > 0:
            excel_bytes = konversi_ke_excel(df_filtered)
            st.download_button(
                label=f"📥 Export {total_paket:,} Paket ke Excel (.xlsx)",
                data=excel_bytes,
                file_name="Data_SiRUP_Penyedia_Sultra_Filtered.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

    tampil_kolom = [
        "wilayah_pemda", "satuanKerja", "paket", "jenisPengadaan",
        "sektor_pekerjaan", "metode", "pagu", "pemilihan", "link_sirup"
    ]
    tampil_kolom = [c for c in tampil_kolom if c in df_filtered.columns]

    st.dataframe(
        df_filtered[tampil_kolom].sort_values(by="pagu", ascending=False),
        use_container_width=True,
        height=520,
        column_config={
            "wilayah_pemda": st.column_config.TextColumn("Wilayah Pemda", width="medium"),
            "satuanKerja": st.column_config.TextColumn("Satuan Kerja / OPD", width="medium"),
            "paket": st.column_config.TextColumn("Nama Paket Penyedia", width="large"),
            "jenisPengadaan": st.column_config.TextColumn("Jenis", width="small"),
            "sektor_pekerjaan": st.column_config.TextColumn("Kategori Item", width="medium"),
            "metode": st.column_config.TextColumn("Metode", width="small"),
            "pagu": st.column_config.NumberColumn("Pagu Anggaran (Rp)", format="Rp %d"),
            "pemilihan": st.column_config.TextColumn("Jadwal", width="small"),
            "link_sirup": st.column_config.LinkColumn("Detail SiRUP", display_text="Buka Paket")
        }
    )

with tab_grafik:
    if total_paket > 0:
        g1, g2 = st.columns(2)
        with g1:
            st.subheader("Total Pagu per Wilayah Pemda (Rp)")
            rekap_pemda = df_filtered.groupby("wilayah_pemda")["pagu"].sum().sort_values(ascending=True)
            st.bar_chart(rekap_pemda, horizontal=True)
        with g2:
            st.subheader("Jumlah Paket per Kategori Pekerjaan")
            rekap_sektor = df_filtered.groupby("sektor_pekerjaan")["paket"].count().sort_values(ascending=True)
            st.bar_chart(rekap_sektor, horizontal=True)
    else:
        st.info("Tidak ada data untuk ditampilkan pada grafik sesuai filter saat ini.")