# Mevcut Pardus Bileşeniyle İlişki

Pardus'un resmi [pardus-nvidia-installer](https://github.com/pardus/pardus-nvidia-installer) deposu NVIDIA GPU sürücülerine odaklanan, GTK3 tabanlı bir grafiksel kurulum deneyimi sunar. Bu PoC ondan kod veya varlık kopyalamaz.

Bu projenin özgün hedefi:

- NVIDIA dışındaki Broadcom/Realtek gibi donanımlar için ortak bir katalog/eşleştirme katmanı;
- Secure Boot ve DKMS'nin kullanıcıya anlaşılır biçimde görünmesi;
- güvenli APT simülasyonu, işlem geçmişi ve sınırlı kaldırma planı;
- normal kullanıcı GUI'si ile dar ayrıcalıklı helper arasındaki daha net güvenlik sınırı.

## Olası upstream yolu

1. Bu PoC ile katalog şeması ve ön-denetim API'si üzerinde teknik görüş alınır.
2. Her sağlayıcı için sürüm-özel, test edilmiş PCI/USB eşlemesi eklenir.
3. Üretim backend'i için PackageKit veya dar APT helper kararı upstream ile birlikte verilir.
4. Uygun tasarım seçildiğinde `github.com/pardus` üzerinde küçük, incelemeye elverişli PR'lara bölünür.

Bu yol, mevcut aracı “yok saymak” yerine onu genelleştirebilecek ölçülebilir bir geliştirme önerisi sağlar.

