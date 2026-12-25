# Camera

> **Art Direction v3 note (`art-direction-v3.md`, only when the brief says `Motion: v3`):** the K-NN entries become the vocabulary of one continuous camera track instead of one mode per beat; the "one move per beat / no same move in consecutive beats / <= 3 static beats / static-moving proportions" rules are replaced by section 1 of that file. All speed limits, the zero-velocity rule and the camera SFX rules below stay in force. K-10, K-11, K-12, K-15, K-16, K-17 remain per-beat accents.

Use: choose one camera mode per beat from the index, then fetch the entry with `Grep pattern="^### K-02 " -A 8` on this file. Camera IDs are K-NN (K-01 is Statis, the default). Entry fields are in Indonesian; "Remotion:" lines are implementation hints. In default Motion v3, K-NN entries act as moves on the continuous `<JmWorldCamera>` track (`art-direction-v3.md`). Quota note (A-1): Impact kick (K-16) counts in quota group A together with shake.

## Selection index (17 incl. Statis; ID name - cocok untuk)
K-01 Statis (tahan) - Default, informasi padat, angka
K-02 Push-in lambat - Fokus, tegang, kata kunci
K-03 Pull-out lambat - Pengungkapan, gambaran besar
K-04 Pan horizontal - Daftar, perbandingan, perjalanan
K-05 Tilt vertikal - Tumpukan, naik-turun
K-06 Drift diagonal - Suasana tenang, latar luas
K-07 Parallax slide - Diorama, ruang isometrik
K-08 Dolly-in ke objek - Detail penting, reveal
K-09 Orbit (arc) - Objek 3D, denah, diorama
K-10 Rack focus - Perhatian berpindah antar objek
K-11 Roll miring - Bingung, tegang
K-12 Dolly zoom - Kaget, tiba-tiba sadar
K-13 Handheld halus - Nuansa hidup, dokumenter
K-14 Crane naik atau turun - Awal dan akhir, perubahan skala cerita
K-15 Whip kamera - Peralihan topik
K-16 Impact kick - Hit atau benturan (hitung bersama kuota shake)
K-17 Reframe punch - Kata kunci

## Camera rules - intro (verbatim)
### Kamera (statis atau bergerak)

Kamera adalah **tambahan**, bukan pengganti. Kamera statis tetap sah dan tetap jadi default. Kamera bergerak dipakai untuk memberi variasi dan rasa ruang.

- Setiap beat memilih satu **mode kamera**: Statis atau salah satu gerak dari katalog. Mode kamera dicatat per beat di storyboard dan timeline.
- Pegangan proporsi di video 30 detik: kamera statis sekitar 35–50% beat, kamera bergerak sekitar 50–65% beat. Jenis gerak kamera tidak sama dua beat berturut-turut, dan maksimal 3 beat statis berturut-turut. Beat hook memakai statis atau push-in lambat supaya terbaca.
- Seluruh adegan (latar, objek, teks) berada di satu **rig kamera**. Kamera digerakkan dengan `transform` pada rig. Lapisan punya kedalaman supaya terjadi parallax: jauh 0.3×, tengah 1×, dekat 1.6×.
- Latar dan objek dibuat dengan overscan sekitar 12% supaya tepi tidak pernah terlihat saat kamera bergerak.

## Camera entries
### K-01 Statis (tahan)
Perlakuan: Rig diam, kehidupan datang dari latar, gerak hidup, dan objek
Parameter: Seluruh beat
Cocok untuk: Default, informasi padat, angka

### K-02 Push-in lambat
Perlakuan: Skala 1 → 1.06–1.10 sepanjang beat
Parameter: Seluruh beat, `--ease-camera`
Cocok untuk: Fokus, tegang, kata kunci

### K-03 Pull-out lambat
Perlakuan: Skala 1.10 → 1 sepanjang beat
Parameter: Seluruh beat, `--ease-camera`
Cocok untuk: Pengungkapan, gambaran besar

### K-04 Pan horizontal
Perlakuan: Rig bergeser x sebesar 60–120 px searah isi
Parameter: Seluruh beat, `--ease-camera`
Cocok untuk: Daftar, perbandingan, perjalanan

### K-05 Tilt vertikal
Perlakuan: Rig bergeser y sebesar 80–140 px
Parameter: Seluruh beat, `--ease-camera`
Cocok untuk: Tumpukan, naik-turun

### K-06 Drift diagonal
Perlakuan: Geser x dan y sekitar 40 px dengan rotasi maksimal 1°
Parameter: Siklus panjang, `--ease-camera`
Cocok untuk: Suasana tenang, latar luas

### K-07 Parallax slide
Perlakuan: Rig bergeser, tiga lapisan bergerak dengan rasio berbeda
Parameter: 0.3× / 1× / 1.6×
Cocok untuk: Diorama, ruang isometrik

### K-08 Dolly-in ke objek
Perlakuan: Skala 1 → 1.25 dengan titik fokus di objek utama
Parameter: 800–1200 ms, `--ease-camera`
Cocok untuk: Detail penting, reveal

### K-09 Orbit (arc)
Perlakuan: Rig berputar rotateY ±12° dengan perspektif 1400 px
Parameter: 1000–1500 ms, `--ease-camera`
Cocok untuk: Objek 3D, denah, diorama

### K-10 Rack focus
Perlakuan: Fokus berpindah: lapis depan blur 0 → 8 px, lapis belakang 8 → 0 px
Parameter: 580–800 ms, `--ease-in-out`
Cocok untuk: Perhatian berpindah antar objek

### K-11 Roll miring
Perlakuan: Rotasi rig ±3° lalu kembali
Parameter: 920–1400 ms, `--ease-camera`
Cocok untuk: Bingung, tegang

### K-12 Dolly zoom
Perlakuan: Objek utama 1 → 1.15 sementara latar 1 → 0.95
Parameter: 1000 ms, `--ease-camera`
Cocok untuk: Kaget, tiba-tiba sadar

### K-13 Handheld halus
Perlakuan: Sway sinus x ±3 px, y ±2 px, rotasi ±0.2°
Parameter: Periode 3–4 detik, kontinu
Cocok untuk: Nuansa hidup, dokumenter

### K-14 Crane naik atau turun
Perlakuan: Rig naik atau turun 200–300 px dengan parallax
Parameter: 1150–1700 ms, `--ease-camera`
Cocok untuk: Awal dan akhir, perubahan skala cerita

### K-15 Whip kamera
Perlakuan: Geser cepat dengan blur 6–14 px lalu settle, satu sentakan
Parameter: 350 ms, `--ease-whip`, bagian dari transisi
Cocok untuk: Peralihan topik

### K-16 Impact kick
Perlakuan: Rig terdorong 6–10 px lalu kembali bersama hit
Parameter: 320 ms, `--spring-crisp`
Cocok untuk: Hit atau benturan (hitung bersama kuota shake)
Skill note (A-1): counts in quota group A together with shake (max 3 combined per video).

### K-17 Reframe punch
Perlakuan: Skala 1 → 1.12 mengikuti kata kunci lalu tahan
Parameter: 580 ms, `--spring-snappy`
Cocok untuk: Kata kunci

## Camera rules (verbatim)
Aturan kamera:

1. **Selalu mulus.** Gerak kamera memakai `--ease-camera` (atau easing in-out), mulai dan berhenti di kecepatan nol. Whip tetap diakhiri settle halus.
2. **Satu gerak kamera per beat.** Kombinasi maksimal dua gerak yang searah (misalnya push-in dengan drift kecil). Dua gerak kamera yang saling berlawanan tidak boleh berjalan bersamaan.
3. **Batas kecepatan.** Gerak lambat maksimal 40 px/detik atau skala 3%/detik. Gerak sedang (dolly, orbit, crane, roll, dolly zoom) maksimal 250 px/detik. Hanya whip yang lebih cepat dan wajib memakai blur.
4. **Skala kamera maksimal 1.25.** Parallax memakai rasio kedalaman tetap sepanjang beat, tidak berubah di tengah gerak.
5. **Teks tetap terbaca.** Selama blok teks utama dibaca (setelah selesai masuk), kecepatan kamera maksimal 12 px/detik atau skala 0.8%/detik. Teks tidak boleh keluar dari zona aman di titik ekstrem gerak kamera.
6. **Sesuai Aturan tuntas.** Gerak lambat boleh mulai bersama beat. Gerak sedang dan cepat mulai setelah animasi utama selesai masuk. Di batas beat, kamera lama mengalir keluar dan kamera baru mulai dari kecepatan nol atau dari kecepatan yang disambung (velocity-matched).
7. **Tidak ada goyang acak.** Handheld memakai sinus berperiode, bukan noise acak, supaya tidak terlihat patah.
8. **Kuota.** Gerak kamera sedang atau cepat maksimal 40% beat. Impact kick maksimal 3 per video bersama shake.
9. **Objek 3D tidak berayun terus-menerus.** Kemiringannya diam, mengikuti aksi, atau mengikuti kamera (tilt-follow).
10. **SFX kamera.** Whoosh lembut untuk dolly, orbit, crane, dan whip. Push, pull, dan pan lambat tanpa SFX.
