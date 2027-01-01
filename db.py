import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE_DIR, "perpus.db")

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c

def init_db():
    with conn() as c:
        c.executescript(
            "CREATE TABLE IF NOT EXISTS PETUGAS("
            "id_petugas INTEGER PRIMARY KEY AUTOINCREMENT,"
            "username TEXT UNIQUE NOT NULL,password TEXT NOT NULL,"
            "nama_petugas TEXT NOT NULL,no_hp TEXT NOT NULL,alamat TEXT NOT NULL);"
            "CREATE TABLE IF NOT EXISTS ANGGOTA("
            "id_anggota INTEGER PRIMARY KEY AUTOINCREMENT,"
            "username TEXT UNIQUE NOT NULL,password TEXT NOT NULL,"
            "nama_anggota TEXT NOT NULL,no_hp TEXT NOT NULL,alamat TEXT NOT NULL);"
            "CREATE TABLE IF NOT EXISTS BUKU("
            "id_buku INTEGER PRIMARY KEY AUTOINCREMENT,"
            "judul_buku TEXT NOT NULL,penulis TEXT NOT NULL,"
            "stok INTEGER NOT NULL CHECK(stok >= 0));"
            "CREATE TABLE IF NOT EXISTS PEMINJAMAN("
            "id_peminjaman INTEGER PRIMARY KEY AUTOINCREMENT,"
            "id_anggota INTEGER NOT NULL REFERENCES ANGGOTA(id_anggota),"
            "id_buku INTEGER NOT NULL REFERENCES BUKU(id_buku),"
            "id_petugas INTEGER NOT NULL REFERENCES PETUGAS(id_petugas),"
            "tanggal_pinjam TEXT NOT NULL,tanggal_jatuh_tempo TEXT NOT NULL,"
            "status TEXT NOT NULL);"
            "CREATE TABLE IF NOT EXISTS PENGEMBALIAN("
            "id_pengembalian INTEGER PRIMARY KEY AUTOINCREMENT,"
            "id_peminjaman INTEGER UNIQUE NOT NULL REFERENCES PEMINJAMAN(id_peminjaman),"
            "id_petugas INTEGER NOT NULL REFERENCES PETUGAS(id_petugas),"
            "tanggal_kembali TEXT NOT NULL,denda INTEGER NOT NULL DEFAULT 0);"
        )
        if not c.execute("SELECT 1 FROM PETUGAS").fetchone():
            c.execute(
                "INSERT INTO PETUGAS VALUES(NULL,?,?,?,?,?)",
                ("ridoh", "25650202", "Rido karey", "081200001111", "Wakoko"),
            )
        if not c.execute("SELECT 1 FROM ANGGOTA").fetchone():
            c.execute(
                "INSERT INTO ANGGOTA VALUES(NULL,?,?,?,?,?)",
                ("aldo", "25650202", "aldo karom", "081234567890", "Wakoko"),
            )
        if not c.execute("SELECT 1 FROM BUKU").fetchone():
            c.executemany(
                "INSERT INTO BUKU VALUES(NULL,?,?,?)",
                [
                    ("Laskar Pelangi", "Andrea Hirata", 4),
                    ("Bumi Manusia", "Pramoedya", 2),
                ],
            )
