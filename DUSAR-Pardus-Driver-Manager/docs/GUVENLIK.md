# Güvenlik Tasarımı

Bu proje sürücü kurulumunu bir “tek tık” sloganından önce güvenlik sınırı olarak ele alır. PoC'nin varsayılanı hiçbir şeyi değiştirmemektir.

## Tehdit modeli ve karşılıkları

| Risk | Karşılık |
|---|---|
| GUI üzerinden keyfi komut çalıştırma | Paket ismi GUI'den alınmaz; helper yalnız `candidate-id` ve sabit işlem kabul eder. |
| Shell injection | Tüm komutlar `subprocess.run([...], shell=False)` ile argv dizisi olarak çalışır. |
| Yanlış paket veya sürüm | Katalog PCI/sınıf eşlemesi ve Debian paket adı doğrulaması yapar; ilk katalogda gerçek apply kapalıdır. |
| İmzasız / üçüncü taraf kaynak | PPA, vendor `.run`, `curl | sh`, `--allow-unauthenticated` ve otomatik depo ekleme tasarım dışıdır. |
| Secure Boot bypass | Araç Secure Boot'u kapatmaz; MOK kaydı gerekiyorsa kullanıcı onayını ve reboot'u zorunlu adım olarak gösterir. |
| Wi-Fi'nin canlı oturumda kaybolması | Aktif ağ sürücüsü otomatik kaldırılmaz; plan reboot gereksinimini ve çevrimdışı riskini belirtir. |
| Aşırı geniş rollback | `autoremove` kullanılmaz. Kaldırma planı yalnız seçilen katalog paketini içerir. |

## Ayrıcalık sınırı

GTK/CLI katmanı ayrıcalıksızdır. Gelecek üretim sürümünde gerçek kurulum için PolicyKit eylemi `auth_admin` ile `/usr/lib/pardus-driver-manager/pdm-helper` çalıştırır.

Helper'da gerçek `--apply` ancak şunlarla mümkün olur:

1. Çağıran root'tur (normalde `pkexec` üzerinden).
2. Katalog yolu sabit paketlenmiş yol olan `/usr/share/pardus-driver-manager/driver-catalog.json`dur.
3. Aday katalogda uygulanabilir olarak onaylanmıştır.
4. Ön koşulların tümü geçmiştir.

Helper keyfi paket, URL, repo, komut parçası veya dosya yolu kabul etmez. `--catalog` yalnız geliştirme sırasında dry-run göstermek içindir; gerçek apply'da reddedilir.

## Secure Boot gerçekliği

DKMS tabanlı bir modül, Secure Boot açıkken imza/MOK yönetimine ihtiyaç duyabilir. Bu durum iki önemli sınır getirir:

- APT işlem planı başarılı olsa dahi modülün bir sonraki açılışta yükleneceği garanti edilmez.
- MOK Manager'daki onay fiziksel kullanıcı etkileşimi gerektirir; bu adım kodla atlanmamalı veya şifre kaydedilmemelidir.

Bu nedenle PoC, Secure Boot açıkken `ready_for_apply: false` üretir ve kullanıcı adımını görünür yapar.

