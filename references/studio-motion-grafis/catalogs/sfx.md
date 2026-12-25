# SFX catalog (skill-added, v1.4 - generated)

Generated from `scripts/sfx/recipes.mjs` (147 recipes). Do not hand-edit: change the registry and regenerate with `node <skill-dir>/scripts/sfx/render-stem.mjs --catalog > <skill-dir>/catalogs/sfx.md`. IDs are stable.
Use at the storyboard/cue-sheet stage: read the selection index, look up each beat's chosen catalog entries in the trigger map, then Grep the entries you use (`Grep pattern="^### S-017 " -A 6`). Cue sheets reference these IDs (`plan/cue-sheet.json`, see `references/audio-sfx.md`).
Each sound is synthesised in code (no samples, no downloads). Variants: the renderer cycles 6 pitch steps within +-2 semitones per repeated ID and re-seeds the noise, so repeated cues never sound identical. `lead`/`anchor` are explained in `references/audio-sfx.md`.

## Selection index (ID name - pakai untuk)
#### Teks
S-001 Tick huruf - Huruf muncul berurutan, cascade, rain
S-002 Ketikan keyboard lembut - Typewriter halus, teleprompter
S-003 Ketikan mekanik - Typewriter tegas, mesin ketik
S-004 Slam kata (thud tipis) - Kata masuk menghantam dan mengunci
S-005 Chirp digital - Scramble / decode karakter acak
S-006 Roll odometer - Digit atau kata menggulung vertikal
S-007 Swish sorotan - Chip cyan menyapu di belakang kata
S-008 Pop kata - Kata pop sinkron dengan ucapan
S-009 Cascade tick naik - Rangkaian tick naik nada untuk cascade huruf
S-010 Flap board - Papan flap memutar karakter
S-011 Neon flicker - Teks neon berkedip lalu stabil
S-012 Coretan marker - Underline dan lingkaran digambar tangan
S-013 Stiker tempel - Kata distempel sebagai stiker
S-014 Coret kata - Kata lama dicoret lalu diganti
S-015 Zoom punch - Kata membesar mendadak di penekanan
#### Transisi
S-016 Whoosh pendek - Pergantian beat cepat
S-017 Whoosh panjang - Perpindahan jauh, gerak inersia
S-018 Whoosh geser kiri ke kanan - Push, objek bergerak kiri ke kanan
S-019 Whoosh geser kanan ke kiri - Push, objek bergerak kanan ke kiri
S-020 Swoosh konvergen - Elemen berkumpul ke satu titik
S-021 Swoosh divergen - Elemen menyebar keluar
S-022 Riser pendek - Antisipasi 0.5 detik sebelum hit/reveal
S-023 Riser panjang - Antisipasi 1.2 detik sebelum flash/pengungkapan
S-024 Reverse swell - Napas tarik sebelum elemen mendarat
S-025 Boom type-through - Kata raksasa membesar menembus beat
S-026 Page flip - Halaman dikupas atau dibalik
S-027 Elevator naik - Beat lama naik, beat baru naik dari bawah
S-028 Elevator turun - Gerak turun atau jatuh antar beat
S-029 Whip pan cepat - Geser sangat cepat dengan blur
S-030 Putar 3D - Cube, pintu, flip: objek berputar di ruang
S-031 Zoom menembus - Maju menembus lubang, lensa, portal
#### UI
S-032 Klik - Tombol ditekan, pilihan dipilih
S-033 Toggle on - Saklar menyala
S-034 Toggle off - Saklar mati
S-035 Pop - Elemen kecil muncul
S-036 Ripple tap - Riak halus setelah tap
S-037 Notifikasi - Notifikasi masuk
S-038 Blip loading - Indikator loading kecil
S-039 Percikan like - Like, bintang, kilau kecil
S-040 Snap magnet - Objek menempel / terkunci
S-041 Tap lembut - Sentuhan ringan, kartu disentuh
S-042 Hover tick - Kursor melintas elemen
S-043 Swipe ringan - Geser kartu atau panel kecil
S-044 Tombol ditekan - Tombol mengecil saat ditekan
#### Data
S-045 Bar tumbuh - Bar grafik naik, nada naik
S-046 Sapuan garis - Garis grafik digambar (draw-on)
S-047 Tick hitung cepat - Angka berlari cepat lalu melambat
S-048 Isi donut - Busur donut atau gauge terisi
S-049 Ping data - Titik data muncul
S-050 Data tiga nada - Tiga titik data berurutan
S-051 Pulse readout - Angka HUD berdenyut
S-052 Meter segmen - Segmen meter terisi satu per satu
S-053 Sinyal terkunci - Nilai terkunci pada target
#### Dampak
S-054 Hit - Pukulan sedang, momen penting
S-055 Impact + sub - Hit besar dengan sub rendah
S-056 Low thump - Denyut rendah, tekanan
S-057 Thud stempel - Objek mendarat seperti stempel
S-058 Rattle shake - Getaran, objek terguncang
S-059 Boom besar - Ledakan, flash, benturan besar
S-060 Impact kick - Hit rendah pendek untuk kamera
S-061 Slam berat - Benda berat menghantam dengan ekor
S-062 Punch tipis - Pukulan tipis dan cepat
S-063 Crack impact - Benturan dengan retakan
S-064 Stamp bounce - Stempel mendarat lalu memantul sekali
S-065 Vignette thump - Tepi layar menggelap berdenyut
#### Cairan
S-066 Air bergerak - Gerakan air lembut
S-067 Menuang - Cairan dituang
S-068 Gelembung - Gelembung naik
S-069 Splash tipis - Percikan air singkat
S-070 Tetes - Satu tetes jatuh
S-071 Banjir cairan naik - Cairan flash naik dari bawah
S-072 Bubble pop - Gelembung pecah
S-073 Ombak swell - Gelombang cairan naik turun
#### Material
S-074 Kertas gesek - Kertas atau kartu bergeser
S-075 Kain swish - Kain atau tirai bergerak
S-076 Gesekan - Gesekan permukaan
S-077 Taktil tap - Ketukan taktil pada material
S-078 Kartu geser - Kartu meluncur di permukaan
S-079 Kartu snap - Kartu mendarat dengan klak
S-080 Rustle halus - Bahan renyah bergesek halus
S-081 Plastik klik - Klik plastik keras
#### Logam dan kristal
S-082 Resonansi logam - Benda logam bergema
S-083 Denting kristal - Kristal atau kaca berdenting
S-084 Bell chime - Lonceng kecil
S-085 Ding logam - Ding tinggi, penanda
S-086 Singing bowl swell - Mangkuk bernyanyi, suasana tenang
S-087 Metal scrape - Gesekan logam
S-088 Sparkle kristal - Serpihan kristal berkilau
#### Teknologi
S-089 Glitch kecil - Gangguan sinyal singkat
S-090 Blip digital - Bunyi digital pendek
S-091 Tekstur sintetis - Lapisan sintetis halus
S-092 Data burst - Semburan data cepat
S-093 Scan beep - Pemindai menyapu
S-094 Boot arpeggio - Sistem menyala berurutan
S-095 Error buzz - Nada error halus
S-096 Static burst - Derau statis singkat
S-097 Digital stutter - Suara tersendat digital
#### Mekanik
S-098 Roda gigi - Roda gigi berputar bertahap
S-099 Ratchet - Klik bertahap, tuas, jam
S-100 Klik tuas - Tuas ditarik
S-101 Boing pegas - Pegas memantul
S-102 Klak latch - Kait terkunci dua langkah
S-103 Servo pendek - Motor kecil bergerak
S-104 Piston hiss - Desis piston atau uap
S-105 Gembok klik - Gembok terbuka atau terkunci
#### Kaca dan pecah
S-106 Retak kaca - Retakan menjalar
S-107 Kepingan berdenting - Pecahan jatuh dan berdenting
S-108 Pecah mosaik - Banyak kepingan pecah serentak
S-109 Glass tap - Ketukan pada kaca
S-110 Shard slide - Pecahan meluncur
#### Gravitasi
S-111 Thud jatuh - Benda jatuh ke dasar
S-112 Pantulan bola - Memantul tiga kali makin pelan
S-113 Klak tumpukan - Benda menumpuk
S-114 Tumpuk berat - Tumpukan berat mendarat
S-115 Drop pitch - Benda jatuh melewati layar
#### Karakter pixel
S-116 Langkah pixel - Karakter pixel melangkah
S-117 Pop muncul pixel - Karakter atau objek pixel muncul
S-118 Ketikan kecil - Ketik pixel kecil
S-119 Sorak tipis - Sorak kemenangan kecil
S-120 Jump pixel - Lompatan pixel naik
S-121 Coin ping - Koin, poin, pengumpulan
#### Kertas dan tinta
S-122 Sobek - Kertas disobek
S-123 Lipat - Kertas dilipat
S-124 Gulung - Perkamen digulung
S-125 Tetes tinta - Tinta menetes dan menyebar
S-126 Splash cat - Cat memercik
S-127 Stempel kertas - Stempel ke kertas
#### Status
S-128 Chime berhasil - Berhasil, selesai, lencana centang
S-129 Ping - Penanda singkat
S-130 Nada error halus - Gagal tanpa menyakitkan telinga
S-131 Unlock - Kunci terbuka, fitur terbuka
S-132 Achievement - Pencapaian, hasil akhir bagus
S-133 Centang - Lencana centang muncul
#### Kamera
S-139 Whoosh dolly lembut - Dolly-in/out lembut
S-140 Orbit sweep - Kamera mengorbit objek
S-141 Crane rise - Kamera naik atau turun
S-142 Whip kamera - Kamera menyabet cepat
S-143 Reframe punch - Reframe mendadak
S-144 Rack focus tone - Fokus berpindah, nada lembut
#### Gerak hidup
S-145 Float tick - Denyut sangat halus untuk float/bob
S-146 Heartbeat - Detak lub-dub halus
S-147 Pulse ring ping - Cincin berdenyut
S-148 Shimmer tipis - Kilau menyapu pelan
S-149 Blink lembut - Kedip lembut
S-150 Scroll tick - Loop scroll berdetak
S-151 Orbit tick - Titik kecil mengorbit
S-152 Ripple idle plop - Riak idle

## Trigger map (catalog entry -> SFX candidates)
B-03 Hujan data -> S-092 Data burst
B-07 Blueprint garis ukur -> S-046 Sapuan garis
B-10 Scanline + film grain -> S-095 Error buzz
B-14 Dot grid kertas -> S-074 Kertas gesek
B-15 Metaball cair -> S-066 Air bergerak; S-068 Gelembung; S-072 Bubble pop
B-19 Riak air -> S-036 Ripple tap
B-20 Kabut cahaya -> S-086 Singing bowl swell
B-24 Plasma gelombang -> S-091 Tekstur sintetis
B-28 Jaringan node -> S-049 Ping data
B-30 Kertas sobek berlapis -> S-074 Kertas gesek; S-080 Rustle halus; S-122 Sobek
B-31 Kaca embun -> S-109 Glass tap
B-32 Hologram scanline -> S-091 Tekstur sintetis
B-33 Arus data horizontal -> S-038 Blip loading; S-092 Data burst
B-34 Sirkuit menyala -> S-090 Blip digital
B-36 Gigi raksasa berputar -> S-098 Roda gigi
B-44 Lautan titik bergelombang -> S-073 Ombak swell
B-45 Prisma cahaya -> S-083 Denting kristal
B-46 Kabut volumetrik berlapis -> S-086 Singing bowl swell
B-54 Lipatan origami raksasa -> S-123 Lipat
B-55 Sapuan radar -> S-093 Scan beep
B-57 Papan LED titik -> S-117 Pop muncul pixel
E-02 Chromatic split -> S-089 Glitch kecil; S-095 Error buzz; S-097 Digital stutter; S-130 Nada error halus
E-03 Light leak -> S-148 Shimmer tipis
E-04 Lens flare cyan -> S-088 Sparkle kristal; S-131 Unlock
E-08 Glow pulse -> S-147 Pulse ring ping
E-09 Ripple distort -> S-069 Splash tipis
E-10 Particle burst -> S-039 Percikan like
E-13 Vignette pulse -> S-056 Low thump; S-065 Vignette thump
E-14 Micro shake -> S-058 Rattle shake
E-17 Scanline roll -> S-096 Static burst
E-18 VHS tracking -> S-089 Glitch kecil; S-096 Static burst
E-22 Pixel confetti -> S-132 Achievement
E-23 Sparkle bintang -> S-039 Percikan like; S-088 Sparkle kristal
E-26 Paper grain -> S-080 Rustle halus
E-32 Glass refraction -> S-083 Denting kristal; S-106 Retak kaca
E-35 Ink bleed -> S-070 Tetes; S-125 Tetes tinta; S-126 Splash cat
F-01 Banjir cairan -> S-023 Riser panjang; S-059 Boom besar; S-068 Gelembung; S-071 Banjir cairan naik; S-073 Ombak swell
F-02 Ledakan radial -> S-022 Riser pendek; S-023 Riser panjang; S-055 Impact + sub; S-059 Boom besar
F-03 Layar pecah -> S-023 Riser panjang; S-055 Impact + sub; S-059 Boom besar; S-063 Crack impact; S-106 Retak kaca; S-107 Kepingan berdenting; S-108 Pecah mosaik
F-04 Tirai bilah -> S-023 Riser panjang; S-105 Gembok klik; S-131 Unlock
H-01 Float (bob) -> S-145 Float tick
H-04 Orbit kecil -> S-151 Orbit tick
H-05 Tilt-follow -> S-042 Hover tick
H-06 Shimmer sweep -> S-148 Shimmer tipis
H-07 Pulse ring -> S-051 Pulse readout; S-147 Pulse ring ping
H-09 Float mengambang jauh-dekat -> S-145 Float tick
H-11 Blink lembut -> S-149 Blink lembut
H-13 Scroll loop -> S-150 Scroll tick
H-16 Heartbeat -> S-056 Low thump; S-146 Heartbeat
H-17 Kursor melayang -> S-032 Klik; S-041 Tap lembut; S-042 Hover tick
H-18 Ripple idle -> S-036 Ripple tap; S-152 Ripple idle plop
K-04 Pan horizontal -> S-018 Whoosh geser kiri ke kanan; S-019 Whoosh geser kanan ke kiri
K-08 Dolly-in ke objek -> S-139 Whoosh dolly lembut
K-09 Orbit (arc) -> S-140 Orbit sweep
K-10 Rack focus -> S-144 Rack focus tone
K-12 Dolly zoom -> S-139 Whoosh dolly lembut
K-14 Crane naik atau turun -> S-027 Elevator naik; S-028 Elevator turun; S-141 Crane rise
K-15 Whip kamera -> S-029 Whip pan cepat; S-142 Whip kamera
K-16 Impact kick -> S-060 Impact kick; S-143 Reframe punch
K-17 Reframe punch -> S-015 Zoom punch; S-062 Punch tipis; S-143 Reframe punch
M-01 Spring -> S-035 Pop
M-02 Mekanik (ratchet) -> S-098 Roda gigi; S-099 Ratchet; S-102 Klak latch
M-03 Gravitasi -> S-054 Hit; S-061 Slam berat; S-111 Thud jatuh; S-112 Pantulan bola; S-114 Tumpuk berat; S-115 Drop pitch
M-05 Elastis -> S-101 Boing pegas
M-06 Inersia -> S-078 Kartu geser
M-07 Magnet -> S-040 Snap magnet
M-08 Cairan/kental -> S-066 Air bergerak; S-067 Menuang
M-11 Orbit (melingkar) -> S-151 Orbit tick
M-12 Gulir kontinu -> S-150 Scroll tick
O-01 Fisik dan mekanik -> S-082 Resonansi logam; S-087 Metal scrape; S-099 Ratchet; S-100 Klik tuas; S-101 Boing pegas; S-102 Klak latch; S-104 Piston hiss; S-105 Gembok klik
O-02 Karakter dan ilustrasi -> S-116 Langkah pixel; S-117 Pop muncul pixel; S-118 Ketikan kecil; S-119 Sorak tipis; S-120 Jump pixel
O-03 Diagram dan seni data -> S-045 Bar tumbuh; S-046 Sapuan garis; S-048 Isi donut; S-049 Ping data; S-050 Data tiga nada; S-051 Pulse readout; S-052 Meter segmen; S-053 Sinyal terkunci; S-128 Chime berhasil; S-133 Centang
O-07 UI dan layar -> S-032 Klik; S-033 Toggle on; S-034 Toggle off; S-035 Pop; S-037 Notifikasi; S-038 Blip loading; S-041 Tap lembut; S-044 Tombol ditekan; S-081 Plastik klik; S-129 Ping
O-08 Kode dan terminal -> S-090 Blip digital; S-118 Ketikan kecil
O-10 CTA -> S-057 Thud stempel; S-084 Bell chime; S-085 Ding logam; S-121 Coin ping; S-127 Stempel kertas; S-128 Chime berhasil; S-132 Achievement; S-133 Centang
O-12 Alat dan perkakas -> S-076 Gesekan; S-077 Taktil tap; S-082 Resonansi logam; S-087 Metal scrape; S-103 Servo pendek
O-13 Kendaraan dan mesin -> S-098 Roda gigi; S-103 Servo pendek; S-104 Piston hiss
O-15 Benda sehari-hari -> S-075 Kain swish; S-077 Taktil tap; S-081 Plastik klik
O-16 Retro dan analog -> S-003 Ketikan mekanik; S-010 Flap board; S-085 Ding logam
O-19 Permainan dan olahraga -> S-119 Sorak tipis; S-120 Jump pixel; S-121 Coin ping
O-20 Kertas dan kerajinan -> S-074 Kertas gesek; S-122 Sobek; S-123 Lipat
O-22 Peta dan navigasi -> S-053 Sinyal terkunci
O-23 Makanan dan dapur -> S-067 Menuang
T-02 Cascade huruf -> S-001 Tick huruf; S-009 Cascade tick naik
T-03 Slam kata -> S-004 Slam kata (thud tipis)
T-04 Typewriter -> S-002 Ketikan keyboard lembut; S-003 Ketikan mekanik
T-05 Scramble/decode -> S-005 Chirp digital
T-06 Odometer -> S-006 Roll odometer; S-047 Tick hitung cepat
T-10 Sapuan sorotan -> S-007 Swish sorotan
T-12 Getar penekanan -> S-058 Rattle shake
T-13 Huruf jatuh & memantul -> S-111 Thud jatuh; S-112 Pantulan bola
T-15 Wave per huruf -> S-001 Tick huruf; S-009 Cascade tick naik
T-16 Tinta mengungkap -> S-125 Tetes tinta; S-126 Splash cat
T-18 Glitch decode RGB -> S-005 Chirp digital; S-089 Glitch kecil
T-19 Split-flap board -> S-003 Ketikan mekanik; S-010 Flap board
T-20 Neon flicker -> S-011 Neon flicker
T-21 Stroke draw-on lalu fill -> S-012 Coretan marker; S-046 Sapuan garis
T-24 Spotlight reveal -> S-007 Swish sorotan
T-25 Magnet tarik huruf -> S-024 Reverse swell; S-040 Snap magnet
T-28 Karaoke word highlight -> S-008 Pop kata
T-29 Word pop sinkron -> S-008 Pop kata
T-32 Strike-through lalu ganti -> S-014 Coret kata
T-33 Marker underline -> S-012 Coretan marker
T-35 Shuffle deck -> S-079 Kartu snap
T-36 Counter ticker -> S-006 Roll odometer; S-045 Bar tumbuh; S-047 Tick hitung cepat
T-37 Zoom punch-in -> S-004 Slam kata (thud tipis); S-015 Zoom punch; S-062 Punch tipis
T-39 Rain letters -> S-001 Tick huruf; S-009 Cascade tick naik
T-40 Stiker tempel -> S-013 Stiker tempel; S-057 Thud stempel; S-127 Stempel kertas
T-46 Scan reveal -> S-007 Swish sorotan; S-093 Scan beep
T-49 Teleprompter -> S-002 Ketikan keyboard lembut
X-02 Rantai morph -> S-024 Reverse swell
X-03 Push dengan parallax -> S-016 Whoosh pendek; S-017 Whoosh panjang; S-018 Whoosh geser kiri ke kanan; S-019 Whoosh geser kanan ke kiri
X-04 Sheet rise -> S-043 Swipe ringan; S-078 Kartu geser
X-05 Type-through -> S-025 Boom type-through
X-06 Stamp pop -> S-022 Riser pendek; S-054 Hit; S-057 Thud stempel; S-064 Stamp bounce
X-07 Flip kartu -> S-030 Putar 3D; S-079 Kartu snap
X-08 Assemble -> S-020 Swoosh konvergen
X-11 Pecah & susun -> S-021 Swoosh divergen; S-107 Kepingan berdenting; S-108 Pecah mosaik; S-110 Shard slide
X-12 Zoom-through lubang -> S-025 Boom type-through; S-031 Zoom menembus
X-14 Whip pan blur -> S-016 Whoosh pendek; S-018 Whoosh geser kiri ke kanan; S-019 Whoosh geser kanan ke kiri; S-029 Whip pan cepat; S-142 Whip kamera
X-15 Cube putar 3D -> S-030 Putar 3D
X-16 Page peel -> S-026 Page flip; S-122 Sobek
X-17 Glitch slice cut -> S-063 Crack impact; S-097 Digital stutter
X-18 Domino jatuh -> S-028 Elevator turun; S-113 Klak tumpukan; S-115 Drop pitch
X-19 Pixel dissolve -> S-108 Pecah mosaik
X-20 Shockwave cut -> S-021 Swoosh divergen; S-022 Riser pendek; S-055 Impact + sub
X-21 Lights on -> S-023 Riser panjang; S-094 Boot arpeggio
X-22 Lipat origami -> S-026 Page flip; S-123 Lipat
X-23 Gulungan -> S-017 Whoosh panjang; S-026 Page flip; S-075 Kain swish; S-124 Gulung
X-24 Elevator vertikal -> S-016 Whoosh pendek; S-027 Elevator naik
X-25 Pintu berayun 3D -> S-030 Putar 3D
X-26 Wireframe terisi -> S-094 Boot arpeggio
X-27 Jatuh & tumpuk -> S-028 Elevator turun; S-061 Slam berat; S-111 Thud jatuh; S-113 Klak tumpukan; S-114 Tumpuk berat
X-28 Tetes tinta -> S-069 Splash tipis; S-070 Tetes; S-125 Tetes tinta
X-30 Rack focus swap -> S-024 Reverse swell; S-144 Rack focus tone
X-31 Orbit swing -> S-140 Orbit sweep
X-32 Pull-back reveal -> S-017 Whoosh panjang
X-33 Match cut bentuk -> S-020 Swoosh konvergen
X-35 Bilah putar 3D -> S-030 Putar 3D
X-36 Kaca bergeser -> S-043 Swipe ringan; S-109 Glass tap
X-37 Tilt whip vertikal -> S-027 Elevator naik; S-029 Whip pan cepat
X-38 Spiral zoom -> S-025 Boom type-through; S-031 Zoom menembus
X-39 Tembus lapisan -> S-031 Zoom menembus
X-40 Huruf jadi portal -> S-020 Swoosh konvergen; S-031 Zoom menembus

## Entries
### S-001 Tick huruf
Keluarga: Teks | Bus: text | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.02 s | Send reverb: 0
Pakai untuk: Huruf muncul berurutan, cascade, rain
Pemicu: T-02 Cascade huruf; T-39 Rain letters; T-15 Wave per huruf
Resep: click {"f":5200,"q":2,"dur":0.02,"tone":3800,"toneG":0.4}

### S-002 Ketikan keyboard lembut
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.04 s | Send reverb: 0
Pakai untuk: Typewriter halus, teleprompter
Pemicu: T-04 Typewriter; T-49 Teleprompter
Resep: click {"f":2600,"q":1.1,"dur":0.035,"tone":900,"toneG":0.5,"knock":260}

### S-003 Ketikan mekanik
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.05 s | Send reverb: 0
Pakai untuk: Typewriter tegas, mesin ketik
Pemicu: T-04 Typewriter; T-19 Split-flap board; O-16 Retro dan analog
Resep: click {"f":3000,"q":1.3,"dur":0.05,"tone":1800,"toneG":0.7,"knock":420,"curve":5}

### S-004 Slam kata (thud tipis)
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -11 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0
Pakai untuk: Kata masuk menghantam dan mengunci
Pemicu: T-03 Slam kata; T-37 Zoom punch-in
Resep: thud {"f0":140,"f1":60,"dur":0.2,"noiseG":0.4,"decay":2.2}

### S-005 Chirp digital
Keluarga: Teks | Bus: text | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0
Pakai untuk: Scramble / decode karakter acak
Pemicu: T-05 Scramble/decode; T-18 Glitch decode RGB
Resep: chirp {"dur":0.5,"lo":600,"span":2400}

### S-006 Roll odometer
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.26 s | Send reverb: 0
Pakai untuk: Digit atau kata menggulung vertikal
Pemicu: T-06 Odometer; T-36 Counter ticker
Resep: ratchet {"count":9,"gap":0.028,"f":2200,"q":1.6,"step":0.06,"tone":1500}

### S-007 Swish sorotan
Keluarga: Teks | Bus: text | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0
Pakai untuk: Chip cyan menyapu di belakang kata
Pemicu: T-10 Sapuan sorotan; T-24 Spotlight reveal; T-46 Scan reveal
Resep: sweep {"dur":0.25,"lo":2500,"hi":6500,"shape":"rise","q":1.6,"aFrac":0.3,"curve":2}

### S-008 Pop kata
Keluarga: Teks | Bus: text | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.07 s | Send reverb: 0
Pakai untuk: Kata pop sinkron dengan ucapan
Pemicu: T-29 Word pop sinkron; T-28 Karaoke word highlight
Resep: blip {"f0":520,"f1":980,"dur":0.07,"curve":0.6,"decay":3}

### S-009 Cascade tick naik
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.31 s | Send reverb: 0
Pakai untuk: Rangkaian tick naik nada untuk cascade huruf
Pemicu: T-02 Cascade huruf; T-39 Rain letters; T-15 Wave per huruf
Resep: ratchet {"count":8,"gap":0.04,"f":3000,"q":1.6,"rise":0.12,"tone":2400,"clickDur":0.03}

### S-010 Flap board
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.38 s | Send reverb: 0
Pakai untuk: Papan flap memutar karakter
Pemicu: T-19 Split-flap board; O-16 Retro dan analog
Resep: ratchet {"count":8,"gap":0.05,"f":1800,"q":1.8,"tone":1200,"clickDur":0.03}

### S-011 Neon flicker
Keluarga: Teks | Bus: text | Layer: body | Level: -16 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0
Pakai untuk: Teks neon berkedip lalu stabil
Pemicu: T-20 Neon flicker
Resep: servo {"dur":0.3,"f0":100,"f1":100,"lp":2500,"pulse":50,"sat":2.5}

### S-012 Coretan marker
Keluarga: Teks | Bus: text | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0
Pakai untuk: Underline dan lingkaran digambar tangan
Pemicu: T-33 Marker underline; T-21 Stroke draw-on lalu fill
Resep: tex {"dur":0.35,"f0":4000,"f1":6500,"mode":"bp","q":1.2,"amRate":28,"amDepth":0.7,"att":0.03}

### S-013 Stiker tempel
Keluarga: Teks | Bus: text | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.12 s | Send reverb: 0
Pakai untuk: Kata distempel sebagai stiker
Pemicu: T-40 Stiker tempel
Resep: thud {"f0":200,"f1":90,"dur":0.12,"noiseG":0.9,"nf":3000}

### S-014 Coret kata
Keluarga: Teks | Bus: text | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0
Pakai untuk: Kata lama dicoret lalu diganti
Pemicu: T-32 Strike-through lalu ganti
Resep: sweep {"dur":0.2,"lo":3000,"hi":5500,"shape":"rise","q":2,"aFrac":0.2,"curve":1.5}

### S-015 Zoom punch
Keluarga: Teks | Bus: text | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.12 s | Send reverb: 0
Pakai untuk: Kata membesar mendadak di penekanan
Pemicu: T-37 Zoom punch-in; K-17 Reframe punch
Resep: thud {"f0":90,"f1":55,"dur":0.12}

### S-016 Whoosh pendek
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.1
Pakai untuk: Pergantian beat cepat
Pemicu: X-03 Push dengan parallax; X-24 Elevator vertikal; X-14 Whip pan blur
Resep: sweep {"dur":0.3,"lo":400,"hi":3600,"shape":"arc","aFrac":0.5}

### S-017 Whoosh panjang
Keluarga: Transisi | Bus: transition | Layer: body+tail | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.60 s | Send reverb: 0.1
Pakai untuk: Perpindahan jauh, gerak inersia
Pemicu: X-03 Push dengan parallax; X-23 Gulungan; X-32 Pull-back reveal
Resep: sweep {"dur":0.6,"lo":300,"hi":3000,"shape":"arc","q":1.2,"aFrac":0.55}

### S-018 Whoosh geser kiri ke kanan
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0.1
Pakai untuk: Push, objek bergerak kiri ke kanan
Pemicu: X-03 Push dengan parallax; X-14 Whip pan blur; K-04 Pan horizontal
Resep: sweep {"dur":0.4,"lo":400,"hi":3400,"shape":"arc","aFrac":0.5,"pan":[-0.6,0.6]}

### S-019 Whoosh geser kanan ke kiri
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0.1
Pakai untuk: Push, objek bergerak kanan ke kiri
Pemicu: X-03 Push dengan parallax; X-14 Whip pan blur; K-04 Pan horizontal
Resep: sweep {"dur":0.4,"lo":400,"hi":3400,"shape":"arc","aFrac":0.5,"pan":[0.6,-0.6]}

### S-020 Swoosh konvergen
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.1
Pakai untuk: Elemen berkumpul ke satu titik
Pemicu: X-08 Assemble; X-33 Match cut bentuk; X-40 Huruf jadi portal
Resep: sweep {"dur":0.35,"lo":800,"hi":5000,"shape":"fall","q":1.5,"aFrac":0.3,"curve":2}

### S-021 Swoosh divergen
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.1
Pakai untuk: Elemen menyebar keluar
Pemicu: X-20 Shockwave cut; X-11 Pecah & susun
Resep: sweep {"dur":0.35,"lo":800,"hi":5000,"shape":"rise","q":1.5,"aFrac":0.3,"curve":2}

### S-022 Riser pendek
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 0 ms | Anchor: 500 ms | Durasi: 0.50 s | Send reverb: 0.1
Pakai untuk: Antisipasi 0.5 detik sebelum hit/reveal
Pemicu: X-06 Stamp pop; X-20 Shockwave cut; F-02 Ledakan radial
Resep: sweep {"dur":0.5,"lo":200,"hi":3500,"shape":"rise","q":1.1,"aFrac":0.92,"curve":1,"tone":0.3}

### S-023 Riser panjang
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 0 ms | Anchor: 1200 ms | Durasi: 1.20 s | Send reverb: 0.1
Pakai untuk: Antisipasi 1.2 detik sebelum flash/pengungkapan
Pemicu: F-01 Banjir cairan; F-02 Ledakan radial; F-03 Layar pecah; F-04 Tirai bilah; X-21 Lights on
Resep: sweep {"dur":1.2,"lo":160,"hi":4200,"shape":"rise","q":1,"aFrac":0.94,"curve":1,"tone":0.35}

### S-024 Reverse swell
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 0 ms | Anchor: 450 ms | Durasi: 0.45 s | Send reverb: 0.1
Pakai untuk: Napas tarik sebelum elemen mendarat
Pemicu: X-02 Rantai morph; X-30 Rack focus swap; T-25 Magnet tarik huruf
Resep: sweep {"dur":0.45,"lo":200,"hi":2000,"shape":"rise","q":0.9,"mode":"lp","aFrac":0.9,"curve":1}

### S-025 Boom type-through
Keluarga: Transisi | Bus: transition | Layer: transient+body+tail | Level: -8 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.70 s | Send reverb: 0.18
Pakai untuk: Kata raksasa membesar menembus beat
Pemicu: X-05 Type-through; X-12 Zoom-through lubang; X-38 Spiral zoom
Resep: sub {"f0":62,"f1":38,"dur":0.7,"crack":0.3,"tail":0.5}

### S-026 Page flip
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 60 ms | Anchor: 0 ms | Durasi: 0.22 s | Send reverb: 0.1
Pakai untuk: Halaman dikupas atau dibalik
Pemicu: X-16 Page peel; X-22 Lipat origami; X-23 Gulungan
Resep: tex {"dur":0.22,"f0":1800,"f1":4500,"mode":"bp","q":0.9,"amRate":36,"amDepth":0.8,"att":0.01}

### S-027 Elevator naik
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.1
Pakai untuk: Beat lama naik, beat baru naik dari bawah
Pemicu: X-24 Elevator vertikal; X-37 Tilt whip vertikal; K-14 Crane naik atau turun
Resep: sweep {"dur":0.5,"lo":300,"hi":2400,"shape":"rise","q":1,"aFrac":0.7,"tone":0.2}

### S-028 Elevator turun
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.1
Pakai untuk: Gerak turun atau jatuh antar beat
Pemicu: X-27 Jatuh & tumpuk; X-18 Domino jatuh; K-14 Crane naik atau turun
Resep: sweep {"dur":0.5,"lo":300,"hi":2400,"shape":"fall","q":1,"aFrac":0.4,"tone":0.2}

### S-029 Whip pan cepat
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.22 s | Send reverb: 0.1
Pakai untuk: Geser sangat cepat dengan blur
Pemicu: X-14 Whip pan blur; K-15 Whip kamera; X-37 Tilt whip vertikal
Resep: sweep {"dur":0.22,"lo":800,"hi":6500,"shape":"arc","q":1.8,"aFrac":0.45,"pan":[-0.6,0.6]}

### S-030 Putar 3D
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.55 s | Send reverb: 0.1
Pakai untuk: Cube, pintu, flip: objek berputar di ruang
Pemicu: X-15 Cube putar 3D; X-25 Pintu berayun 3D; X-07 Flip kartu; X-35 Bilah putar 3D
Resep: sweep {"dur":0.55,"lo":300,"hi":2400,"shape":"arc","q":1,"aFrac":0.5,"tone":0.35,"pan":[-0.5,0.5]}

### S-031 Zoom menembus
Keluarga: Transisi | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.45 s | Send reverb: 0.1
Pakai untuk: Maju menembus lubang, lensa, portal
Pemicu: X-12 Zoom-through lubang; X-38 Spiral zoom; X-39 Tembus lapisan; X-40 Huruf jadi portal
Resep: sweep {"dur":0.45,"lo":150,"hi":4500,"shape":"rise","q":0.9,"aFrac":0.75,"tone":0.4}

### S-032 Klik
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.04 s | Send reverb: 0.06
Pakai untuk: Tombol ditekan, pilihan dipilih
Pemicu: O-07 UI dan layar; H-17 Kursor melayang
Resep: click {"f":3500,"q":1.2,"dur":0.04,"tone":2200}

### S-033 Toggle on
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.08 s | Send reverb: 0.06
Pakai untuk: Saklar menyala
Pemicu: O-07 UI dan layar
Resep: blip {"f0":600,"f1":900,"dur":0.08,"curve":0.8,"decay":2}

### S-034 Toggle off
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.08 s | Send reverb: 0.06
Pakai untuk: Saklar mati
Pemicu: O-07 UI dan layar
Resep: blip {"f0":900,"f1":560,"dur":0.08,"curve":0.8,"decay":2}

### S-035 Pop
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.07 s | Send reverb: 0.06
Pakai untuk: Elemen kecil muncul
Pemicu: O-07 UI dan layar; M-01 Spring
Resep: blip {"f0":520,"f1":980,"dur":0.07,"curve":0.6,"decay":3}

### S-036 Ripple tap
Keluarga: UI | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0.06
Pakai untuk: Riak halus setelah tap
Pemicu: H-18 Ripple idle; B-19 Riak air
Resep: bell {"f":1180,"dur":0.4,"kind":"pure","decay":0.7}

### S-037 Notifikasi
Keluarga: UI | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.44 s | Send reverb: 0.06
Pakai untuk: Notifikasi masuk
Pemicu: O-07 UI dan layar
Resep: arp {"notes":[988,1319],"step":0.09,"noteDur":0.35,"kind":"pure"}

### S-038 Blip loading
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.06 s | Send reverb: 0.06
Pakai untuk: Indikator loading kecil
Pemicu: O-07 UI dan layar; B-33 Arus data horizontal
Resep: blip {"f0":1150,"f1":1500,"dur":0.06}

### S-039 Percikan like
Keluarga: UI | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.34 s | Send reverb: 0.06
Pakai untuk: Like, bintang, kilau kecil
Pemicu: E-23 Sparkle bintang; E-10 Particle burst
Resep: sparkle {"count":7,"spread":0.25,"f":3000,"fSpan":3000}

### S-040 Snap magnet
Keluarga: UI | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.12 s | Send reverb: 0.06
Pakai untuk: Objek menempel / terkunci
Pemicu: M-07 Magnet; T-25 Magnet tarik huruf
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-041 Tap lembut
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.05 s | Send reverb: 0.06
Pakai untuk: Sentuhan ringan, kartu disentuh
Pemicu: O-07 UI dan layar; H-17 Kursor melayang
Resep: click {"f":1400,"q":0.9,"dur":0.05,"tone":700,"toneG":0.7,"knock":200}

### S-042 Hover tick
Keluarga: UI | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.01 s | Send reverb: 0.06
Pakai untuk: Kursor melintas elemen
Pemicu: H-17 Kursor melayang; H-05 Tilt-follow
Resep: click {"f":6000,"q":2,"dur":0.012,"tone":4000,"toneG":0.3}

### S-043 Swipe ringan
Keluarga: UI | Bus: ui | Layer: body | Level: -13 dB | Lead: 40 ms | Anchor: 0 ms | Durasi: 0.18 s | Send reverb: 0.06
Pakai untuk: Geser kartu atau panel kecil
Pemicu: X-04 Sheet rise; X-36 Kaca bergeser
Resep: sweep {"dur":0.18,"lo":1500,"hi":4500,"shape":"arc","q":1.2,"aFrac":0.4}

### S-044 Tombol ditekan
Keluarga: UI | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.07 s | Send reverb: 0.06
Pakai untuk: Tombol mengecil saat ditekan
Pemicu: O-07 UI dan layar
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-045 Bar tumbuh
Keluarga: Data | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.32 s | Send reverb: 0.06
Pakai untuk: Bar grafik naik, nada naik
Pemicu: O-03 Diagram dan seni data; T-36 Counter ticker
Resep: blip {"f0":420,"f1":1500,"dur":0.32,"curve":1.2,"decay":1}

### S-046 Sapuan garis
Keluarga: Data | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Garis grafik digambar (draw-on)
Pemicu: O-03 Diagram dan seni data; T-21 Stroke draw-on lalu fill; B-07 Blueprint garis ukur
Resep: tex {"dur":0.3,"f0":1500,"f1":5200,"mode":"bp","q":1.4,"att":0.05}

### S-047 Tick hitung cepat
Keluarga: Data | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Angka berlari cepat lalu melambat
Pemicu: T-36 Counter ticker; T-06 Odometer
Resep: ratchet {"count":12,"gap":0.025,"f":4200,"q":2,"rise":0.03,"tone":3000,"clickDur":0.025}

### S-048 Isi donut
Keluarga: Data | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.06
Pakai untuk: Busur donut atau gauge terisi
Pemicu: O-03 Diagram dan seni data
Resep: blip {"f0":350,"f1":1000,"dur":0.5,"shape":"tri","curve":1,"decay":1.2,"vib":9}

### S-049 Ping data
Keluarga: Data | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.06
Pakai untuk: Titik data muncul
Pemicu: O-03 Diagram dan seni data; B-28 Jaringan node
Resep: bell {"f":1900,"dur":0.5,"kind":"pure","decay":0.8,"click":0.2}

### S-050 Data tiga nada
Keluarga: Data | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.37 s | Send reverb: 0.06
Pakai untuk: Tiga titik data berurutan
Pemicu: O-03 Diagram dan seni data
Resep: arp {"notes":[1200,1500,1800],"step":0.06,"noteDur":0.25,"kind":"pure"}

### S-051 Pulse readout
Keluarga: Data | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.05 s | Send reverb: 0.06
Pakai untuk: Angka HUD berdenyut
Pemicu: O-03 Diagram dan seni data; H-07 Pulse ring
Resep: blip {"f0":900,"f1":900,"dur":0.05,"shape":"tri"}

### S-052 Meter segmen
Keluarga: Data | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.39 s | Send reverb: 0.06
Pakai untuk: Segmen meter terisi satu per satu
Pemicu: O-03 Diagram dan seni data
Resep: ratchet {"count":10,"gap":0.04,"f":2800,"q":1.4,"rise":0.05,"tone":2000,"clickDur":0.03}

### S-053 Sinyal terkunci
Keluarga: Data | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.06
Pakai untuk: Nilai terkunci pada target
Pemicu: O-03 Diagram dan seni data; O-22 Peta dan navigasi
Resep: arp {"notes":[880,1320],"step":0.05,"noteDur":0.3,"kind":"pure"}

### S-054 Hit
Keluarga: Dampak | Bus: impact | Layer: transient+body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.14 | Duck: ya (-6 dB bus lain)
Pakai untuk: Pukulan sedang, momen penting
Pemicu: X-06 Stamp pop; M-03 Gravitasi
Resep: sub {"f0":90,"f1":50,"dur":0.3,"crack":0.9,"tail":0.25}

### S-055 Impact + sub
Keluarga: Dampak | Bus: impact | Layer: transient+body+tail | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.65 s | Send reverb: 0.2 | Duck: ya (-6 dB bus lain)
Pakai untuk: Hit besar dengan sub rendah
Pemicu: F-02 Ledakan radial; F-03 Layar pecah; X-20 Shockwave cut
Resep: sub {"f0":70,"f1":38,"dur":0.65,"crack":0.8,"tail":0.35,"sat":1.4}

### S-056 Low thump
Keluarga: Dampak | Bus: impact | Layer: body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.14 | Duck: ya (-6 dB bus lain)
Pakai untuk: Denyut rendah, tekanan
Pemicu: E-13 Vignette pulse; H-16 Heartbeat
Resep: thud {"f0":75,"f1":42,"dur":0.35,"noiseG":0.1,"decay":2.2}

### S-057 Thud stempel
Keluarga: Dampak | Bus: impact | Layer: transient+body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0.14 | Duck: ya (-6 dB bus lain)
Pakai untuk: Objek mendarat seperti stempel
Pemicu: X-06 Stamp pop; T-40 Stiker tempel; O-10 CTA
Resep: thud {"f0":130,"f1":60,"dur":0.2,"noiseG":0.6}

### S-058 Rattle shake
Keluarga: Dampak | Bus: impact | Layer: transient+body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.15 s | Send reverb: 0.14
Pakai untuk: Getaran, objek terguncang
Pemicu: T-12 Getar penekanan; E-14 Micro shake
Resep: ratchet {"count":6,"gap":0.025,"f":1800,"q":1.1,"step":0.05,"tone":900,"clickDur":0.03}

### S-059 Boom besar
Keluarga: Dampak | Bus: impact | Layer: transient+body+tail | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.90 s | Send reverb: 0.22 | Duck: ya (-6 dB bus lain)
Pakai untuk: Ledakan, flash, benturan besar
Pemicu: F-02 Ledakan radial; F-03 Layar pecah; F-01 Banjir cairan
Resep: sub {"f0":62,"f1":34,"dur":0.9,"crack":0.5,"tail":0.5,"sat":1.8}

### S-060 Impact kick
Keluarga: Dampak | Bus: impact | Layer: transient | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.14 s | Send reverb: 0.14 | Duck: ya (-6 dB bus lain)
Pakai untuk: Hit rendah pendek untuk kamera
Pemicu: K-16 Impact kick
Resep: thud {"f0":80,"f1":45,"dur":0.14,"noiseG":0.2}

### S-061 Slam berat
Keluarga: Dampak | Bus: impact | Layer: transient+body+tail | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.80 s | Send reverb: 0.35 | Duck: ya (-6 dB bus lain)
Pakai untuk: Benda berat menghantam dengan ekor
Pemicu: X-27 Jatuh & tumpuk; M-03 Gravitasi
Resep: sub {"f0":55,"f1":32,"dur":0.8,"crack":0.6,"tail":0.5,"sat":2}

### S-062 Punch tipis
Keluarga: Dampak | Bus: impact | Layer: transient | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.06 s | Send reverb: 0.14
Pakai untuk: Pukulan tipis dan cepat
Pemicu: K-17 Reframe punch; T-37 Zoom punch-in
Resep: click {"f":1200,"q":0.8,"dur":0.06,"tone":600,"knock":160}

### S-063 Crack impact
Keluarga: Dampak | Bus: impact | Layer: transient+body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.22 s | Send reverb: 0.14 | Duck: ya (-6 dB bus lain)
Pakai untuk: Benturan dengan retakan
Pemicu: F-03 Layar pecah; X-17 Glitch slice cut
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-064 Stamp bounce
Keluarga: Dampak | Bus: impact | Layer: transient+body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.28 s | Send reverb: 0.14 | Duck: ya (-6 dB bus lain)
Pakai untuk: Stempel mendarat lalu memantul sekali
Pemicu: X-06 Stamp pop
Resep: bounce {"f":110,"count":2,"first":0.14,"ratio":0.7}

### S-065 Vignette thump
Keluarga: Dampak | Bus: impact | Layer: body | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.14
Pakai untuk: Tepi layar menggelap berdenyut
Pemicu: E-13 Vignette pulse
Resep: thud {"f0":55,"f1":40,"dur":0.5,"noiseG":0,"decay":1.8}

### S-066 Air bergerak
Keluarga: Cairan | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.06
Pakai untuk: Gerakan air lembut
Pemicu: B-15 Metaball cair; M-08 Cairan/kental
Resep: tex {"dur":0.5,"f0":600,"f1":1400,"mode":"bp","q":0.8,"amRate":5,"amDepth":0.5,"att":0.1}

### S-067 Menuang
Keluarga: Cairan | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.70 s | Send reverb: 0.06
Pakai untuk: Cairan dituang
Pemicu: O-23 Makanan dan dapur; M-08 Cairan/kental
Resep: pour {}

### S-068 Gelembung
Keluarga: Cairan | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.70 s | Send reverb: 0.06
Pakai untuk: Gelembung naik
Pemicu: B-15 Metaball cair; F-01 Banjir cairan
Resep: bubbles {"count":8,"spread":0.6}

### S-069 Splash tipis
Keluarga: Cairan | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.06
Pakai untuk: Percikan air singkat
Pemicu: E-09 Ripple distort; X-28 Tetes tinta
Resep: splash {}

### S-070 Tetes
Keluarga: Cairan | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.33 s | Send reverb: 0.06
Pakai untuk: Satu tetes jatuh
Pemicu: X-28 Tetes tinta; E-35 Ink bleed
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-071 Banjir cairan naik
Keluarga: Cairan | Bus: transition | Layer: body | Level: -10 dB | Lead: 0 ms | Anchor: 500 ms | Durasi: 0.58 s | Send reverb: 0.1
Pakai untuk: Cairan flash naik dari bawah
Pemicu: F-01 Banjir cairan
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-072 Bubble pop
Keluarga: Cairan | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.04 s | Send reverb: 0.06
Pakai untuk: Gelembung pecah
Pemicu: B-15 Metaball cair
Resep: blip {"f0":600,"f1":1500,"dur":0.04,"curve":0.5,"decay":3}

### S-073 Ombak swell
Keluarga: Cairan | Bus: ui | Layer: body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.80 s | Send reverb: 0.06
Pakai untuk: Gelombang cairan naik turun
Pemicu: B-44 Lautan titik bergelombang; F-01 Banjir cairan
Resep: tex {"dur":0.8,"f0":400,"f1":1200,"mode":"lp","q":0.8,"att":0.35,"curve":1.6}

### S-074 Kertas gesek
Keluarga: Material | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Kertas atau kartu bergeser
Pemicu: B-14 Dot grid kertas; B-30 Kertas sobek berlapis; O-20 Kertas dan kerajinan
Resep: tex {"dur":0.3,"f0":4200,"f1":4200,"mode":"hp","q":0.9,"amRate":28,"amDepth":0.6,"att":0.02}

### S-075 Kain swish
Keluarga: Material | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.06
Pakai untuk: Kain atau tirai bergerak
Pemicu: X-23 Gulungan; O-15 Benda sehari-hari
Resep: tex {"dur":0.35,"f0":1200,"f1":2800,"mode":"bp","q":0.8,"amRate":9,"amDepth":0.3,"att":0.08}

### S-076 Gesekan
Keluarga: Material | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Gesekan permukaan
Pemicu: O-12 Alat dan perkakas
Resep: tex {"dur":0.25,"f0":2200,"f1":2200,"mode":"bp","q":2,"amRate":60,"amDepth":0.6,"att":0.02}

### S-077 Taktil tap
Keluarga: Material | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.05 s | Send reverb: 0.06
Pakai untuk: Ketukan taktil pada material
Pemicu: O-15 Benda sehari-hari; O-12 Alat dan perkakas
Resep: click {"f":1800,"q":1,"dur":0.05,"tone":800,"toneG":0.6,"knock":250}

### S-078 Kartu geser
Keluarga: Material | Bus: ui | Layer: body+transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0.06
Pakai untuk: Kartu meluncur di permukaan
Pemicu: X-04 Sheet rise; M-06 Inersia
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-079 Kartu snap
Keluarga: Material | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.06 s | Send reverb: 0.06
Pakai untuk: Kartu mendarat dengan klak
Pemicu: X-07 Flip kartu; T-35 Shuffle deck
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-080 Rustle halus
Keluarga: Material | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0.06
Pakai untuk: Bahan renyah bergesek halus
Pemicu: E-26 Paper grain; B-30 Kertas sobek berlapis
Resep: tex {"dur":0.4,"f0":5000,"f1":5000,"mode":"hp","q":0.9,"amRate":17,"amDepth":0.7,"att":0.06}

### S-081 Plastik klik
Keluarga: Material | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.03 s | Send reverb: 0.06
Pakai untuk: Klik plastik keras
Pemicu: O-07 UI dan layar; O-15 Benda sehari-hari
Resep: click {"f":4200,"q":2.2,"dur":0.03,"tone":2800,"toneG":0.5}

### S-082 Resonansi logam
Keluarga: Logam dan kristal | Bus: ui | Layer: transient+body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 1.00 s | Send reverb: 0.06
Pakai untuk: Benda logam bergema
Pemicu: O-01 Fisik dan mekanik; O-12 Alat dan perkakas
Resep: bell {"f":440,"dur":1,"kind":"metal","decay":1.2,"click":0.3}

### S-083 Denting kristal
Keluarga: Logam dan kristal | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.90 s | Send reverb: 0.06
Pakai untuk: Kristal atau kaca berdenting
Pemicu: B-45 Prisma cahaya; E-32 Glass refraction
Resep: bell {"f":2200,"dur":0.9,"kind":"glass","decay":1}

### S-084 Bell chime
Keluarga: Logam dan kristal | Bus: ui | Layer: transient+body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 1.20 s | Send reverb: 0.06
Pakai untuk: Lonceng kecil
Pemicu: O-10 CTA
Resep: bell {"f":880,"dur":1.2,"kind":"bell","decay":1}

### S-085 Ding logam
Keluarga: Logam dan kristal | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.90 s | Send reverb: 0.06
Pakai untuk: Ding tinggi, penanda
Pemicu: O-10 CTA; O-16 Retro dan analog
Resep: bell {"f":2100,"dur":0.9,"kind":"metal","decay":0.9}

### S-086 Singing bowl swell
Keluarga: Logam dan kristal | Bus: ui | Layer: body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 1.80 s | Send reverb: 0.06
Pakai untuk: Mangkuk bernyanyi, suasana tenang
Pemicu: B-20 Kabut cahaya; B-46 Kabut volumetrik berlapis
Resep: bell {"f":330,"dur":1.8,"kind":"bowl","decay":1.2,"att":0.02}

### S-087 Metal scrape
Keluarga: Logam dan kristal | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0.06
Pakai untuk: Gesekan logam
Pemicu: O-01 Fisik dan mekanik; O-12 Alat dan perkakas
Resep: tex {"dur":0.4,"f0":3000,"f1":3000,"mode":"bp","q":3,"amRate":40,"amDepth":0.6,"att":0.03}

### S-088 Sparkle kristal
Keluarga: Logam dan kristal | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.49 s | Send reverb: 0.06
Pakai untuk: Serpihan kristal berkilau
Pemicu: E-23 Sparkle bintang; E-04 Lens flare cyan
Resep: sparkle {"count":10,"spread":0.4,"f":4000,"fSpan":4000}

### S-089 Glitch kecil
Keluarga: Teknologi | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.12 s | Send reverb: 0.06
Pakai untuk: Gangguan sinyal singkat
Pemicu: E-02 Chromatic split; E-18 VHS tracking; T-18 Glitch decode RGB
Resep: glitch {"dur":0.12}

### S-090 Blip digital
Keluarga: Teknologi | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.05 s | Send reverb: 0.06
Pakai untuk: Bunyi digital pendek
Pemicu: B-34 Sirkuit menyala; O-08 Kode dan terminal
Resep: blip {"f0":1800,"f1":1800,"dur":0.05,"shape":"square"}

### S-091 Tekstur sintetis
Keluarga: Teknologi | Bus: ui | Layer: body+tail | Level: -17 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 1.00 s | Send reverb: 0.06
Pakai untuk: Lapisan sintetis halus
Pemicu: B-24 Plasma gelombang; B-32 Hologram scanline
Resep: pad {"f":180,"dur":1}

### S-092 Data burst
Keluarga: Teknologi | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Semburan data cepat
Pemicu: B-33 Arus data horizontal; B-03 Hujan data
Resep: glitch {"dur":0.25,"segs":10,"bits":6,"hold":4}

### S-093 Scan beep
Keluarga: Teknologi | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0.06
Pakai untuk: Pemindai menyapu
Pemicu: B-55 Sapuan radar; T-46 Scan reveal
Resep: blip {"f0":900,"f1":2600,"dur":0.2,"shape":"saw","curve":1,"decay":1.5}

### S-094 Boot arpeggio
Keluarga: Teknologi | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.48 s | Send reverb: 0.06
Pakai untuk: Sistem menyala berurutan
Pemicu: X-21 Lights on; X-26 Wireframe terisi
Resep: arp {"notes":[440,554,659,880],"step":0.06,"noteDur":0.3,"kind":"pure"}

### S-095 Error buzz
Keluarga: Teknologi | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Nada error halus
Pemicu: E-02 Chromatic split; B-10 Scanline + film grain
Resep: servo {"dur":0.25,"f0":110,"f1":110,"lp":1200,"pulse":24,"sat":2}

### S-096 Static burst
Keluarga: Teknologi | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0.06
Pakai untuk: Derau statis singkat
Pemicu: E-18 VHS tracking; E-17 Scanline roll
Resep: tex {"dur":0.2,"f0":3000,"f1":3000,"mode":"hp","q":0.8,"amRate":90,"amDepth":0.9,"att":0.005}

### S-097 Digital stutter
Keluarga: Teknologi | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0.06
Pakai untuk: Suara tersendat digital
Pemicu: E-02 Chromatic split; X-17 Glitch slice cut
Resep: glitch {"dur":0.2,"segs":4,"bits":4,"hold":10}

### S-098 Roda gigi
Keluarga: Mekanik | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.06
Pakai untuk: Roda gigi berputar bertahap
Pemicu: B-36 Gigi raksasa berputar; M-02 Mekanik (ratchet); O-13 Kendaraan dan mesin
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-099 Ratchet
Keluarga: Mekanik | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.24 s | Send reverb: 0.06
Pakai untuk: Klik bertahap, tuas, jam
Pemicu: M-02 Mekanik (ratchet); O-01 Fisik dan mekanik
Resep: ratchet {}

### S-100 Klik tuas
Keluarga: Mekanik | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.15 s | Send reverb: 0.06
Pakai untuk: Tuas ditarik
Pemicu: O-01 Fisik dan mekanik
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-101 Boing pegas
Keluarga: Mekanik | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Pegas memantul
Pemicu: M-05 Elastis; O-01 Fisik dan mekanik
Resep: boing {}

### S-102 Klak latch
Keluarga: Mekanik | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.09 s | Send reverb: 0.06
Pakai untuk: Kait terkunci dua langkah
Pemicu: O-01 Fisik dan mekanik; M-02 Mekanik (ratchet)
Resep: latch {}

### S-103 Servo pendek
Keluarga: Mekanik | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.06
Pakai untuk: Motor kecil bergerak
Pemicu: O-13 Kendaraan dan mesin; O-12 Alat dan perkakas
Resep: servo {"dur":0.35}

### S-104 Piston hiss
Keluarga: Mekanik | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Desis piston atau uap
Pemicu: O-13 Kendaraan dan mesin; O-01 Fisik dan mekanik
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-105 Gembok klik
Keluarga: Mekanik | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.33 s | Send reverb: 0.06
Pakai untuk: Gembok terbuka atau terkunci
Pemicu: O-01 Fisik dan mekanik; F-04 Tirai bilah
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-106 Retak kaca
Keluarga: Kaca dan pecah | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Retakan menjalar
Pemicu: F-03 Layar pecah; E-32 Glass refraction
Resep: crackle {}

### S-107 Kepingan berdenting
Keluarga: Kaca dan pecah | Bus: ui | Layer: body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.81 s | Send reverb: 0.06
Pakai untuk: Pecahan jatuh dan berdenting
Pemicu: F-03 Layar pecah; X-11 Pecah & susun
Resep: shatter {"count":18,"spread":0.6,"crack":false}

### S-108 Pecah mosaik
Keluarga: Kaca dan pecah | Bus: ui | Layer: transient+body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.67 s | Send reverb: 0.15
Pakai untuk: Banyak kepingan pecah serentak
Pemicu: X-11 Pecah & susun; X-19 Pixel dissolve; F-03 Layar pecah
Resep: shatter {"count":24,"spread":0.6}

### S-109 Glass tap
Keluarga: Kaca dan pecah | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Ketukan pada kaca
Pemicu: B-31 Kaca embun; X-36 Kaca bergeser
Resep: bell {"f":3000,"dur":0.25,"kind":"glass","decay":0.8,"click":0.3}

### S-110 Shard slide
Keluarga: Kaca dan pecah | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Pecahan meluncur
Pemicu: X-11 Pecah & susun
Resep: tex {"dur":0.3,"f0":3500,"f1":6000,"mode":"bp","q":1.2,"amRate":70,"amDepth":0.6,"att":0.02}

### S-111 Thud jatuh
Keluarga: Gravitasi | Bus: ui | Layer: transient+body | Level: -10 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Benda jatuh ke dasar
Pemicu: M-03 Gravitasi; X-27 Jatuh & tumpuk; T-13 Huruf jatuh & memantul
Resep: thud {"f0":100,"f1":55,"dur":0.25}

### S-112 Pantulan bola
Keluarga: Gravitasi | Bus: ui | Layer: transient+body | Level: -10 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.53 s | Send reverb: 0.06
Pakai untuk: Memantul tiga kali makin pelan
Pemicu: M-03 Gravitasi; T-13 Huruf jatuh & memantul
Resep: bounce {"f":120,"count":3,"first":0.24,"ratio":0.62}

### S-113 Klak tumpukan
Keluarga: Gravitasi | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.10 s | Send reverb: 0.06
Pakai untuk: Benda menumpuk
Pemicu: X-27 Jatuh & tumpuk; X-18 Domino jatuh
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-114 Tumpuk berat
Keluarga: Gravitasi | Bus: ui | Layer: transient+body | Level: -9 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06 | Duck: ya (-6 dB bus lain)
Pakai untuk: Tumpukan berat mendarat
Pemicu: X-27 Jatuh & tumpuk; M-03 Gravitasi
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-115 Drop pitch
Keluarga: Gravitasi | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Benda jatuh melewati layar
Pemicu: M-03 Gravitasi; X-18 Domino jatuh
Resep: blip {"f0":1200,"f1":200,"dur":0.25,"curve":0.8,"decay":1.5}

### S-116 Langkah pixel
Keluarga: Karakter pixel | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.04 s | Send reverb: 0.06
Pakai untuk: Karakter pixel melangkah
Pemicu: O-02 Karakter dan ilustrasi
Resep: blip {"f0":300,"f1":250,"dur":0.04,"shape":"square","decay":3}

### S-117 Pop muncul pixel
Keluarga: Karakter pixel | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.09 s | Send reverb: 0.06
Pakai untuk: Karakter atau objek pixel muncul
Pemicu: O-02 Karakter dan ilustrasi; B-57 Papan LED titik
Resep: blip {"f0":400,"f1":1100,"dur":0.09,"shape":"square","curve":0.6,"decay":2.5}

### S-118 Ketikan kecil
Keluarga: Karakter pixel | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.01 s | Send reverb: 0.06
Pakai untuk: Ketik pixel kecil
Pemicu: O-02 Karakter dan ilustrasi; O-08 Kode dan terminal
Resep: click {"f":4500,"q":2,"dur":0.015,"tone":3000,"toneG":0.3}

### S-119 Sorak tipis
Keluarga: Karakter pixel | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0.06
Pakai untuk: Sorak kemenangan kecil
Pemicu: O-02 Karakter dan ilustrasi; O-19 Permainan dan olahraga
Resep: arp {"notes":[659,784,988,1319],"step":0.05,"noteDur":0.2,"voice":"blip","wave":"square"}

### S-120 Jump pixel
Keluarga: Karakter pixel | Bus: ui | Layer: transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.15 s | Send reverb: 0.06
Pakai untuk: Lompatan pixel naik
Pemicu: O-02 Karakter dan ilustrasi; O-19 Permainan dan olahraga
Resep: blip {"f0":300,"f1":900,"dur":0.15,"shape":"square","curve":0.8,"decay":1.5}

### S-121 Coin ping
Keluarga: Karakter pixel | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Koin, poin, pengumpulan
Pemicu: O-19 Permainan dan olahraga; O-10 CTA
Resep: arp {"notes":[988,1319],"step":0.05,"noteDur":0.25,"voice":"blip","wave":"square"}

### S-122 Sobek
Keluarga: Kertas dan tinta | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.38 s | Send reverb: 0.06
Pakai untuk: Kertas disobek
Pemicu: B-30 Kertas sobek berlapis; X-16 Page peel; O-20 Kertas dan kerajinan
Resep: tex {"dur":0.38,"f0":2500,"f1":5000,"mode":"bp","q":1.1,"amRate":160,"amDepth":0.8,"att":0.02,"curve":1.4}

### S-123 Lipat
Keluarga: Kertas dan tinta | Bus: ui | Layer: body+transient | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.18 s | Send reverb: 0.06
Pakai untuk: Kertas dilipat
Pemicu: X-22 Lipat origami; B-54 Lipatan origami raksasa; O-20 Kertas dan kerajinan
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-124 Gulung
Keluarga: Kertas dan tinta | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.06
Pakai untuk: Perkamen digulung
Pemicu: X-23 Gulungan
Resep: tex {"dur":0.5,"f0":1200,"f1":2400,"mode":"bp","q":0.9,"amRate":22,"amDepth":0.6,"att":0.05}

### S-125 Tetes tinta
Keluarga: Kertas dan tinta | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.30 s | Send reverb: 0.06
Pakai untuk: Tinta menetes dan menyebar
Pemicu: X-28 Tetes tinta; E-35 Ink bleed; T-16 Tinta mengungkap
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-126 Splash cat
Keluarga: Kertas dan tinta | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0.06
Pakai untuk: Cat memercik
Pemicu: E-35 Ink bleed; T-16 Tinta mengungkap
Resep: splash {"dur":0.4,"hi":3800}

### S-127 Stempel kertas
Keluarga: Kertas dan tinta | Bus: ui | Layer: transient+body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.14 s | Send reverb: 0.06
Pakai untuk: Stempel ke kertas
Pemicu: T-40 Stiker tempel; O-10 CTA
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-128 Chime berhasil
Keluarga: Status | Bus: ui | Layer: transient+body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.77 s | Send reverb: 0.14
Pakai untuk: Berhasil, selesai, lencana centang
Pemicu: O-10 CTA; O-03 Diagram dan seni data
Resep: arp {"notes":[880,1320],"step":0.07,"noteDur":0.7,"kind":"chime","decay":1}

### S-129 Ping
Keluarga: Status | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.50 s | Send reverb: 0.06
Pakai untuk: Penanda singkat
Pemicu: O-07 UI dan layar
Resep: bell {"f":1760,"dur":0.5,"kind":"pure","decay":0.8}

### S-130 Nada error halus
Keluarga: Status | Bus: ui | Layer: body | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.26 s | Send reverb: 0.06
Pakai untuk: Gagal tanpa menyakitkan telinga
Pemicu: E-02 Chromatic split
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-131 Unlock
Keluarga: Status | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.74 s | Send reverb: 0.06
Pakai untuk: Kunci terbuka, fitur terbuka
Pemicu: F-04 Tirai bilah; E-04 Lens flare cyan
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-132 Achievement
Keluarga: Status | Bus: ui | Layer: transient+body+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.84 s | Send reverb: 0.16
Pakai untuk: Pencapaian, hasil akhir bagus
Pemicu: O-10 CTA; E-22 Pixel confetti
Resep: arp {"notes":[659,784,988,1319,1568],"step":0.06,"noteDur":0.6,"kind":"chime"}

### S-133 Centang
Keluarga: Status | Bus: ui | Layer: transient+tail | Level: -13 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.45 s | Send reverb: 0.06
Pakai untuk: Lencana centang muncul
Pemicu: O-10 CTA; O-03 Diagram dan seni data
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-139 Whoosh dolly lembut
Keluarga: Kamera | Bus: transition | Layer: body | Level: -12 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.80 s | Send reverb: 0.1
Pakai untuk: Dolly-in/out lembut
Pemicu: K-08 Dolly-in ke objek; K-12 Dolly zoom
Resep: sweep {"dur":0.8,"lo":200,"hi":1400,"shape":"arc","q":0.8,"aFrac":0.5,"curve":2}

### S-140 Orbit sweep
Keluarga: Kamera | Bus: transition | Layer: body | Level: -12 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 1.00 s | Send reverb: 0.1
Pakai untuk: Kamera mengorbit objek
Pemicu: K-09 Orbit (arc); X-31 Orbit swing
Resep: sweep {"dur":1,"lo":300,"hi":2000,"shape":"arc","q":1,"aFrac":0.5,"pan":[-0.5,0.5]}

### S-141 Crane rise
Keluarga: Kamera | Bus: transition | Layer: body | Level: -12 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.90 s | Send reverb: 0.1
Pakai untuk: Kamera naik atau turun
Pemicu: K-14 Crane naik atau turun
Resep: sweep {"dur":0.9,"lo":150,"hi":1600,"shape":"rise","q":0.9,"aFrac":0.6,"curve":2}

### S-142 Whip kamera
Keluarga: Kamera | Bus: transition | Layer: body | Level: -10 dB | Lead: 120 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0.1
Pakai untuk: Kamera menyabet cepat
Pemicu: K-15 Whip kamera; X-14 Whip pan blur
Resep: sweep {"dur":0.2,"lo":900,"hi":7000,"shape":"arc","q":1.8,"aFrac":0.45,"pan":[-0.6,0.6]}

### S-143 Reframe punch
Keluarga: Kamera | Bus: impact | Layer: transient | Level: -5 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.10 s | Send reverb: 0.14
Pakai untuk: Reframe mendadak
Pemicu: K-17 Reframe punch; K-16 Impact kick
Resep: komposisi beberapa voice (lihat recipes.mjs)

### S-144 Rack focus tone
Keluarga: Kamera | Bus: ui | Layer: body | Level: -18 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.25 s | Send reverb: 0.06
Pakai untuk: Fokus berpindah, nada lembut
Pemicu: K-10 Rack focus; X-30 Rack focus swap
Resep: blip {"f0":600,"f1":900,"dur":0.25,"curve":1,"decay":1}

### S-145 Float tick
Keluarga: Gerak hidup | Bus: micro | Layer: transient | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.05 s | Send reverb: 0
Pakai untuk: Denyut sangat halus untuk float/bob
Pemicu: H-01 Float (bob); H-09 Float mengambang jauh-dekat
Resep: blip {"f0":700,"f1":640,"dur":0.05,"decay":3}

### S-146 Heartbeat
Keluarga: Gerak hidup | Bus: micro | Layer: body | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.34 s | Send reverb: 0
Pakai untuk: Detak lub-dub halus
Pemicu: H-16 Heartbeat
Resep: heartbeat {}

### S-147 Pulse ring ping
Keluarga: Gerak hidup | Bus: micro | Layer: transient+tail | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.35 s | Send reverb: 0
Pakai untuk: Cincin berdenyut
Pemicu: H-07 Pulse ring; E-08 Glow pulse
Resep: bell {"f":1500,"dur":0.35,"kind":"pure","decay":0.7}

### S-148 Shimmer tipis
Keluarga: Gerak hidup | Bus: micro | Layer: body | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.40 s | Send reverb: 0
Pakai untuk: Kilau menyapu pelan
Pemicu: H-06 Shimmer sweep; E-03 Light leak
Resep: sweep {"dur":0.4,"lo":3500,"hi":7500,"shape":"arc","q":1.5,"aFrac":0.5}

### S-149 Blink lembut
Keluarga: Gerak hidup | Bus: micro | Layer: transient | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.02 s | Send reverb: 0
Pakai untuk: Kedip lembut
Pemicu: H-11 Blink lembut
Resep: click {"f":2200,"q":1,"dur":0.02,"tone":1200,"toneG":0.4}

### S-150 Scroll tick
Keluarga: Gerak hidup | Bus: micro | Layer: transient+body | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.20 s | Send reverb: 0
Pakai untuk: Loop scroll berdetak
Pemicu: H-13 Scroll loop; M-12 Gulir kontinu
Resep: ratchet {"count":4,"gap":0.06,"f":2600,"q":1.4,"tone":1500,"clickDur":0.02}

### S-151 Orbit tick
Keluarga: Gerak hidup | Bus: micro | Layer: transient | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.03 s | Send reverb: 0
Pakai untuk: Titik kecil mengorbit
Pemicu: H-04 Orbit kecil; M-11 Orbit (melingkar)
Resep: blip {"f0":1300,"f1":1300,"dur":0.03,"shape":"tri","decay":3}

### S-152 Ripple idle plop
Keluarga: Gerak hidup | Bus: micro | Layer: transient+tail | Level: -24 dB | Lead: 0 ms | Anchor: 0 ms | Durasi: 0.11 s | Send reverb: 0
Pakai untuk: Riak idle
Pemicu: H-18 Ripple idle
Resep: bubbles {"count":1,"spread":0,"f":800,"fSpan":300}

