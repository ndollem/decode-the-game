# Decode The Game: motion graphic taktik sepak bola

Skill untuk agen (Claude Code, Codex) yang membuat **footage taktik bergrafis** (16:9 atau 9:16) atau **video penjelasan vertikal** berbahasa Indonesia dari footage pertandingan: pemain dilacak, lalu diberi ring, garis formasi, zona, panah, jejak bola, dan label.

**Status:** diuji di Mac Apple Silicon dengan Claude. Windows dan Codex belum teruji.

## Kebutuhan

- Mac Apple Silicon dengan macOS 15 ke atas, atau Windows 10/11 64-bit
- 6 GB ruang kosong; unduhan sekitar 2 GB saat memasang
- Claude Code, atau aplikasi ChatGPT desktop (Codex)

## Pasang

1. Ambil repo ini, lalu buat zip pemasangnya:

   ```bash
   git clone https://github.com/ndollem/decode-the-game.git
   ```

   ```bash
   python3 decode-the-game/distribution/package.py
   ```

2. Ekstrak zip dari `decode-the-game/dist/` ke folder lain.
3. Buka folder hasil ekstrak di aplikasi, lalu tulis: `Pasang skill ini sesuai README.md`.

Panduan lengkap untuk pengguna (memasang, memakai, mengatasi masalah) ada di [distribution/README.md](distribution/README.md).

Riwayat versi: [CHANGELOG.md](.agents/skills/football-tactics-motion/CHANGELOG.md).

## Isi repo

| Folder | Isi |
|---|---|
| `.agents/skills/football-tactics-motion/` | skill: instruksi (`SKILL.md`), skrip, aset, dan tes |
| `distribution/README.md` | panduan pengguna, ikut di dalam zip |
| `distribution/install.py`, `package.py` | installer dan pembuat zip |
| `distribution/workspace/` | isi awal folder kerja pengguna |
| `distribution/codex-test-checklist.md` | lembar uji untuk Codex |

## Mengubah skill

Tes memakai environment yang dibuat saat memasang (`~/.football-tactics-motion`).

```bash
uv run --no-project --python 3.12 .agents/skills/football-tactics-motion/scripts/run.py test -q
```

```bash
~/.football-tactics-motion/venv/bin/python -m pytest distribution/tests -q
```

Sesudah mengubah skill, naikkan angka di `.agents/skills/football-tactics-motion/VERSION`, catat di `CHANGELOG.md` di folder yang sama, lalu bangun ulang zip dengan `python3 distribution/package.py`.

## Yang tidak boleh masuk repo

Footage pertandingan, hasil video, dan kunci API. `.gitignore` menolaknya; jangan dipaksa.

## Lisensi

Belum ada lisensi, jadi hak cipta tetap pada pemilik repo. Font Barlow Condensed memakai SIL Open Font License (lihat `assets/composition/fonts/OFL.txt` di dalam skill). Footage yang kamu proses tetap milik pemegang haknya: pastikan boleh dipublikasikan.
