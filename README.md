# Pardus Sürücü Yöneticisi — PoC

Pardus için birleşik bir **Sürücü Yöneticisi** fikrinin çalışan, güvenli kavram kanıtı. PCI kimlikleri üzerinden aygıtları algılar, sürüm kontrollü yerel katalogla eşleştirir, DKMS ve Secure Boot ön koşullarını açıklar ve yalnızca **APT dry-run** işlem planı üretir.

> Bu depo, mevcut [Pardus Nvidia Installer](https://github.com/pardus/pardus-nvidia-installer) kodunu içermez veya onun yerine geçtiğini iddia etmez. NVIDIA odaklı mevcut deneyimi; Broadcom/Realtek görünürlüğü, Secure Boot/DKMS durumu, işlem planı ve kontrollü geri-alma tasarımıyla genişletebilecek ortak bir mimariyi gösterir.

## Neden var?

Pardus'ta NVIDIA için grafiksel bir araç vardır. Ancak çoklu donanım için keşfedilebilir tek bir akış; katalogla eşleme, DKMS/çekirdek başlığı kontrolü, Secure Boot'a bağlı kullanıcı adımı, işlem geçmişi ve kontrollü kaldırma planını birlikte ele alan bir yönetim katmanı geliştirme fırsatı vardır. Bu PoC, yarışmadaki Geliştirme kategorisi için bu boşluğu somut ve test edilebilir biçimde gösterir.

## PoC'nin yaptığı / yapmadığı

Yapar:

- `lspci -Dnnk` ile salt-okunur PCI donanım taraması ve mümkünse sysfs `modalias` okuması;
- NVIDIA, Broadcom Wi-Fi ve Realtek için sürüm kontrollü katalog eşleştirmesi;
- etkin çekirdek sürücüsü, çekirdek başlığı, DKMS, APT ve Secure Boot ön denetimleri;
- hiçbir şey kurmadan `apt-get --simulate` ile kurulma/kaldırma planı;
- GTK3 arayüzü veya JSON/CLI çıktısı;
- dar kapsamlı, `pkexec` için hazırlanmış root-helper taslağı ve birim testleri.

Yapmaz:

- varsayılan olarak paket kurmaz, depo eklemez veya dışarıdan `.run`/PPA indirip çalıştırmaz;
- Secure Boot'u devre dışı bırakmaz ya da MOK fiziksel onayını otomatikleştirmez;
- tüm Realtek aygıtlarının DKMS sürücüsü istediğini varsaymaz;
- evrensel veya otomatik rollback sözü vermez;
- demo verisini fiziksel aygıt testi gibi sunmaz.

Katalogdaki tüm ilk girdiler bilerek `installable: false` durumundadır. Bu, Pardus bakımcıları doğru sürüm–PCI kimliği–paket eşlemesini onaylamadan gerçek sistemde yanlış sürücü kurulmasını önler.

## Hızlı başlangıç

Pardus/Debian üzerinde GTK arayüzünü açmak için:

```bash
sudo apt install python3 python3-gi gir1.2-gtk-3.0 pciutils mokutil
git clone https://github.com/<kullanici-adiniz>/DUSAR-Pardus-Driver-Manager.git
cd DUSAR-Pardus-Driver-Manager
PYTHONPATH=src python3 -m pardus_driver_manager --demo
```

`--demo`, ekran görüntüsü için sabit örnek donanım kullanır; gerçek cihazınız taranmaz. Gerçek makineyi salt-okunur taramak için:

```bash
PYTHONPATH=src python3 -m pardus_driver_manager --cli
```

GTK yoksa uygulama güvenli biçimde metin moduna geçer. JSON çıktısı ve plan örnekleri:

```bash
PYTHONPATH=src python3 -m pardus_driver_manager --demo --json
PYTHONPATH=src python3 -m pardus_driver_manager --demo --plan realtek-firmware-pardus25
```

## Test

Haricî Python paketi gerekmeden, GUI yüklemeden test edilir:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Testler lspci ayrıştırmasını, katalog giriş doğrulamasını, Secure Boot/DKMS akışını, yalnız argv kullanan APT planını ve helper'ın dry-run davranışını kapsar.

## Mimari özeti

```text
GTK3 GUI / CLI (ayrıcalıksız)
        │
        ├── donanım taraması + sysfs modalias (salt-okunur)
        ├── paketlenmiş sürücü kataloğu
        ├── Secure Boot / DKMS ön denetimi
        └── apt-get --simulate işlem planı
                       │
                       └── gelecekte: pkexec ile dar root helper
                           (yalnız katalog kimliği, shell yok, dış depo yok)
```

Gerçek paket uygulama akışı yalnız aşağıdaki şartlar geçtikten sonra etkinleştirilmelidir: paketlenmiş root-owned katalog, kesin aygıt eşlemesi, APT simülasyonu, hazır çekirdek başlığı/DKMS ve Secure Boot için kullanıcı onayı. Ayrıntılar: [mimari](docs/ARCHITECTURE.md) ve [güvenlik](docs/GUVENLIK.md).

## TEKNOFEST teslimi

Forma kullanılacak güncel ve doğrulanabilir metin [docs/TEKNOFEST_GONDERIM_METNI.md](docs/TEKNOFEST_GONDERIM_METNI.md) dosyasındadır. Eski “Pardus'ta hiçbir GUI sürücü aracı yoktur” ifadesi kullanılmamalıdır: resmi NVIDIA aracı mevcut olduğundan, bu projenin özgün kapsamı birleşik/çoklu donanım yönetimidir.

Ekran görüntülerini gerçek Pardus VM veya cihazda üretmek için [demo ve kanıt runbook](docs/DEMO_VE_EKRAN_GORUNTUSU.md) dosyasını izleyin.

## Katkı ve lisans

Katalog veya yetkili işlem katmanı değişiklikleri için [CONTRIBUTING.md](CONTRIBUTING.md) içindeki doğrulama kuralları zorunludur. Bu PoC'nin özgün kodu MIT lisanslıdır; mevcut Pardus projelerinden kod veya varlık kopyalanmamıştır.

