# Profil / Preset Opsional — Studio Motion Grafis

Folder ini adalah **lapisan khusus** (opsional) di atas paket umum
`plugins/studio_motion_grafis.py`. Paket umum selalu netral: tanpa logo,
kop, nama kanal, atau aturan instansi apa pun. Preset di sini hanya aktif
**saat dipilih** — tidak pernah menjadi bawaan.

## Cara memilih profil

Saat meminta render (atau lewat parameter tool `studio_motion_grafis`):

- `profil: "dikdaya_probolinggo"` — nama polos; dicari di folder ini sebagai
  `dikdaya_probolinggo.json`, lalu `dikdaya_probolinggo.contoh.json`.
- `profil: "<path/file.json>"` — path absolut, atau relatif folder tugas.
- Inline: tulis objek `"profil": { ... }` di `remotion_manifest.json` folder tugas.

File `*.contoh.json` adalah templat siap pilih. Untuk mengubahnya tanpa
menimpa templat, salin menjadi `<nama>.json` lalu sunting salinannya.

## Kunci yang dipahami plugin

| Kunci | Fungsi |
|---|---|
| `nama`, `instansi`, `kanal`, `kategori`, `lokasi` | Identitas teks (kosong = netral) |
| `tema_warna` | Tema visual komposisi Remotion (bawaan `dark_studio` — gelap bergradasi navy + aksen amber/biru ala "Anti Bulliying .mp4"; alternatif `emerald_bounce`, `studio_motion`, `sage_cream`, `royal_lavender`) |
| `logo_atas`, `logo_bawah`, `logo_penutup` | Path aset logo, relatif terhadap folder file profil atau absolut (mis. ke `00_Aset_Umum\00_Aset_UmumLogo` di folder induk konten). **Opsional** — file yang tidak ada dilewati dengan catatan, render tidak gagal |
| `sfx` | Dict nama→path mikro-SFX opsional (whoosh/pop, dll.) |
| `penutup_baris`, `monogram` | Teks kartu penutup |
| `gaya_narasi` | Satu kalimat arahan gaya baca TTS (mis. pembawa berita resmi). Tanpa ini, arahan netral |
| `remotion_project_path` | Folder proyek Remotion khusus profil ini (opsional; hierarki lengkap lihat plugin) |
| `komposisi` | `{ "reels": "<id>", "feed": "<id>" }` id komposisi Remotion |
| `tata_letak` | Opsi tata letak yang diteruskan apa adanya ke `berita.json` untuk dibaca komposisi Remotion (zona aman 4:5 di kanvas 9:16, `object_fit: contain`, kartu statistik bawah foto, subtitle EYD V zona bawah, sembunyikan teks kanal/tanggal/penanda step) |

## Aturan keselamatan

- Aset logo/SFX **tidak pernah** dibundel atau disalin paksa oleh setup —
  hanya disalin ke `public/` proyek Remotion saat profilnya dipilih dan
  filenya benar-benar ada.
- Profil rusak/tidak terbaca → dicatat, render lanjut dengan profil netral.
- Aturan gerak & tata letak mengacu pada `references/studio-motion-grafis/`.