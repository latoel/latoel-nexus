# VO Eksternal (ElevenLabs / Google AI Studio)

Folder `02_Naskah_dan_Manifest` selalu memuat dua berkas VO eksternal yang
dibuat otomatis — tidak perlu diminta:

| Berkas | Isi |
|---|---|
| `vo-eksternal.txt` | Narasi bersih per babak (dipisah baris kosong), siap ditempel/diunggah ke ElevenLabs maupun Google AI Studio. Tanpa label babak, nomor detik, markup markdown, atau catatan gaya. |
| `vo-eksternal.json` | Metadata tiap babak/segmen: `id`, `tipe`, `judul_layar`, `teks_vo`, `jumlah_kata`, `estimasi_durasi_detik`, `catatan_gaya_suara`, `saran_nama_file_audio` — plus total estimasi durasi. |

Dihasilkan oleh helper bersama `plugins/_vo_eksternal.py` (nama berawalan `_`
sehingga bukan plugin sendiri — lihat AGENTS.md), dipanggil dari dua tempat:

1. **Tahap naskah** — `plugins/dikdaya_naskah_berita.py` menulis kedua berkas
   bersama `remotion_manifest.json`, `vo-tts-dot.txt`, `subtitle-eyd.txt`, dan
   `timestamps.json` (di dalam keputusan bahan yang sudah dikonfirmasi).
2. **Tahap render** — `plugins/studio_motion_grafis.py` menulis ulang keduanya
   SESUDAH gerbang konfirmasi `konfirmasi="ya"` (sebelum TTS menyentuh kuota),
   jadi berkas ikut termutakhir bila manifest disunting manual. Panggilan audit
   saja (tanpa konfirmasi) tidak mengubah folder.

Teks yang dibacakan dibersihkan: label (`Babak 1:`, `Narator:`, `Segmen 2 —`),
cap waktu (`[00:12]`, `(00:00-00:08)`, `detik 5`), markup markdown (`**`, `#`,
daftar `-`/`1.`), serta catatan gaya dalam kurung (`[jeda]`, `(musik)`) atau
baris `Catatan gaya:`/`Gaya:` dibuang. Kalimatnya sendiri tidak diubah.

Estimasi durasi memakai tempo 2,4 kata/detik (sama dengan estimasi naskah dan
render); timing final tetap mengikuti durasi audio TTS. Berkas hanya laporan
opsional di audit — hilangnya tidak memblokir render (temuan `OK` muncul bila
keduanya ada).
