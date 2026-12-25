# Motion families and living motion

Use: read the indexes, choose a motion family for each object by its character (M-NN) and a living motion for the main object of each beat (H-NN), then fetch entries with `Grep pattern="^### M-05 " -A 8`. Entry fields are in Indonesian; "Remotion:" lines are implementation hints.

## Selection index - motion families (16; ID name - cocok untuk)
M-01 Spring - Benda lunak, kartu, tombol
M-02 Mekanik (ratchet) - Roda gigi, tuas, jam, odometer
M-03 Gravitasi - Bola, kotak, huruf jatuh, tumpukan
M-04 Ayun (bandul) - Tanda tanya, pintu, bandul
M-05 Elastis - Karet, teks elastic stretch
M-06 Inersia - Geseran jauh, kereta, scroll
M-07 Magnet - Huruf tertarik, kapsul menyatu
M-08 Cairan/kental - Metaball, tinta, tetesan
M-09 Partikel/pecah - Pecah & susun, pixel dissolve
M-10 Gelombang stagger - Wave per huruf, barisan objek
M-11 Orbit (melingkar) - Satelit, planet, siklus
M-12 Gulir kontinu - Daftar, roller, slot
M-13 Lontar (slingshot) - Proyektil, roket kecil, kata melesat
M-14 Mekar (unfold radial) - Menu, kelopak, fan out
M-15 Lipat (fold) - Kertas, panel, origami
M-16 Aliran (flow) - Data, kawanan, antrean

## Selection index - living motion (18; ID name - cocok untuk)
H-01 Float (bob) - Objek ringan, balon, awan
H-02 Breathe - Objek utama yang diam, kartu hero
H-03 Sway - Tanaman, bandul kecil, bendera
H-04 Orbit kecil - Konsep, keterkaitan
H-05 Tilt-follow - Memberi kedalaman
H-06 Shimmer sweep - Elemen utama
H-07 Pulse ring - Aktif, sinyal
H-08 Trail path - Alur, data
H-09 Float mengambang jauh-dekat - Partikel pendukung
H-10 Wobble jelly - Tombol, node
H-11 Blink lembut - Kursor, lampu, status
H-12 Rotasi lambat - Roda gigi, kompas, planet
H-13 Scroll loop - Daftar, log, feed
H-14 Parallax berlapis - Diorama, ruang isometrik
H-15 Aliran garis putus - Aliran data, proses
H-16 Heartbeat - Kehidupan, urgensi
H-17 Kursor melayang - Tutorial, petunjuk
H-18 Ripple idle - Cairan, tinta

## Motion families - intro (verbatim)
### Keluarga gerak dan prinsip gerak

Pilih keluarga gerak sesuai watak objek. Spring hanya salah satunya.

## Motion family entries
### M-01 Spring
Perlakuan: Token `--spring-*`
Parameter: Lihat tabel spring
Cocok untuk: Benda lunak, kartu, tombol

### M-02 Mekanik (ratchet)
Perlakuan: Gerak bertahap, klik per langkah
Parameter: `steps(4–8)`, 45–90 ms per langkah
Cocok untuk: Roda gigi, tuas, jam, odometer

### M-03 Gravitasi
Perlakuan: Jatuh dipercepat, memantul 1–2 kali
Parameter: Jatuh 580–800 ms, restitusi 0.4–0.5
Cocok untuk: Bola, kotak, huruf jatuh, tumpukan

### M-04 Ayun (bandul)
Perlakuan: Sinus teredam, 2–3 ayunan
Parameter: Periode sekitar 800 ms, redaman 50% per ayun
Cocok untuk: Tanda tanya, pintu, bandul

### M-05 Elastis
Perlakuan: Merentang 1.2–1.4× lalu kembali dengan satu osilasi
Parameter: 460–580 ms
Cocok untuk: Karet, teks elastic stretch

### M-06 Inersia
Perlakuan: `--ease-glide` dengan momentum, berhenti pelan
Parameter: 690–1040 ms
Cocok untuk: Geseran jauh, kereta, scroll

### M-07 Magnet
Perlakuan: Akselerasi `--ease-in` menuju titik lalu snap
Parameter: 400 ms
Cocok untuk: Huruf tertarik, kapsul menyatu

### M-08 Cairan/kental
Perlakuan: Gelombang lambat, wobble satu osilasi, tepi meliuk
Parameter: 690–1040 ms
Cocok untuk: Metaball, tinta, tetesan

### M-09 Partikel/pecah
Perlakuan: Serpihan menyebar lalu menyusun ulang
Parameter: Stagger 8–20 ms
Cocok untuk: Pecah & susun, pixel dissolve

### M-10 Gelombang stagger
Perlakuan: Offset sinus per elemen
Parameter: 35–55 ms per elemen
Cocok untuk: Wave per huruf, barisan objek

### M-11 Orbit (melingkar)
Perlakuan: Jalur lingkar dengan kecepatan sudut halus, melambat di ujung
Parameter: 800–1200 ms
Cocok untuk: Satelit, planet, siklus

### M-12 Gulir kontinu
Perlakuan: Isi bergerak lalu melambat bertahap (decay) di titik berhenti
Parameter: 700–1000 ms
Cocok untuk: Daftar, roller, slot

### M-13 Lontar (slingshot)
Perlakuan: Tarik mundur 8–12%, melontar, mendarat dengan settle
Parameter: 460–600 ms
Cocok untuk: Proyektil, roket kecil, kata melesat

### M-14 Mekar (unfold radial)
Perlakuan: Elemen terbuka dari satu titik secara radial atau berlapis seperti kelopak
Parameter: 580–800 ms
Cocok untuk: Menu, kelopak, fan out

### M-15 Lipat (fold)
Perlakuan: Rotasi bertahap pada engsel garis 3D
Parameter: 520–690 ms
Cocok untuk: Kertas, panel, origami

### M-16 Aliran (flow)
Perlakuan: Banyak elemen mengikuti satu jalur atau medan dengan jeda stagger
Parameter: 800–1200 ms
Cocok untuk: Data, kawanan, antrean

## Motion family rules and principles (verbatim)
Aturan keluarga gerak: video 30 detik memakai minimal 5 keluarga berbeda (dari 16), dan spring tidak melebihi 40% dari beat.

Prinsip gerak:

- Elemen mendarat halus sesuai wataknya, tidak berhenti mendadak tanpa alasan. Benda keras boleh berhenti tegas (klik, thud).
- Elemen yang sama bisa berpindah dan berubah bentuk (morph) bila memang cocok dengan konteks.
- Satu elemen utama (hero) per transisi. Elemen lain mengikuti dengan memudar atau bergeser lebih sedikit.
- Gerak dimulai langsung tanpa jeda awal. Jeda hanya lewat `--stagger`.
- Kedalaman lewat skala dan peredupan: lapisan di belakang mengecil dan meredup saat lapisan depan masuk.
- Overshoot hanya satu osilasi.
- Blur hanya boleh ada selama transisi dan masuk/keluar teks (maksimal 12 px), bukan dekorasi statis.
- Setiap gerak mulai dan berhenti dengan kecepatan nol, atau kecepatannya diteruskan ke gerak berikutnya (Aturan kehalusan gerak).

## Living motion - intro (verbatim)
### Gerak hidup (movement effect)

Gerak hidup adalah gerak kecil yang berjalan terus pada objek, teks, dan lapisan selama beat, supaya tidak ada yang beku. Semuanya loop mulus (sinus atau easing in-out), amplitudo kecil, dan baru dimulai setelah gerak masuk objek tuntas (amplitudo naik halus selama 350 ms).

## Living motion entries
### H-01 Float (bob)
Perlakuan: Naik turun sinus
Parameter: ±6–10 px, siklus 3 detik
Cocok untuk: Objek ringan, balon, awan

### H-02 Breathe
Perlakuan: Skala berdenyut halus
Parameter: 1 ↔ 1.025, siklus 4 detik
Cocok untuk: Objek utama yang diam, kartu hero

### H-03 Sway
Perlakuan: Rotasi pada titik tumpu bawah
Parameter: ±1.5°, siklus 3.5 detik
Cocok untuk: Tanaman, bandul kecil, bendera

### H-04 Orbit kecil
Perlakuan: Satelit melingkar mengitari objek
Parameter: Radius 24–60 px, siklus 6–10 detik
Cocok untuk: Konsep, keterkaitan

### H-05 Tilt-follow
Perlakuan: Objek miring mengikuti posisi virtual kamera
Parameter: ±4°, ikut kamera
Cocok untuk: Memberi kedalaman

### H-06 Shimmer sweep
Perlakuan: Kilau melintasi permukaan
Parameter: 1.8 detik, sekali per beat
Cocok untuk: Elemen utama

### H-07 Pulse ring
Perlakuan: Cincin tipis berdenyut keluar dari objek
Parameter: Siklus 1.6 detik
Cocok untuk: Aktif, sinyal

### H-08 Trail path
Perlakuan: Titik menyusuri jalur dengan ekor memudar
Parameter: 2–3 detik per lintasan
Cocok untuk: Alur, data

### H-09 Float mengambang jauh-dekat
Perlakuan: Elemen kecil mendekat dan menjauh sedikit dari objek
Parameter: Siklus 5 detik
Cocok untuk: Partikel pendukung

### H-10 Wobble jelly
Perlakuan: Objek lunak bergoyang kecil setelah mendarat, satu osilasi
Parameter: 690 ms
Cocok untuk: Tombol, node

### H-11 Blink lembut
Perlakuan: Opacity 1 → 0.55 → 1
Parameter: Siklus 2.4 detik
Cocok untuk: Kursor, lampu, status

### H-12 Rotasi lambat
Perlakuan: Berputar kontinu
Parameter: 20–30 detik per putaran
Cocok untuk: Roda gigi, kompas, planet

### H-13 Scroll loop
Perlakuan: Isi menggulir terus tanpa sambungan terlihat
Parameter: Siklus 8–12 detik
Cocok untuk: Daftar, log, feed

### H-14 Parallax berlapis
Perlakuan: Tiga lapis bergerak dengan rasio berbeda
Parameter: 0.3× / 1× / 1.6×
Cocok untuk: Diorama, ruang isometrik

### H-15 Aliran garis putus
Perlakuan: Garis putus-putus mengalir sepanjang jalur
Parameter: 40–80 px/detik, `linear` dengan fade di ujung
Cocok untuk: Aliran data, proses

### H-16 Heartbeat
Perlakuan: Dua denyut berurutan
Parameter: 1 → 1.06 → 1, siklus 1.4 detik
Cocok untuk: Kehidupan, urgensi

### H-17 Kursor melayang
Perlakuan: Kursor atau titik fokus bergerak halus mengikuti teks
Parameter: Easing in-out
Cocok untuk: Tutorial, petunjuk

### H-18 Ripple idle
Perlakuan: Tepi cairan bergelombang pelan
Parameter: ±3 px, siklus 4 detik
Cocok untuk: Cairan, tinta

## Living motion rules (verbatim)
Aturan gerak hidup:

- Objek utama setiap beat memakai minimal satu gerak hidup, dan tidak ada dua gerak hidup pada properti yang sama.
- Amplitudo kecil (maksimal 3% skala, 10 px, 4°) supaya tidak mengalahkan gerak utama dan tidak mengganggu keterbacaan teks.
- Gerak hidup tidak boleh patah: loop sempurna dan fade masuk dan keluar saat beat berganti.
