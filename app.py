import os
from datetime import date, timedelta
from flask import Flask, redirect, render_template, request, session, url_for
from db import conn, init_db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.secret_key = "rahasia-perpustakaan"
init_db()

@app.route("/")
def index():
    return redirect(url_for("buku" if session.get("role") else "login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    msg = request.args.get("msg", "")
    if request.method == "POST":
        u, p = request.form["username"].strip(), request.form["password"]
        with conn() as c:
            for role, tb, pk, nm in (
                ("petugas", "PETUGAS", "id_petugas", "nama_petugas"),
                ("anggota", "ANGGOTA", "id_anggota", "nama_anggota"),
            ):
                r = c.execute(f"SELECT * FROM {tb} WHERE username=? AND password=?", (u, p)).fetchone()
                if r:
                    session.update(role=role, id=r[pk], nama=r[nm])
                    return redirect(url_for("buku"))
        msg = "Username atau password salah."
    return render_template("login.html", msg=msg)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login", msg="Logout berhasil."))

@app.route("/register", methods=["GET", "POST"])
def register():
    msg = ""
    if request.method == "POST":
        f = request.form
        u = f["username"].strip()
        with conn() as c:
            ada = c.execute(
                "SELECT 1 FROM PETUGAS WHERE username=? UNION SELECT 1 FROM ANGGOTA WHERE username=?",
                (u, u),
            ).fetchone()
            if ada:
                msg = "Username sudah digunakan."
            else:
                c.execute(
                    "INSERT INTO ANGGOTA VALUES(NULL,?,?,?,?,?)",
                    (u, f["password"], f["nama_anggota"].strip(), f["no_hp"].strip(), f["alamat"].strip()),
                )
                return redirect(url_for("login", msg="Registrasi berhasil."))
    return render_template("register.html", msg=msg)

@app.route("/buku", methods=["GET", "POST"])
def buku():
    if not session.get("role"):
        return redirect(url_for("login"))
    pet = session["role"] == "petugas"
    with conn() as c:
        if request.method == "POST" and pet:
            f = request.form
            if f.get("aksi") == "hapus":
                c.execute("DELETE FROM BUKU WHERE id_buku=?", (int(f["id_buku"]),))
            elif f.get("id_buku"):
                c.execute(
                    "UPDATE BUKU SET judul_buku=?,penulis=?,stok=? WHERE id_buku=?",
                    (f["judul_buku"].strip(), f["penulis"].strip(), int(f["stok"]), int(f["id_buku"])),
                )
            else:
                c.execute(
                    "INSERT INTO BUKU VALUES(NULL,?,?,?)",
                    (f["judul_buku"].strip(), f["penulis"].strip(), int(f["stok"])),
                )
            return redirect(url_for("buku"))
        q = request.args.get("q", "").strip()
        eid = request.args.get("edit", "")
        edit = c.execute("SELECT * FROM BUKU WHERE id_buku=?", (eid,)).fetchone() if pet and eid.isdigit() else None
        rows = c.execute(
            "SELECT * FROM BUKU WHERE judul_buku LIKE ? OR penulis LIKE ? ORDER BY id_buku",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()
    return render_template("buku.html", rows=rows, q=q, edit=edit, pet=pet)

@app.route("/pinjam", methods=["GET", "POST"])
def pinjam():
    if session.get("role") != "anggota":
        return redirect(url_for("buku"))
    with conn() as c:
        if request.method == "POST":
            f = request.form
            id_pet = c.execute("SELECT id_petugas FROM PETUGAS LIMIT 1").fetchone()[0]
            if f.get("aksi") == "kembali":
                idp = int(f["id_peminjaman"])
                r = c.execute(
                    "SELECT id_buku,tanggal_jatuh_tempo FROM PEMINJAMAN WHERE id_peminjaman=? AND id_anggota=?",
                    (idp, session["id"]),
                ).fetchone()
                if r:
                    tgl = date.today().isoformat()
                    denda = max(0, (date.fromisoformat(tgl) - date.fromisoformat(r["tanggal_jatuh_tempo"])).days) * 1000
                    c.execute("UPDATE PEMINJAMAN SET status='Dikembalikan' WHERE id_peminjaman=?", (idp,))
                    c.execute("UPDATE BUKU SET stok=stok+1 WHERE id_buku=?", (r["id_buku"],))
                    c.execute("INSERT OR IGNORE INTO PENGEMBALIAN VALUES(NULL,?,?,?,?)", (idp, id_pet, tgl, denda))
            else:
                ib = int(f["id_buku"])
                c.execute("UPDATE BUKU SET stok=stok-1 WHERE id_buku=? AND stok>0", (ib,))
                c.execute(
                    "INSERT INTO PEMINJAMAN VALUES(NULL,?,?,?,?,?,?)",
                    (session["id"], ib, id_pet, f["tanggal_pinjam"], f["tanggal_jatuh_tempo"], "Dipinjam"),
                )
            return redirect(url_for("pinjam"))
        buku_ok = c.execute("SELECT * FROM BUKU WHERE stok>0 ORDER BY judul_buku").fetchall()
        riwayat = c.execute(
            "SELECT p.*,b.judul_buku FROM PEMINJAMAN p JOIN BUKU b ON b.id_buku=p.id_buku "
            "WHERE p.id_anggota=? ORDER BY p.id_peminjaman DESC",
            (session["id"],),
        ).fetchall()
    return render_template(
        "pinjam.html",
        buku_ok=buku_ok,
        riwayat=riwayat,
        t0=date.today().isoformat(),
        t7=(date.today() + timedelta(7)).isoformat(),
    )

@app.route("/anggota", methods=["GET", "POST"])
def anggota():
    if session.get("role") != "petugas":
        return redirect(url_for("buku"))
    msg = ""
    with conn() as c:
        if request.method == "POST":
            f = request.form
            u = f["username"].strip()
            ada = c.execute(
                "SELECT 1 FROM PETUGAS WHERE username=? UNION SELECT 1 FROM ANGGOTA WHERE username=?",
                (u, u),
            ).fetchone()
            if ada:
                msg = "Username sudah digunakan."
            else:
                c.execute(
                    "INSERT INTO ANGGOTA VALUES(NULL,?,?,?,?,?)",
                    (u, f["password"], f["nama_anggota"].strip(), f["no_hp"].strip(), f["alamat"].strip()),
                )
                msg = "Data anggota tersimpan."
        rows = c.execute("SELECT * FROM ANGGOTA ORDER BY id_anggota").fetchall()
    return render_template("anggota.html", rows=rows, msg=msg)

@app.route("/transaksi", methods=["GET", "POST"])
def transaksi():
    if session.get("role") != "petugas":
        return redirect(url_for("buku"))
    with conn() as c:
        if request.method == "POST":
            f = request.form
            if f.get("aksi") == "kembali":
                idp = int(f["id_peminjaman"])
                r = c.execute("SELECT id_buku,tanggal_jatuh_tempo FROM PEMINJAMAN WHERE id_peminjaman=?", (idp,)).fetchone()
                if r:
                    tgl = f["tanggal_kembali"]
                    denda = max(0, (date.fromisoformat(tgl) - date.fromisoformat(r["tanggal_jatuh_tempo"])).days) * 1000
                    c.execute("UPDATE PEMINJAMAN SET status='Dikembalikan' WHERE id_peminjaman=?", (idp,))
                    c.execute("UPDATE BUKU SET stok=stok+1 WHERE id_buku=?", (r["id_buku"],))
                    c.execute("INSERT OR IGNORE INTO PENGEMBALIAN VALUES(NULL,?,?,?,?)", (idp, session["id"], tgl, denda))
            else:
                ib = int(f["id_buku"])
                c.execute("UPDATE BUKU SET stok=stok-1 WHERE id_buku=? AND stok>0", (ib,))
                c.execute(
                    "INSERT INTO PEMINJAMAN VALUES(NULL,?,?,?,?,?,?)",
                    (int(f["id_anggota"]), ib, session["id"], f["tanggal_pinjam"], f["tanggal_jatuh_tempo"], "Dipinjam"),
                )
            return redirect(url_for("transaksi"))
        ang = c.execute("SELECT * FROM ANGGOTA ORDER BY nama_anggota").fetchall()
        buk = c.execute("SELECT * FROM BUKU WHERE stok>0 ORDER BY judul_buku").fetchall()
        aktif = c.execute(
            "SELECT p.id_peminjaman,a.nama_anggota,b.judul_buku FROM PEMINJAMAN p "
            "JOIN ANGGOTA a ON a.id_anggota=p.id_anggota JOIN BUKU b ON b.id_buku=p.id_buku WHERE p.status='Dipinjam'"
        ).fetchall()
        rows = c.execute(
            "SELECT p.*,a.nama_anggota,b.judul_buku,k.tanggal_kembali,k.denda FROM PEMINJAMAN p "
            "JOIN ANGGOTA a ON a.id_anggota=p.id_anggota JOIN BUKU b ON b.id_buku=p.id_buku "
            "LEFT JOIN PENGEMBALIAN k ON k.id_peminjaman=p.id_peminjaman ORDER BY p.id_peminjaman DESC"
        ).fetchall()
    return render_template(
        "transaksi.html",
        ang=ang,
        buk=buk,
        aktif=aktif,
        rows=rows,
        t0=date.today().isoformat(),
        t7=(date.today() + timedelta(7)).isoformat(),
    )

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
