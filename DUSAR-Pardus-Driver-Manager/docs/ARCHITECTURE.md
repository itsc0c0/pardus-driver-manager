# Mimari

## Amaç ve sınır

PoC, mevcut NVIDIA-odaklı Pardus deneyimini kopyalamaz. Birden fazla aygıt/sürücü sağlayıcısının aynı güvenlik sınırı içinde nasıl birleştirilebileceğini gösterir. Tasarımın ana ilkesi: **bir eşleşme, otomatik kurulum izni değildir**.

```mermaid
flowchart TB
    GUI["GTK3 GUI / CLI (ayrıcalıksız)"]
    PROBE["Salt-okunur probe\nlspci + sysfs modalias + mokutil"]
    CATALOG["Sürüm kontrollü paketlenmiş katalog"]
    ENGINE["Eşleştirme ve ön-denetim motoru"]
    PLAN["apt-get --simulate işlem planı"]
    HELPER["Dar kapsamlı pkexec helper"]
    APT["Pardus imzalı depo / APT"]

    GUI --> PROBE
    GUI --> ENGINE
    PROBE --> ENGINE
    CATALOG --> ENGINE
    ENGINE --> PLAN
    PLAN -. "gelecek: sadece tüm kapılar geçerse" .-> HELPER
    HELPER -. "argv-only" .-> APT
```

## Katmanlar

| Katman | Sorumluluk | Ayrıcalık |
|---|---|---|
| `hardware.py` | `lspci -Dnnk`, sysfs modalias, kernel/Secure Boot/DKMS varlık kontrolü | Normal kullanıcı, salt-okunur |
| `catalog.py` | JSON şeması, PCI kimliği ve paket adının doğrulanması | Normal kullanıcı |
| `recommendations.py` | Eşleşmenin nedenini ve engelleri açıklar | Normal kullanıcı |
| `transactions.py` | Yalnız argv tabanlı `apt-get --simulate` planı üretir | Normal kullanıcı |
| `gui.py` / `cli.py` | Sonucu gösterir; GUI'den gerçek kurulum başlatmaz | Normal kullanıcı |
| `helper.py` | Gelecek üretim katmanı: yalnız katalog kimliğiyle APT uygular | `pkexec` + `auth_admin` |

## Veri akışı

1. Probe, PCI aygıtını `vendor_id:device_id`, sınıf kodu, aktif kernel sürücüsü ve mümkünse modalias ile toplar.
2. Yerel katalog, aynı Pardus sürümü için tanımlanmış bir veya daha fazla adayla eşleştirir.
3. Motor, çekirdek başlığı, DKMS, APT ve Secure Boot durumunu adayın gereksinimleriyle karşılaştırır.
4. Kullanıcıya durum ve gerekçe gösterilir. PoC'de yalnız `apt-get --simulate` planı oluşturulur.
5. Üretim fazında gerçek işlem ancak paketlenmiş katalogdaki `installable: true` girdisi, root helper doğrulaması ve tüm ön koşullar geçtikten sonra başlayabilir.

## Secure Boot durum akışı

```mermaid
flowchart LR
    SB["mokutil --sb-state"] --> OFF{"Secure Boot açık mı?"}
    OFF -- "Hayır" --> PLAN["APT dry-run planı"]
    OFF -- "Evet" --> SIGN["İmzalı modül / MOK gereksinimini göster"]
    SIGN --> ENROLL["MOK kaydını pending/enrolled olarak izle"]
    ENROLL --> REBOOT["Kullanıcı yeniden başlatır"]
    REBOOT --> PHYSICAL["MokManager fiziksel onayı"]
    PHYSICAL --> VERIFY["Modül yüklenmesini doğrula"]
```

MOK onayı bir kullanıcı etkileşimidir. Araç bunu arka planda tamamlandı diye raporlamaz, MOK parolasını loglamaz ve Secure Boot'u kapatmaz.

## Üretim fazı kararları

- Paket işlemi için aynı anda yalnız bir backend kullanılmalıdır. Bu PoC `apt-get` dry-run gösterir; üretimde PackageKit D-Bus + Polkit değerlendirilmelidir.
- Aygıt–paket eşlemesi, **Pardus sürümüne özel** katalogla gelmelidir. Sadece üretici kimliğiyle gerçek kurulum açılmaz.
- `modprobe -R <modalias>`, çekirdek içi sürücü adaylarını açıklamak için kullanılabilir; `modinfo` tek başına modalias çözücü değildir.
- İşlem geçmişi, seçilen paketler ve simülasyon sonucu kaydedilebilir. Evrensel sistem geri alma yerine yalnız seçilen paketin doğrulanmış kaldırma planı sunulur.

