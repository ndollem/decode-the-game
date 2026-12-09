# Decode The Game: motion graphic taktik sepak bola

Skill untuk Claude Code atau Codex. Kamu memberi footage pertandingan dan sedikit keterangan, agen melacak pemain lalu menggambar ring, garis formasi, zona, panah, jejak bola, dan label.

Hasilnya salah satu dari:

- **Footage bergrafis** (16:9 atau 9:16) untuk diedit lagi, disertai panduan detik demi detik;
- **Video final** vertikal dengan judul, caption, dan voice-over berbahasa Indonesia.

## Yang dibutuhkan

- Mac Apple Silicon (M1 atau lebih baru) dengan macOS 15 ke atas, atau Windows 10/11 64-bit
- Claude Code, atau aplikasi ChatGPT desktop (Codex), sudah login
- Internet saat memasang
- 6 GB ruang kosong

Semua pekerjaan berat (pelacakan pemain, pengenalan ucapan, render video) berjalan di laptopmu sendiri, bukan di server, jadi model dan programnya harus ada di laptop:

| Bagian | Ukuran |
|---|---|
| Pustaka Python, sebagian besar PyTorch | 1,0 GB |
| Model pengenal ucapan | 0,5 GB |
| Model pelacak pemain | 0,4 GB |
| Perender video dan browser-nya | 0,3 GB |
| File kerja tiap video | 50–120 MB |

Terpasang sekitar 2,2 GB (diukur di Mac, belum termasuk Node dan FFmpeg). Sisa dari 6 GB itu cadangan.

## Memasang

1. Ekstrak zip, lalu buka folder hasil ekstraknya di aplikasi.
2. Tulis: `Pasang skill ini sesuai README.md`
3. Setujui permintaan izin sampai muncul `SIAP`. Codex akan beberapa kali meminta izin, itu wajar.
4. Tutup lalu buka lagi aplikasinya supaya skill baru terbaca.

## Memakai

1. Buka folder `DecodeTheGame` (ada di folder pengguna kamu) di aplikasi.
2. Taruh footage di `footage/`.
3. Salin `brief-template.md`, lalu isi: nama pemain, nomor, warna jersey, dan konteks taktiknya. Yang kosong tidak akan dikarang.
4. Minta hasilnya, misalnya: `Buat footage taktik 16:9 dari footage/match-01.mp4, brief-nya di brief-match-01.md`
5. Agen menunjukkan ceritanya dulu. Setujui atau koreksi, baru video dibuat.

Hasilnya ada di `projects/<nama>/render/`. Suara asli pertandingan tidak ikut, dan kamu yang memastikan footage boleh dipublikasikan.

**Suara otomatis (opsional, hanya video final):** minta alamat dan kunci tim, lalu isi sendiri di file `.football-tactics-motion/.env` di folder pengguna kamu. Jangan tempel kunci di chat. Tanpa kunci, kamu bisa memakai rekaman mp3 sendiri.

## Kalau ada masalah

| Yang terjadi | Yang dilakukan |
|---|---|
| Installer menyebut Node atau FFmpeg belum ada | setujui perintah pemasangan yang ditampilkan, buka ulang aplikasi, ulangi |
| Baru dipasang tapi "tidak ditemukan" | tutup lalu buka lagi aplikasinya |
| Agen tidak mengenali skill | tulis `pakai skill football-tactics-motion` |
| Render gagal di Codex | setujui agen menjalankan perintah render di luar sandbox |
| Lainnya | tulis `jalankan doctor`, lalu kirim hasilnya ke tim |

**Status pengujian:** diuji di Mac Apple Silicon dengan Claude. Windows dan Codex belum teruji.

## Isi paket

| Nama | Isi |
|---|---|
| `README.md` | dokumen ini |
| `install.py` | installer |
| `skill/` | skill yang dipasang |
| `workspace/` | isi awal folder `DecodeTheGame` |

## Instruksi untuk agen yang memasang

1. Beri tahu pengguna apa yang akan terjadi, lalu tunggu persetujuan: mengunduh sekitar 2 GB (pustaka, model, browser render); memasang perender `hyperframes` secara global lewat `npm`; menaruh skill di `~/.claude/skills` dan `~/.agents/skills`; membuat folder `~/DecodeTheGame` dan `~/.football-tactics-motion` (termasuk file kunci kosong).
2. Pastikan `uv` ada. Bila tidak: Mac `brew install uv`; Windows `winget install --id=astral-sh.uv -e`. Bila Homebrew belum ada, minta pengguna memasangnya sendiri dari https://brew.sh (butuh password).
3. Dari folder ini jalankan:

   ```
   uv run --no-project --python 3.12 install.py
   ```

4. Bila installer menyebut yang kurang, jalankan perintah yang ditampilkannya dengan persetujuan pengguna, minta pengguna menutup dan membuka lagi aplikasi, lalu ulangi langkah 3.
5. Selesai bila installer berakhir tanpa error dan menampilkan `SIAP` beserta daftar folder. Peringatan dari pustaka di tengah jalan tidak masalah. Laporkan apa adanya bila gagal.

Jangan mengubah pengaturan izin atau sandbox aplikasi. Jangan membuka atau mencetak file `.env`.
