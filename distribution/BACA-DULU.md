# Decode The Game: skill taktik sepak bola

Membuat footage taktik bergrafis (16:9 atau 9:16) atau video final vertikal dari footage pertandingan.

## Untuk editor

**Butuh:** Mac Apple Silicon (M1 atau lebih baru) dengan macOS 15+, atau Windows 10/11 64-bit; 6 GB ruang kosong; internet saat memasang; Claude Code atau aplikasi ChatGPT desktop (Codex) yang sudah login.

**Status:** diuji di Mac dengan Claude. **Windows belum teruji**, dan Codex belum teruji. Kalau ada yang gagal, kirim keluaran perintah `doctor` ke tim.

1. Ekstrak zip ini, buka foldernya di aplikasi.
2. Tulis: `Pasang skill ini sesuai BACA-DULU.md`
3. Setujui permintaan izin. Unduhannya sekitar 2 GB. Codex akan beberapa kali meminta izin, itu wajar.
4. Sesudah `SIAP`: tutup lalu buka lagi aplikasinya supaya skill baru terbaca. Buka folder `DecodeTheGame` di aplikasi, taruh footage di `footage/`, salin dan isi `form-brief.md`, lalu minta hasilnya. Contoh: `Buat footage taktik 16:9 dari footage/gol.mp4, brief-nya di brief-gol.md`. Kalau agennya tidak mengenali skill, tulis `pakai skill football-tactics-motion`.

**Suara otomatis (opsional, hanya video final):** minta alamat dan kunci tim, lalu isi sendiri di file `.football-tactics-motion/.env` di folder pengguna kamu. Jangan tempel kunci di chat. Tanpa kunci, kamu bisa memakai rekaman mp3 sendiri.

## Untuk agen yang memasang

1. Beri tahu editor apa yang akan terjadi, lalu tunggu persetujuan: mengunduh sekitar 2 GB (paket, model, browser render); memasang perender `hyperframes` secara global lewat `npm`; menaruh skill di `~/.claude/skills` dan `~/.agents/skills`; membuat folder `~/DecodeTheGame` dan `~/.football-tactics-motion` (termasuk file kunci kosong).
2. Pastikan `uv` ada. Bila tidak: Mac `brew install uv`; Windows `winget install --id=astral-sh.uv -e`. Bila Homebrew belum ada, minta editor memasangnya sendiri dari https://brew.sh (butuh password).
3. Dari folder ini jalankan:

   ```
   uv run --no-project --python 3.12 install.py
   ```

4. Bila installer menyebut yang kurang, jalankan perintah yang ditampilkannya dengan persetujuan editor, minta editor menutup dan membuka lagi aplikasi, lalu ulangi langkah 3.
5. Selesai bila installer berakhir tanpa error dan menampilkan `SIAP` beserta daftar folder. Peringatan dari pustaka di tengah jalan tidak masalah. Laporkan apa adanya bila gagal.

Jangan mengubah pengaturan izin atau sandbox aplikasi. Jangan membuka atau mencetak file `.env`.
