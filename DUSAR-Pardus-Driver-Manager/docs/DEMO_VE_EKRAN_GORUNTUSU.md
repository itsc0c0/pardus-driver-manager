# Demo ve Ekran Görüntüsü Runbook'u

Bu runbook, formdaki görsel kanıtları dürüst ve tekrar edilebilir üretmek içindir. Demo sonuçlarını fiziksel donanım sonucu gibi etiketlemeyin.

## 1. Ortamı kayda alın

Pardus VM veya fiziksel cihazda önce sürüm, kernel ve Secure Boot durumunu kaydedin:

```bash
cat /etc/os-release
uname -r
mokutil --sb-state || true
lspci -Dnnk
```

Bu çıktılar raporda kullanılan Pardus sürümünü ve gerçek donanımı açıkça bağlar.

## 2. Genel araç keşfi kanıtı

Bu komut, masaüstü girdilerini **olduğu gibi** gösterir. Önceden beklenen bir çıktı yazmayın.

```bash
ls /usr/share/applications | grep -iE 'driver|surucu|sürücü|donanim|hardware' || true
```

Ekran görüntüsünün altına şunu belirtin:

> Komut, test edilen Pardus kurulumunda keşfedilebilir girdileri gösterir. NVIDIA-özel bir araç görünse bile kanıt, genel çoklu donanım yöneticisinin kapsamı açısından yorumlanır; “Pardus'ta hiç GUI yoktur” iddiası için kullanılmaz.

## 3. PoC'yi çalıştırın

```bash
sudo apt install python3 python3-gi gir1.2-gtk-3.0 pciutils mokutil
git clone https://github.com/<kullanici-adiniz>/DUSAR-Pardus-Driver-Manager.git
cd DUSAR-Pardus-Driver-Manager
PYTHONPATH=src python3 -m pardus_driver_manager --demo
```

`--demo` seçeneği NVIDIA, Broadcom ve Realtek örnekleriyle sabit veri yükler. Arayüzde demo uyarısı görünmelidir. Bu ekran görüntüsü PoC işlevselliğini, fiziksel cihaz uyumluluğu ise ayrıca gerçek cihaz ekranıyla kanıtlar.

Gerçek cihazın salt-okunur taraması:

```bash
PYTHONPATH=src python3 -m pardus_driver_manager --cli
```

## 4. Güvenli işlem planı kanıtı

```bash
PYTHONPATH=src python3 -m pardus_driver_manager --demo --plan realtek-firmware-pardus25
```

Çıktıda `apt-get --simulate` bulunur ve `ready_for_apply: false` görünür. Bu, PoC'nin paket kurmadan doğru önlemi aldığını gösterir.

## Forma eklenecek üç görüntü

1. **Mevcut kurulum taraması:** `ls ... | grep ...` komutunun tam çıktısı ve Pardus sürümü.
2. **PoC GUI:** `--demo` ile açılan arayüz; demo etiketi, birden fazla aygıt ve Secure Boot uyarısı görünür olmalı.
3. **İşlem planı:** `--plan` çıktısı; APT simülasyonu, katalog kapısı ve rollback dry-run görünür olmalı.

İsteğe bağlı dördüncü görüntü: gerçek donanımda `--cli` çıktısı ile `lspci -Dnnk` karşılaştırması.

