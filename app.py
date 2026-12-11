import streamlit as st
import sqlite3
import qrcode
import io
import csv
from datetime import datetime
from urllib.parse import urlencode

st.set_page_config(page_title="Smart Attendance", page_icon="📋", layout="wide")
DB = "absensi.db"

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

siapkan_database()
st.title("📋 Smart Attendance QR Code")

sesi_url = st.query_params.get("sesi")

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
        st.caption("Mahasiswa dapat scan QR ini dari jaringan internet mana pun yang dapat mengakses website.")
        st.code(alamat)

        st.markdown("### Daftar Kehadiran")
        data = baca_absensi(nama_sesi)
        st.metric("Jumlah Mahasiswa Hadir", len(data))

        if data:
            st.dataframe(
                [{"NIM": r[0], "Nama": r[1], "Kelas": r[2], "Waktu": r[3]} for r in data],
                use_container_width=True,
                hide_index=True
            )
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["NIM", "Nama", "Kelas", "Waktu"])
            writer.writerows(data)
            st.download_button(
                "Download daftar hadir CSV",
                output.getvalue().encode("utf-8-sig"),
                file_name="daftar_hadir.csv",
                mime="text/csv"
            )
        else:
            st.info("Belum ada mahasiswa yang hadir.")
    else:
        st.info("Masukkan alamat website publik setelah aplikasi berhasil di-deploy.")
