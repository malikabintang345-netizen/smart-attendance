import streamlit as st
import sqlite3
import qrcode
import io
import csv
from datetime import datetime
from urllib.parse import urlencode

st.set_page_config(page_title="Smart Attendance", page_icon="📋", layout="wide")
DB = "absensi.db"


# ==============================
# DATABASE
# ==============================

def siapkan_database():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS absensi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sesi TEXT NOT NULL,
            nim TEXT NOT NULL,
            nama TEXT NOT NULL,
            kelas TEXT NOT NULL DEFAULT '',
            waktu TEXT NOT NULL,
            UNIQUE(sesi, nim)
        )
    """)
    kolom = [row[1] for row in conn.execute("PRAGMA table_info(absensi)").fetchall()]
    if "kelas" not in kolom:
        conn.execute("ALTER TABLE absensi ADD COLUMN kelas TEXT DEFAULT ''")
    conn.commit()
    conn.close()


def simpan_absensi(sesi, nim, nama, kelas):
    conn = sqlite3.connect(DB)
    try:
        conn.execute(
            """INSERT INTO absensi (sesi, nim, nama, kelas, waktu)
               VALUES (?, ?, ?, ?, ?)""",
            (sesi, nim, nama, kelas,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def baca_absensi(sesi):
    conn = sqlite3.connect(DB)
    data = conn.execute(
        """SELECT nim, nama, kelas, waktu
           FROM absensi WHERE sesi=? ORDER BY id DESC""",
        (sesi,)
    ).fetchall()
    conn.close()
    return data


# ==============================
# APLIKASI
# ==============================

siapkan_database()
st.title("📋 Smart Attendance QR Code")

sesi_url = st.query_params.get("sesi")

# ==============================
# FORM MAHASISWA
# ==============================

if sesi_url:
    st.subheader("Form Absensi Mahasiswa")
    st.write("Sesi:", sesi_url)

    with st.form("form_absensi"):
        nim = st.text_input("NIM")
        nama = st.text_input("Nama lengkap")
        kelas = st.text_input("Kelas mahasiswa", placeholder="Contoh: TI-2A")
        kirim = st.form_submit_button("Kirim Absensi", type="primary")

    if kirim:
        if nim.strip() and nama.strip() and kelas.strip():
            if simpan_absensi(sesi_url, nim.strip(), nama.strip(), kelas.strip()):
                st.success("Absensi berhasil dicatat!")
                st.success("Kelas ikut tersimpan dan dapat ditampilkan.")
                st.write("NIM:", nim.strip())
                st.write("Nama:", nama.strip())
                st.write("Kelas:", kelas.strip())
            else:
                st.warning("NIM ini sudah mengisi absensi untuk sesi ini.")
        else:
            st.error("NIM, nama, dan kelas wajib diisi.")

# ==============================
# DASHBOARD DOSEN
# ==============================

else:
    st.subheader("Dashboard Dosen")

    sesi = st.text_input("Nama sesi / mata kuliah", "PBO-Pertemuan-1")
    public_url = st.text_input(
        "Alamat website publik aplikasi",
        placeholder="Contoh: https://nama-aplikasi.streamlit.app"
    )

    if sesi.strip() and public_url.strip():
        base_url = public_url.strip().rstrip("/")
        nama_sesi = sesi.strip().replace(" ", "-")
        alamat = f"{base_url}/?{urlencode({'sesi': nama_sesi})}"

        qr = qrcode.make(alamat)
        buffer = io.BytesIO()
        qr.save(buffer, format="PNG")

        st.markdown("### QR Code Absensi")
        st.image(buffer.getvalue(), width=230)
        st.caption("Mahasiswa dapat scan QR ini melalui jaringan internet.")
        st.code(alamat)

        st.divider()
        st.markdown("### Ringkasan Kehadiran")

        data = baca_absensi(nama_sesi)
        jumlah_hadir = len(data)

        st.metric("Jumlah Mahasiswa Hadir", jumlah_hadir)
        st.caption("Dashboard menampilkan ringkasan kehadiran.")

        # Daftar NIM yang sudah absen
        st.markdown("### NIM yang Sudah Absen")
        if data:
            daftar_nim = [row[0] for row in data]
            st.write(", ".join(daftar_nim))
        else:
            st.info("Belum ada NIM yang melakukan absensi.")

        st.divider()
        st.markdown("### Pencarian Data Mahasiswa")

        kata_kunci = st.text_input(
            "Cari berdasarkan NIM atau nama",
            placeholder="Masukkan NIM atau nama mahasiswa..."
        )
        st.caption("Dosen dapat mencari data mahasiswa tertentu.")

        if kata_kunci.strip():
            kata = kata_kunci.strip().lower()
            hasil_cari = [
                row for row in data
                if kata in str(row[0]).lower()
                or kata in str(row[1]).lower()
            ]
        else:
            hasil_cari = data

        st.markdown("### Daftar Kehadiran Mahasiswa")

        if hasil_cari:
            data_tampil = [
                {"NIM": row[0], "Nama": row[1], "Kelas": row[2], "Waktu": row[3]}
                for row in hasil_cari
            ]
            st.dataframe(
                data_tampil,
                use_container_width=True,
                hide_index=True
            )
            st.caption(f"Menampilkan {len(hasil_cari)} dari {jumlah_hadir} mahasiswa hadir.")

            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["NIM", "Nama", "Kelas", "Waktu"])
            writer.writerows(hasil_cari)

            st.download_button(
                "Download daftar hadir CSV",
                output.getvalue().encode("utf-8-sig"),
                file_name="daftar_hadir.csv",
                mime="text/csv"
            )
        else:
            if kata_kunci.strip():
                st.warning("Mahasiswa dengan NIM atau nama tersebut tidak ditemukan.")
            else:
                st.info("Belum ada mahasiswa yang hadir.")

    else:
        st.info("Masukkan alamat website publik setelah aplikasi berhasil di-deploy.")
