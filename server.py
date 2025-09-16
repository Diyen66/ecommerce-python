from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import parse_qs

KERANJANG = []

# Baca data json
with open("data.json", "r") as f:
    list_barang = json.load(f)


class MyHandler(BaseHTTPRequestHandler):
    # render halaman index.html 
    def render_index(self, result_html=""):
        with open("index.html", "r") as f:
            html = f.read()

        table_rows = ""
        for kode, info in list_barang.items():
            table_rows += f"""
            <tr>
                <td>{kode}</td>
                <td>{info['Nama']}</td>
                <td>Rp.{info['Harga_beli']:,}</td>
                <td>Rp.{info['Harga_jual']:,}</td>
                <td>
                    <form method='POST' action='/beli'>
                        <input type='hidden' name='kode' value='{kode}'>
                        <button type='submit'>Tambah Keranjang</button>
                    </form>
                </td>
            </tr>
            """

        html = html.replace("<!--DATA_TABEL-->", table_rows)
        html = html.replace("<!--RESULT-->", result_html)

        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def tampilkan_keranjang(self, pesan=""):
        with open("keranjang.html", "r") as f:
            html = f.read()

        rows = ""
        for idx, item in enumerate(KERANJANG):
            rows += f"""
            <tr>
                <td>{item['Kode']}</td>
                <td>{item['Nama']}</td>
                <td>{item['Jumlah']}</td>
                <td>Rp.{item['Harga Satuan']:,}</td>
                <td>Rp.{item['Subtotal']:,}</td>
                <td>
                    <form method="POST" action="/ubah" style="display:inline;">
                        <input type="hidden" name="idx" value="{idx}">
                        <input type="number" name="jumlah" value="{item['Jumlah']}" min="1">
                        <button type="submit">Ubah jumlah</button>
                    </form>
                    <form method="POST" action="/hapus" style="display:inline;">
                        <input type="hidden" name="idx" value="{idx}">
                        <button type="submit">Hapus</button>
                    </form>
                </td>
            </tr>
            """
        html = html.replace("<!--ITEM_KERANJANG-->", rows)
        html = html.replace("<!--RESULT-->", pesan)

        checkout_button = ""
        if KERANJANG:
            checkout_button = """
            <form method="GET" action="/bayar" style="margin-top:20px;">
                <button type="submit">Checkout</button>
            </form>
            """
        html = html.replace("<!--CHECKOUT_BUTTON-->", checkout_button)
        return html

    def render_bayar(self, items_html=""):
        with open("bayar.html", "r") as f:
            html = f.read()
        html = html.replace("<!--ITEM_BAYAR-->", items_html)

        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    # get 
    def do_GET(self):
        if self.path == "/":
            self.render_index()
        elif self.path == "/keranjang":
            html = self.tampilkan_keranjang()
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        elif self.path.startswith("/bayar"):
            self.tampilkan_halaman_bayar()

    # post 
    def do_POST(self):
        content_length = int(self.headers["Content-Length"])
        post_data = self.rfile.read(content_length).decode()
        data = parse_qs(post_data)

        global KERANJANG

        # Tambah keranjang
        if self.path == "/beli":
            kode = data.get("kode", [""])[0].upper()
            jumlah = int(data.get("jumlah", [1])[0])

            if kode in list_barang:
                info = list_barang[kode]
                total = info["Harga_jual"] * jumlah

                if any(item["Kode"] == kode for item in KERANJANG):
                    pesan = f"<p style='color:red;'>Barang {info['Nama']} sudah ada di keranjang!</p>"
                else:
                    KERANJANG.append(
                        {
                            "Kode": kode,
                            "Nama": info["Nama"],
                            "Jumlah": jumlah,
                            "Harga Satuan": info["Harga_jual"],
                            "Subtotal": total,
                        }
                    )
                    pesan = f"<p style='color:green;'>Barang {info['Nama']} ditambahkan ke keranjang.</p>"

                self.render_index(pesan)
            else:
                self.render_index("<p style='color:red;'>Kode barang tidak ditemukan!</p>")

        # Ubah jumlah barang 
        elif self.path == "/ubah":
            idx = int(data.get("idx", [0])[0])
            jumlah_baru = int(data.get("jumlah", [1])[0])

            if 0 <= idx < len(KERANJANG):
                KERANJANG[idx]["Jumlah"] = jumlah_baru
                KERANJANG[idx]["Subtotal"] = KERANJANG[idx]["Harga Satuan"] * jumlah_baru
                pesan = f"<p style='color:green;'>Jumlah barang {KERANJANG[idx]['Nama']} diubah menjadi {jumlah_baru}.</p>"
            else:
                pesan = "<p style='color:red;'>Indeks barang tidak valid.</p>"

            html = self.tampilkan_keranjang(pesan)
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        # Hapus barang
        elif self.path == "/hapus":
            idx = int(data.get("idx", [0])[0])
            if 0 <= idx < len(KERANJANG):
                nama = KERANJANG[idx]["Nama"]
                del KERANJANG[idx]
                pesan = f"<p style='color:green;'>Barang {nama} dihapus dari keranjang.</p>"
            else:
                pesan = "<p style='color:red;'>Indeks barang tidak valid.</p>"

            html = self.tampilkan_keranjang(pesan)
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        # pembayaran 
        elif self.path == "/bayar":
            bayar_input = int(data.get("bayar", [0])[0])
            total = sum(item["Subtotal"] for item in KERANJANG)
            diskon = int(total * 0.05) if total > 100000 else 0
            setelah_diskon = total - diskon
            pajak = int(setelah_diskon * 0.10)
            grand_total = setelah_diskon + pajak

            if bayar_input < grand_total:
                kekurangan = grand_total - bayar_input
                items_html = f"<b style='color:red;'>Pembayaran gagal, kurang Rp.{kekurangan:,}</b>"
            else:
                # Struk
                items_html = """
                <h2>Struk Belanja</h2>
                <table border="1" cellspacing="0" cellpadding="5">
                    <tr>
                        <th>Nama Barang</th>
                        <th>Jumlah</th>
                        <th>Harga Satuan</th>
                        <th>Subtotal</th>
                    </tr>
                """
                for item in KERANJANG:
                    items_html += f"""
                    <tr>
                        <td>{item['Nama']}</td>
                        <td>{item['Jumlah']}</td>
                        <td>Rp.{item['Harga Satuan']:,}</td>
                        <td>Rp.{item['Subtotal']:,}</td>
                    </tr>
                    """
                items_html += "</table><br>"

                # Ringkasan dalam tabel
                items_html += f"""
                <table border="1" cellspacing="0" cellpadding="5">
                    <tr><td>Subtotal</td><td>: Rp.{total:,}</td></tr>
                    <tr><td>Diskon</td><td>: Rp.{diskon:,}</td></tr>
                    <tr><td>Pajak 10%</td><td>: Rp.{pajak:,}</td></tr>
                    <tr><td><b>Total Bayar</b></td><td><b>: Rp.{grand_total:,}</b></td></tr>
                """

                if bayar_input > grand_total:
                    kembalian = bayar_input - grand_total
                    items_html += f"<tr><td>Kembalian</td><td>: Rp.{kembalian:,}</td></tr>"

                items_html += "</table>"
                items_html += "<p><b>Terima kasih sudah belanja di toko!</b></p>"
                KERANJANG.clear()

            self.render_bayar(items_html)


    def tampilkan_halaman_bayar(self):
        total = sum(item["Subtotal"] for item in KERANJANG)
        diskon = int(total * 0.05) if total > 100000 else 0
        setelah_diskon = total - diskon
        pajak = int(setelah_diskon * 0.10)
        grand_total = setelah_diskon + pajak

        items_html = ""
        if KERANJANG:
            items_html = """
            <h2>Detail Keranjang</h2>
            <table border="1" cellspacing="0" cellpadding="5">
                <tr bgcolor="#f2f2f2">
                    <th>Nama Barang</th>
                    <th>Jumlah</th>
                    <th>Harga Satuan</th>
                    <th>Subtotal</th>
                </tr>
            """
            for item in KERANJANG:
                items_html += f"""
                <tr>
                    <td>{item['Nama']}</td>
                    <td>{item['Jumlah']}</td>
                    <td>Rp.{item['Harga Satuan']:,}</td>
                    <td>Rp.{item['Subtotal']:,}</td>
                </tr>
                """
            items_html += "</table><br>"

            items_html += f"""
            <table border="1" cellspacing="0" cellpadding="5">
                <tr><td>Subtotal</td><td>: Rp.{total:,}</td></tr>
                <tr><td>Diskon</td><td>: -Rp.{diskon:,}</td></tr>
                <tr><td>Pajak 10%</td><td>: +Rp.{pajak:,}</td></tr>
                <tr><td><b>Total Bayar</b></td><td><b>: Rp.{grand_total:,}</b></td></tr>
            </table>
            """

            items_html += """
            <form method="POST" action="/bayar" style="margin-top:20px;">
                <label>Masukkan jumlah pembayaran:</label><br>
                <input type="number" name="bayar" min="0" required>
                <button type="submit">Bayar</button>
            </form>
            """
        else:
            items_html = "<i>Belum ada barang di keranjang.</i>"

        self.render_bayar(items_html)


# jalankan server
host = "localhost"
port = 8080
print(f"Server berjalan di http://{host}:{port}")
server = HTTPServer((host, port), MyHandler)
server.serve_forever()
