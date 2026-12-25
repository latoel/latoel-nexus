# Smoothness rule and finish-first ("tuntas") rule

Load at storyboard (beat anatomy, timing budget) and build/QA (scrub test, tuntas test). These two rules apply to every layer; when they collide with any other rule, the smoothness rule wins (stated in the source).

### Aturan kehalusan gerak (tanpa patah)

Gerak yang patah (tersentak, melompat, berhenti mendadak, atau berkedip di titik ulang) adalah kesalahan yang paling merusak di video ini. Aturan ini berlaku untuk **semua lapisan** tanpa kecuali: transisi, animasi teks dan objek, latar, gerak hidup (movement effect), efek overlay, kamera, dan objek. Bila aturan ini bertabrakan dengan aturan lain di dokumen, aturan kehalusan yang menang.

| Lapisan | Cara menjaganya mulus | Penyebab patah yang dilarang |
|---|---|---|
| Transisi | Overlap, pasangan easing, elemen penghubung, kecepatan diteruskan dari Out ke In | Frame kosong, easing sama dua arah, gerak cepat tanpa blur |
| Animasi teks dan objek | Easing atau spring, mulai dan berhenti di kecepatan nol, satu osilasi | Berhenti mendadak, `linear` untuk posisi, gerak dipotong lalu diulang |
| Latar | Crossfade 700–900 ms, loop sempurna, kecepatan lembut | Latar berganti instan, kedip di titik ulang loop, partikel muncul tiba-tiba |
| Gerak hidup | Sinus atau easing in-out, amplitudo naik halus saat mulai | Gerak mulai dengan sentakan, dua gerak melawan satu sama lain |
| Efek overlay | Selubung naik–puncak–turun, fade masuk dan keluar | Efek menyala atau mati instan |
| Kamera | `--ease-camera`, kecepatan nol di awal dan akhir, batas kecepatan, overscan | Start atau stop mendadak, goyang acak, dua gerak kamera berlawanan |
| Objek | Masuk dan keluar berkurva, gerak hidup kecil | Muncul atau hilang di tempat, berpindah tiba-tiba, bergetar |

Aturan teknis untuk semua lapisan:

1. **Kecepatan kontinu.** Posisi, skala, rotasi, dan opacity digerakkan lewat kurva kontinu (easing, spring, atau keyframe berkurva). Tidak ada lompatan nilai antar frame, dan tidak ada elemen yang tiba-tiba muncul, hilang, atau berpindah tempat.
2. **Mulai dan berhenti di kecepatan nol,** atau teruskan kecepatannya ke gerak berikutnya (velocity-matched). Bila dua gerak berurutan memakai elemen yang sama, gabungkan jadi satu kurva atau pakai spring yang mewarisi kecepatan. Jangan memutus lalu memulai ulang.
3. **Posisi, skala, dan rotasi tidak pernah `linear`.** `linear` hanya untuk partikel, garis lantai, readout, aliran garis, dan loop berkecepatan konstan, itu pun dengan fade di ujungnya.
4. **Anti-strobing.** Render 60 fps dengan motion blur (shutter sekitar 180°, 4–8 sampel subframe). Perpindahan lebih dari 12 px per frame (720 px/detik) wajib memakai blur searah gerak supaya gerak cepat tidak terlihat meloncat antar frame.
5. **Posisi sub-piksel.** Jangan membulatkan posisi ke piksel penuh. Gerak lambat (di bawah 30 px/detik) memakai `transform` dengan nilai desimal supaya tidak bergetar langkah-demi-langkah. Elemen yang bergerak diberi `will-change: transform`.
6. **Loop tanpa sambungan.** Latar dan gerak hidup memakai loop sempurna: nilai dan kecepatan akhir sama dengan awal (sinus atau jalur tertutup), panjang loop kelipatan 1 detik, partikel masuk dan keluar lewat fade, tidak ada kedip di titik ulang.
7. **Satu animator per properti.** Dua animasi tidak boleh mengendalikan properti yang sama pada waktu yang sama.
8. **Gerak utama hanya lewat `transform` dan `opacity`.** Jangan menganimasikan width, height, top, left, atau radius blur besar per frame. Glow dianimasikan lewat opacity layer glow.
9. **Efek punya selubung.** Setiap efek dan gerak kejut naik, memuncak, lalu turun (minimal 8 frame naik dan 12 frame turun pada 60 fps), tidak menyala atau mati mendadak. Shake, glitch, dan chromatic split tetap berselubung, hanya untuk konteks yang sesuai, maksimal 3 per video.
10. **Tidak ada frame kosong atau kelap-kelip.** Di antara dua beat selalu ada latar atau elemen penghubung yang tampak.
11. **Uji gosok (scrub test).** Geser playhead pelan di setiap transisi, animasi, dan gerak kamera. Bila ada lonjakan, kedutan, atau berhenti tiba-tiba, perbaiki kurvanya atau perpanjang durasinya sebelum lanjut.
12. **Bila ragu, pilih lebih lambat dan lebih halus** (easing out lembut, durasi lebih panjang), bukan lebih cepat.
13. **60 fps, timing berbasis waktu.** Semua durasi ditulis dalam milidetik dan dihitung dari waktu, bukan dari jumlah frame, sehingga gerak tetap sama di 60 fps. Satu frame = 16.7 ms. Easing dan spring dievaluasi di setiap frame (spring memakai langkah integrasi tetap 1/120 detik). Jangan menurunkan ke 30 fps atau memakai gerak per langkah yang kasar kecuali memang efek `steps()` yang disengaja.

### Aturan tuntas (selesai dulu, baru pindah)

Pace v1.3 sekitar 15% lebih lambat dari v1.2 supaya setiap animasi sempat selesai. Aturannya: **animasi utama harus tuntas sebelum animasi utama berikutnya mulai.** Tuntas berarti elemen sudah berhenti di posisi akhirnya (atau tinggal gerak hidup yang halus) dan sempat terbaca.

Anatomi satu beat:

| Fase | Porsi beat | Isi |
|---|---|---|
| Masuk | Maksimal 50% | Animasi utama berjalan sampai berhenti di posisi akhir (teks, objek, aksen) |
| Hold | Minimal 20% dan minimal 0.4 detik | Semua diam atau hanya gerak hidup. Informasi terbaca |
| Keluar (transisi) | Maksimal 30%, overlap dengan masuk beat berikutnya | Elemen lama keluar dan elemen baru masuk |

Contoh beat 2.3 detik: masuk maksimal 1.15 detik, hold minimal 0.46 detik, keluar maksimal 0.69 detik.

1. **Keluar baru mulai setelah semua animasi utama beat itu berhenti dan hold selesai.** Transisi tidak pernah memotong animasi yang belum selesai.
2. Animasi pada elemen yang sama berurutan dan tuntas satu per satu. Animasi pada elemen berbeda boleh tumpang tindih (hand-off) hanya bila animasi sebelumnya sudah melewati sekitar 80% progres dan tinggal melambat, dan perhatian penonton hanya pada satu gerakan besar pada satu waktu.
3. Maksimal 3 animasi utama per beat (teks, objek, aksen), masing-masing paling lama `--dur-hero` (690 ms).
4. Gerak kamera lambat (di bawah 40 px/detik) boleh mulai bersama beat. Gerak kamera sedang dan cepat mulai setelah animasi utama selesai masuk.
5. Bila narasi terlalu cepat untuk menuntaskan semua animasi: kurangi jumlah kata, elemen, atau animasi, atau gabung dua beat. Jangan mempercepat atau memotong animasi, dan jangan mengubah audio.
6. **Uji tuntas.** Di frame saat Keluar dimulai, tidak ada elemen utama yang masih bergerak lebih dari 5% dari total jaraknya. Bila ada, perpanjang beat, pendekkan animasi, atau kurangi isi.
7. Gerak hidup (glow, partikel, idle loop) dan latar dikecualikan: mereka tetap bergerak.
