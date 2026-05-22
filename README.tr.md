# audit-pdf-generator

> Config-driven 8 sayfalık website audit PDF üreticisi. Dijital ajansların potansiyel müşterilere site yeniden tasarımı satışı için tasarlandı.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**English**: [README.md](README.md)

## Ne yapar

Tek bir JSON config'ten 8 sayfalık A4 PDF audit raporu üretir. Dijital ajanslar tarafından satış öncesi site denetimi olarak kullanılır — potansiyel müşterinin mevcut sitesindeki sorunları görsel olarak gösterir, sonra yeniden tasarım teklifini açar.

Her sayfa sabit yapıdadır:

1. **Kapak** — ajans markası, müşteri adı, sektör, rapor tarihi
2. **Kritik bulgular** — 3 sorun noktası + 1 fırsat başlığı
3. **Site analiz tablosu** — 9 standart (title, meta, h1, iletişim formu, WhatsApp butonu, schema markup vb.) ve durumu (`missing` / `warning` / `ok`)
4. **Google Business Profile** — özet + önerilen aksiyonlar
5. **Rakip karşılaştırma** — 4 sütunlu tablo (markanız vs 2-3 rakip, N boyut)
6. **Aksiyon planı** — 5 numaralı madde, süre tahmini ile
7. **Öneri** — paket pitch + karşılık şartları + süreç takvimi
8. **İletişim** — sonraki adım CTA, ajans iletişim bilgileri

PDF tam Türkçe karakter desteği için DejaVu Sans kullanır, marka renkleri müşteri bazında özelleştirilebilir.

## Neden var

Çoğu ajans audit PDF'lerini Canva veya Google Docs'ta üretiyor — manuel, yavaş, marka dışı. Bu araç audit hazırlığını ~3 saatten ~10 dakikaya indirir:

1. JSON config'i `generate_audit.py` üzerinden geçir
2. Baskıya hazır 8 sayfa PDF al
3. Müşteriye sun

Repo, Türk bir catering müşterisi için tek seferlik bir script olarak başladı, sonra config-driven jeneratöre dönüştürüldü — aynı yapı her dikeye (cafe, restoran, perakende, B2B hizmetler) hizmet edebilir.

## Gereksinimler

- Python ≥ 3.11
- `matplotlib` ≥ 3.7

## Kurulum

```bash
git clone https://github.com/berkaysipahi5-sketch/audit-pdf-generator.git
cd audit-pdf-generator
pip install matplotlib
```

## Kullanım

```bash
python generate_audit.py \
  --input data/example-cafe-input.json \
  --output example-cafe-audit.pdf
```

PowerShell:

```powershell
python generate_audit.py `
  --input data/example-cafe-input.json `
  --output example-cafe-audit.pdf
```

## Müşteri bazlı özelleştirme

1. `data/example-cafe-input.json` dosyasını kopyala (örn. `data/acme-cafe.json`).
2. Tüm müşteri-spesifik değerleri düzenle:
   - `customer.legal_name`, `customer.sector`, `customer.domain`, `customer.report_date`
   - `findings.critical` (tam olarak 3 madde)
   - `site_analysis` (9 satır, `current_status` ∈ `missing` / `warning` / `ok`)
   - `competitors` (4 sütun başlığı, N boyut satırı)
   - `action_plan` (tam olarak 5 madde)
   - `recommendation`, `contact` (ajansının bilgileri)
3. (İsteğe bağlı) Marka renklerini bir `brand` objesi ile override et.
4. `generate_audit.py`'yi yeni dosya yoluyla çalıştır.

## JSON schema (zorunlu alanlar)

```
customer:           {slug, legal_name, sector, domain, report_date}
findings:           {critical[3], opportunity}
site_analysis[]:    {standard, current_status, current_text}
site_analysis_footer
gbp:                {summary, actions[]}
competitors:        {headers[4], rows[].dimension, rows[].values[3], critical_note}
action_plan[5]:     {number, title, duration, details}
recommendation:     {headline, pitch, package_name, package_items[], exchange_label,
                     exchange_text, process}
contact:            {heading, intro, name, title, whatsapp, email, web, cta}

brand (opsiyonel):  {primary, dark, footer_text}
```

Zorunlu alan eksikse script açık bir validasyon hatasıyla JSON path'ini göstererek çıkar.

## Çıktı

Baskıya hazır A4 PDF:

- DejaVu Sans (matplotlib ile gelir, tam Latin Extended + Türkçe karakter desteği)
- Yapılandırılabilir marka renk çifti (varsayılan `#2563EB` primary, `#0D1B2A` dark)
- 20mm marjin, profesyonel boşluk dağılımı
- Durum etiketleri (`✓ Var` / `⚠ Eksik` / `✗ Yok`) `current_status`'tan otomatik renklendirilir

## DAHİL EDİLMEYEN

- Web scraping veya site sorunlarının otomatik tespiti — JSON'u manuel doldurursun (veya ayrı bir araçla)
- Çok dilli PDF şablonu — şu an Türkçe başlıklar section header'larında hardcoded (sütun etiketleri, "Bulgular", "Rakip Karşılaştırması" vb.). İngilizce fork katkısı kabul.
- Veritabanı / CMS — girdi sadece düz JSON

## Lisans

MIT — [LICENSE](LICENSE) dosyasına bakın.

## Teşekkür

Bir Türk dijital ajansının iç lead-magnet pipeline'ından çıkarıldı. Solo founder ve küçük ajansların daha hızlı audit deck üretmesi için açık kaynak olarak yayınlandı.
