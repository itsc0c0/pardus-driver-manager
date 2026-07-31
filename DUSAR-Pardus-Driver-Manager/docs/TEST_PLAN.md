# Test Planı

## Otomatik testler

| Test alanı | Kanıt |
|---|---|
| PCI ayrıştırma | Demo `lspci -Dnnk` verisinden NVIDIA, Broadcom ve Realtek aygıtları ayrıştırılır. |
| Katalog güvenliği | Noktalı virgül gibi komut değiştirebilecek paket adı JSON yüklenirken reddedilir. |
| Öneri mantığı | Nouveau etkin olduğunda “installed”; Secure Boot açık olduğunda DKMS adayları “attention” olur. |
| Ön koşullar | Çekirdek başlığı eksikse DKMS adayı “blocked” olur. |
| İşlem planı | APT yalnız argv dizisi ve `--simulate` ile üretilir. |
| Helper | `--apply` olmadan APT çağrılmadığı bir mock ile kanıtlanır. |

Çalıştırma:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Pardus VM manuel doğrulaması

1. Temiz bir VM snapshot'ı alın; gerçek Wi-Fi sürücü kurulumu için fiziksel cihazı ayrıca belirtin.
2. `--demo` ile GTK ekranının ve Secure Boot uyarısının göründüğünü doğrulayın.
3. `--cli` ile gerçek makinenin taramasını yapın; kayıtları donanım yöneticisi/`lspci` çıktısıyla karşılaştırın.
4. Bir aday için `--plan` çalıştırıp komutun `apt-get --simulate` olduğuna bakın.
5. Secure Boot açık bir cihazda planın MOK/reboot gereksinimini uyarı olarak gösterdiğini kontrol edin.
6. PoC varsayılanı olduğu için gerçek APT işlemi yapılmadığını doğrulayın.

Gerçek kurulum doğrulaması, ancak bakımcı onaylı `installable: true` katalog girdisi ve geri alınabilir snapshot ile ayrı test aşamasına taşınmalıdır.

