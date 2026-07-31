# Katalog Kapsamı

Bu tablo “desteklenen ve tek tıkla kurulabilen donanım” listesi değildir. İlk sürümdeki tüm girişler, gerçek sistem değişikliğini kapatan **görünür adaylar**dır. Her biri için sürüme özel doğrulama ve bakımcı onayı gerekir.

| Aday | Algılama kapsamı | Paket adayı | Tip | Secure Boot / DKMS | Apply |
|---|---|---|---|---|---|
| NVIDIA proprietary | PCI üretici `10de`, görüntü/3D sınıfı | `nvidia-driver-full` | Tescilli | MOK veya imzalı paket gerekebilir | Kapalı |
| Nouveau | PCI üretici `10de`, görüntü/3D sınıfı | Yok | Açık kaynak / çekirdek içi | Yok | Kapalı |
| Broadcom wl | PCI üretici `14e4`, Wi-Fi sınıfı | `broadcom-sta-dkms` | DKMS | Başlık + DKMS + MOK gerekebilir | Kapalı |
| Realtek firmware | PCI üretici `10ec`, Ethernet/Wi-Fi sınıfı | `firmware-realtek` | Firmware | DKMS genellenmez | Kapalı |

## Neden her giriş kapalı?

Bir üretici kimliği çok sayıda farklı aygıtı kapsar. Örneğin her Broadcom kablosuz yonga aynı `wl` sürücüsüyle, her Realtek aygıtı da aynı firmware paketiyle doğru çalışmayabilir. Yanlış eşleşme, özellikle tek ağ bağlantısı Wi-Fi olan bir cihazda iyileştirmeden daha kötü sonuç yaratabilir.

Bir girdiyi açmak için `CONTRIBUTING.md` içindeki kanıt kapısı ve hedef Pardus sürümünde resmi paket doğrulaması gerekir.

