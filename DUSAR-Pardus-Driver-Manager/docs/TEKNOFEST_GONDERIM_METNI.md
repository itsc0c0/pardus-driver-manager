# talep.pardus.org.tr için gönderim metni

Bu depo eklendiği için bildirim, yalnız fikir/öneri değil; **çalışan, güvenli PoC ile desteklenen Geliştirme kategorisi yeni yazılım önerisidir.** Başlığa veya form gövdesine dahili çalışma kodu eklemeyin.

## Form alanları

- Yarışma kategorisi: **Geliştirme**
- Form türü (arayüzde varsa): **Öneri**
- Önem (arayüzde varsa): **Öneri**
- Başlık:

> Pardus için birleşik grafiksel Sürücü Yöneticisi: mevcut NVIDIA deneyimini Broadcom/Realtek, DKMS, Secure Boot ve işlem geçmişiyle genişletme

## Form gövdesi

### Sorun / kullanıcı senaryosu

Pardus'ta NVIDIA GPU sürücüleri için mevcut grafiksel deneyim bulunmasına rağmen, farklı donanım sınıflarını tek bir akışta ele alan keşfedilebilir bir Sürücü Yöneticisi eksiktir. Özellikle Broadcom Wi-Fi, yeni Realtek Ethernet/Wi-Fi/firmware gereksinimleri ve çekirdek-dışı sürücü senaryolarında kullanıcı; doğru paket eşlemesi, çekirdek başlığı/DKMS uygunluğu, Secure Boot etkisi ve yeniden başlatma gereksinimini çoğu zaman terminalden araştırmak zorunda kalır.

1. Kullanıcı NVIDIA, Broadcom veya Realtek tabanlı bir aygıtta sürücü/firmware ihtiyacı yaşar.
2. Mevcut araç NVIDIA odaklı olsa da genel çoklu donanım yönetimi, dağıtıma özel paket eşlemesi ve Secure Boot/DKMS görünürlüğü tek yerde sunulmaz.
3. Kullanıcı yanlış paket veya haricî depo seçerse, özellikle tek bağlantısı Wi-Fi ise kurulum sonrasında ağ erişimini kaybetme riskiyle karşılaşabilir.
4. Secure Boot açık sistemlerde modül imzası/MOK kaydı tamamlanmazsa paket kurulmuş görünse bile sürücü bir sonraki açılışta yüklenmeyebilir.

### Gerçekleşen etki

Teknik olmayan kullanıcı için sürücü problemi, yalnız paket indirme problemi değildir: doğru donanım–paket eşlemesi, çekirdek sürümü, DKMS derlemesi, Secure Boot ve yeniden başlatma adımları birlikte yönetilmelidir. Bu görünür olmadığında kullanıcı terminal ve forum desteğine bağımlı kalır; hatalı işlemlerde ağsız kalma veya Pardus deneyiminden vazgeçme riski artar.

### Önerilen çözüm ve PoC

Bu depo, Pardus için birleşik bir Grafiksel Sürücü Yöneticisinin çalışan PoC'sini sunar:

- PCI kimlikleri ve mevcut kernel sürücüsü üzerinden salt-okunur donanım algılama;
- sürüm kontrollü katalogla NVIDIA, Broadcom ve Realtek adaylarının açıklanabilir eşleştirilmesi;
- açık kaynak/tescilli veya firmware seçeneğini ve nedenini gösterme;
- çekirdek başlığı, DKMS, APT ve Secure Boot ön denetimi;
- varsayılan olarak hiçbir paket kurmadan `apt-get --simulate` işlem ve sınırlı kaldırma planı;
- normal kullanıcı GUI'si ile dar kapsamlı PolicyKit/root-helper tasarımı.

PoC, haricî depo eklemez, paket kurmaz, Secure Boot'u kapatmaz ve MOK kullanıcı onayını otomatikleştirmez. Katalogdaki gerçek apply kapısı, yalnız hedef Pardus sürümünde bakımcı tarafından doğrulanmış PCI/USB–paket eşleşmeleri için açılacak şekilde tasarlanmıştır. Böylece “tek tık” yaklaşımı, yanlış sürücü kurulumuna karşı güvenlik sınırıyla birlikte ele alınır.

### Kaynak kodu ve kanıt

- Public repo: `https://github.com/<kullanici-adiniz>/DUSAR-Pardus-Driver-Manager`
- Sürüm/commit: GitHub'a yükledikten sonra `v0.1.0` etiketi veya commit SHA ekleyin.
- Otomatik test: `PYTHONPATH=src python3 -m unittest discover -s tests -v`
- Görsel kanıt runbook'u: `docs/DEMO_VE_EKRAN_GORUNTUSU.md`

## Yüklemeden önce son kontrol

- [ ] Form başlığında dahili çalışma kodu yok.
- [ ] GitHub reposu public ve README kökte açılıyor.
- [ ] En az bir gerçek Pardus ekran görüntüsünde sürüm/komut görünür.
- [ ] PoC demo görüntüsü “demo” olarak etiketli.
- [ ] `v0.1.0` tag veya commit SHA forma eklenmiş.
- [ ] Eski “Pardus'ta hiç GUI sürücü aracı yoktur” cümlesi kullanılmamış.

