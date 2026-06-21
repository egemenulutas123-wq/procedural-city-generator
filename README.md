# 🏙️ Procedural City Generator

Seed tabanlı procedural şehir üretici. Her çalıştırmada farklı bir şehir, aynı seed ile her zaman aynı sonuç.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Pygame](https://img.shields.io/badge/pygame-2.5+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## Özellikler

- **Procedural grid sistemi** — blok tabanlı yol ağı, seed ile tekrarlanabilir
- **Dinamik bina üretimi** — konut, ticari, gökdelen, sanayi tipleri
- **Merkez yoğunluğu** — şehir merkezi otomatik olarak daha yüksek binalar alır
- **Gündüz / Gece modu** — pencere ışıkları rastgele yanar/söner, sokak lambası halesi
- **Kamera sistemi** — WASD/Ok tuşları, zoom, serbest dolaşım
- **Minimap** — sağ alt köşede gerçek zamanlı harita
- **Ekran görüntüsü** — S tuşu ile PNG kaydet

## Kurulum

```bash
git clone https://github.com/coderift/procedural-city-generator
cd procedural-city-generator
pip install -r requirements.txt
python src/city_generator.py
```

## Kullanım

```bash
# Varsayılan (seed=42, gündüz)
python src/city_generator.py

# Farklı seed ve gece modu
python src/city_generator.py --seed 1337 --night

# Büyük şehir
python src/city_generator.py --seed 999 --width 120 --height 90 --cell 10

# Yüksek yoğunluk
python src/city_generator.py --density 0.95
```

### Parametreler

| Parametre | Varsayılan | Açıklama |
|-----------|------------|----------|
| `--seed`  | 42         | Rastgelelik tohumu |
| `--width` | 80         | Grid genişliği (hücre) |
| `--height`| 60         | Grid yüksekliği (hücre) |
| `--cell`  | 12         | Hücre boyutu (piksel) |
| `--night` | False      | Gece modu başlat |
| `--density`| 0.75      | Bina doluluk oranı (0-1) |

## Kontroller

| Tuş | Eylem |
|-----|-------|
| `WASD` / `Ok tuşları` | Kamera hareketi |
| `+` / `-` | Zoom in/out |
| `N` | Gündüz ↔ Gece toggle |
| `R` | Yeni rastgele şehir üret |
| `S` | Ekran görüntüsü kaydet |
| `ESC` | Çıkış |

## Mimari

```
CityGenerator          ← Ana orkestratör
├── CityConfig         ← Seed, boyut, yoğunluk parametreleri
├── GridSystem         ← 2D grid, yol/kaldırım/bina hücreleri
├── BuildingSystem     ← Tip, yükseklik, merkez faktörü
├── LightSystem        ← Sokak lambası pozisyonları
└── CityRenderer       ← Pygame ile piksel çizimi
    └── MiniMap        ← Küçük harita overlay
```

## Geliştirme Fikirleri

- [ ] Nehir / park sistemi
- [ ] Araba/yaya animasyonu
- [ ] Bölge haritası export (JSON)
- [ ] Unreal Engine 5 entegrasyonu (PCG Graph)
- [ ] İzometrik görünüm modu

## Lisans

MIT — Egemen Ulutaş / [@coderift](https://github.com/coderift)
