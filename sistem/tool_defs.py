TOOL_DECLARATIONS = [
    {
        "name": "close_assistant",
        "description": (
            "LİZ'i (bu asistanı) tamamen kapatır. YALNIZCA kullanıcı açıkça 'kendini kapat', 'kapan', "
            "'LİZ'i kapat', 'programı kapat' gibi KAPATMA kelimesi geçen bir komut verdiğinde kullan. "
            "'bir şey istemiyorum', 'teşekkürler', 'tamam', 'görüşürüz' gibi ifadeler kapatma isteği DEĞİLDİR; bunlarda çağırma. "
            "Emin değilsen kullanıcıya kapatmak isteyip istemediğini sor. "
            "Başka bir uygulamayı veya oyunu kapatmak için BUNU DEĞİL close_app'i kullan."
        ),
        "parameters": {"type": "OBJECT", "properties": {}}
    },
    {
        "name": "close_app",
        "description": (
            "Bilgisayarda açık olan bir veya BİRDEN FAZLA uygulamayı/oyunu kapatır: Spotify, Chrome, Discord, The Last of Us, "
            "Steam oyunları, Word vb. Kullanıcı 'X'i kapat', 'X'ten çık', 'X'i sonlandır' derse kullan. "
            "Birden fazla uygulama istenirse ('Spotify, Chrome ve Discord'u kapat') hepsini TEK çağrıda, "
            "app_name alanında virgülle ayırarak ver: 'Spotify, Chrome, Discord'. "
            "Önce nazikçe kapatmayı dener; uygulama yanıt vermezse sonuç bunu söyler, o zaman kullanıcıya "
            "zorla kapatmak isteyip istemediğini sor. Kullanıcı 'zorla kapat' derse force=true ver."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "app_name": {
                    "type": "STRING",
                    "description": "Kapatılacak uygulama/oyun adı; birden fazlaysa virgülle ayır (örn. 'The Last of Us' veya 'Spotify, Chrome, Discord')"
                },
                "force": {
                    "type": "BOOLEAN",
                    "description": "true ise uygulama yanıt vermese de zorla sonlandırılır (kaydedilmemiş iş kaybolabilir)"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "open_app",
        "description": "Windows'ta herhangi bir uygulamayı açar: Spotify, Chrome, Discord, Terminal (komut ekranı), Dosya Gezgini, Visual Studio Code, WhatsApp vb.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "app_name": {
                    "type": "STRING",
                    "description": "Uygulama adı (örn. 'Spotify', 'Chrome', 'Terminal')"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "show_interface",
        "description": (
            "LİZ arayüzünün boyutunu değiştirir. LİZ bir uygulama açtığında kendini köşede küçük bir pencereye alır. "
            "Kullanıcı 'arayüzü aç', 'büyüt', 'tam ekran ol', 'kendini göster' derse mode='full'; "
            "'küçül', 'köşeye geç' derse mode='kucuk' kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {"mode": {"type": "STRING", "description": "full | kucuk"}},
            "required": ["mode"]
        }
    },
    {
        "name": "create_code_file",
        "description": (
            "Kullanici icin kod yazar: verilen kodu 'Belgeler\\LIZ Projeler' calisma klasorunde yeni bir dosyaya kaydeder "
            "ve dosyayi Visual Studio Code'da acar. Kullanici 'VS Code'da bana ... kodla', 'bir Python dosyasi olustur', "
            "'hesap makinesi kodu yaz' gibi bir sey istediginde kullan. content alanina eksiksiz, calisan, aciklamali kodun TAMAMINI yaz. "
            "Var olan dosyalarin uzerine yazmaz."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "filename": {"type": "STRING", "description": "Dosya adi ve uzantisi. Ornek: 'hesap_makinesi.py', 'index.html'"},
                "content": {"type": "STRING", "description": "Dosyaya yazilacak kodun tamami"},
                "project": {"type": "STRING", "description": "Opsiyonel proje klasoru adi. Ornek: 'hesap makinesi'"}
            },
            "required": ["filename", "content"]
        }
    },
    {
        "name": "open_code_project",
        "description": "LIZ Projeler calisma klasorunu veya icindeki bir projeyi Visual Studio Code'da acar.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "project": {"type": "STRING", "description": "Opsiyonel proje adi. Bos ise tum calisma klasoru acilir."}
            }
        }
    },
    {
        "name": "install_python_package",
        "description": (
            "Bilgisayardaki Python'a pip ile kutuphane kurar (sadece PyPI paket adlari). Kullanici 'pygame kur', "
            "'requests kutuphanesini indir' derse veya yazdigin kod bir dis kutuphaneye ihtiyac duyuyorsa kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {"package": {"type": "STRING", "description": "Paket adi veya virgulle en fazla 5 paket. Ornek: 'pygame' veya 'numpy, pandas'"}},
            "required": ["package"]
        }
    },
    {
        "name": "run_code_file",
        "description": (
            "LIZ Projeler klasorundeki bir kod dosyasini calistirir: .py dosyalari yeni bir terminal penceresinde, "
            ".html dosyalari tarayicida acilir. Kullanici 'kodu calistir', 'oyunu baslat' derse kullan. Dosya adi verilmezse en son dosya calisir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "filename": {"type": "STRING", "description": "Opsiyonel dosya adi. Ornek: 'dino_game.py'"},
                "project": {"type": "STRING", "description": "Opsiyonel proje klasoru adi"}
            }
        }
    },
    {
        "name": "list_code_projects",
        "description": "LIZ Projeler calisma klasorundeki projeleri ve dosyalari listeler.",
        "parameters": {"type": "OBJECT", "properties": {}}
    },
    {
        "name": "save_custom_word",
        "description": (
            "Kullanicinin sik kullandigi ozel bir ismi veya kelimeyi, ses taninmasinda karistirilmamasi icin kalici listeye ekler. "
            "Kullanici 'beni yanlis anliyorsun, Ahmet degil Amed', 'bu kelimeyi ogren' gibi bir sey soylediginde kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "correct": {"type": "STRING", "description": "Dogru yazim. Ornek: 'Amed'"},
                "misheard": {"type": "STRING", "description": "Karistirilan kelimeler, virgulle. Ornek: 'Ahmet, Ahmed'"}
            },
            "required": ["correct"]
        }
    },
    {
        "name": "save_app_alias",
        "description": (
            "Kullanicinin bir uygulamaya verdigi ozel adi kalici olarak kaydeder. "
            "open_app bir uygulamayi bulamadiginda ve kullanici gercek adini soylediginde, "
            "ya da kullanici 'X dediğimde Y'yi aç' dediginde kullan. Ornek: spoken_name='Minecraft', target='TLauncher'."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "spoken_name": {"type": "STRING", "description": "Kullanicinin soyledigi ad. Ornek: 'Minecraft'"},
                "target": {"type": "STRING", "description": "Acilacak gercek uygulama veya kisayol adi. Ornek: 'TLauncher'"}
            },
            "required": ["spoken_name", "target"]
        }
    },
    {
        "name": "sys_info",
        "description": "Sistem bilgisi alır: pil durumu, CPU, RAM, disk, saat, tarih, ağ bağlantısı.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "battery | cpu | ram | disk | time | date | network | all"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_weather",
        "description": (
            "Anlik hava durumunu ozetler. Konum verilmezse kullanicinin "
            "BULUNDUGU sehir otomatik tespit edilir. "
            "Kullanici hava durumunu, sicakligi veya yagmur durumunu sordugunda kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "location": {
                    "type": "STRING",
                    "description": "Sehir veya konum. Bos birakilirsa kullanicinin bulundugu sehir kullanilir."
                }
            }
        }
    },
    {
        "name": "get_calendar_events",
        "description": (
            "Takvimi okur (Outlook veya LİZ yerel takvimi). "
            "Bugun, yarin, siradaki etkinlik veya yaklasan ajandayi ozetler. "
            "Kullanici toplanti, takvim, ajanda, etkinlik veya gunluk programini sordugunda kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": (
                        "today | tomorrow | next | agenda | week veya dogal dilde "
                        "'onumuzdeki 30 gun', '2 hafta', 'bu ay', 'gelecek ay'"
                    )
                },
                "limit": {
                    "type": "NUMBER",
                    "description": "Maksimum etkinlik sayisi"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "add_calendar_event",
        "description": (
            "Takvime yeni etkinlik ekler. "
            "Kullanici toplanti, randevu, takvime ekleme veya etkinlik olusturma isterse kullan. "
            "Baslangic tarihini gercek tarih/saat olarak ver; bitis verilmezse varsayilan sure kullanilir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {
                    "type": "STRING",
                    "description": "Etkinlik basligi. Ornek: 'Disci Randevusu'"
                },
                "start_iso": {
                    "type": "STRING",
                    "description": "Baslangic tarih/saat. ISO veya yyyy-MM-dd HH:mm formatinda."
                },
                "end_iso": {
                    "type": "STRING",
                    "description": "Bitis tarih/saat. Opsiyonel."
                },
                "location": {
                    "type": "STRING",
                    "description": "Etkinlik konumu. Opsiyonel."
                },
                "notes": {
                    "type": "STRING",
                    "description": "Etkinlik notlari. Opsiyonel."
                },
                "calendar_name": {
                    "type": "STRING",
                    "description": "Eklenecek takvim adi. Opsiyonel."
                },
                "all_day": {
                    "type": "BOOLEAN",
                    "description": "true ise tum gun etkinligi olusturur."
                }
            },
            "required": ["title", "start_iso"]
        }
    },
    {
        "name": "delete_calendar_event",
        "description": (
            "Takvimden etkinlik siler. "
            "Kullanici bir toplantiyi, randevuyu veya takvim kaydini silmek istediginde kullan. "
            "Ayni ada birden fazla etkinlik varsa dogru kaydi bulmak icin baslangic tarihini gercek tarih/saat olarak ver."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {
                    "type": "STRING",
                    "description": "Silinecek etkinlik basligi. Ornek: 'Disci Randevusu'"
                },
                "start_iso": {
                    "type": "STRING",
                    "description": "Opsiyonel tarih/saat. Ayni isimli birden fazla etkinligi ayirt etmek icin kullan."
                },
                "calendar_name": {
                    "type": "STRING",
                    "description": "Opsiyonel takvim adi"
                },
                "delete_all_matches": {
                    "type": "BOOLEAN",
                    "description": "true ise eslesen tum etkinlikleri siler"
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "get_reminders",
        "description": (
            "Animsatici listesini okur. "
            "Bugunku, yaklasan, geciken veya tum acik animsaticilari ozetler. "
            "Kullanici hatirlatma, animsatici, reminder veya yapilacaklar listesini sordugunda kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "today | upcoming | overdue | all | next"
                },
                "limit": {
                    "type": "NUMBER",
                    "description": "Maksimum animsatici sayisi"
                },
                "list_name": {
                    "type": "STRING",
                    "description": "Istenirse belirli bir animsatici listesi adi"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "add_reminder",
        "description": (
            "Yeni bir animsatici ekler. "
            "Kullanici 'hatirlat', 'animsatici ekle', 'reminder kur' dediginde kullan. "
            "Goreli zaman ifadelerini bugunku tarih baglamina gore due_iso alanina ISO formatinda cevir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {
                    "type": "STRING",
                    "description": "Animsatici basligi"
                },
                "due_iso": {
                    "type": "STRING",
                    "description": "Opsiyonel tarih/saat. Ornek: 2026-04-13T09:00 veya tum gun icin 2026-04-13"
                },
                "notes": {
                    "type": "STRING",
                    "description": "Opsiyonel not"
                },
                "list_name": {
                    "type": "STRING",
                    "description": "Opsiyonel animsatici listesi"
                },
                "priority": {
                    "type": "STRING",
                    "description": "low | medium | high"
                },
                "all_day": {
                    "type": "BOOLEAN",
                    "description": "Tum gun animsatici ise true"
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "browser_control",
        "description": "Tarayıcıda URL açar, Google'da arama yapar veya YouTube'da ilk sonucu doğrudan oynatır.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "open_url | search | play_youtube"},
                "url":    {"type": "STRING", "description": "Açılacak URL (open_url için)"},
                "query":  {"type": "STRING", "description": "Arama sorgusu (search veya play_youtube için)"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "shell_run",
        "description": (
            "Windows PowerShell komutu çalıştırır ve çıktısını döndürür. "
            "Her çağrı ayrı bir oturumda, kullanıcının ev klasöründe başlar; cd bir sonraki çağrıya taşınmaz. "
            "Tam yol kullan veya Set-Location ile aynı komutta zincirle (komut1; komut2). "
            "bash komutları değil PowerShell komutları yaz."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "command": {
                    "type": "STRING",
                    "description": "Çalıştırılacak PowerShell komutu. Örn: Get-ChildItem \"C:\\Users\\...\\Desktop\""
                }
            },
            "required": ["command"]
        }
    },
    {
        "name": "toggle_webcam",
        "description": (
            "Gerçek zamanlı webcam akışını başlatır veya durdurur. "
            "Akış aktifken model sürekli kamera görüntüsü alır — 'bak', 'gör', 'göster', "
            "'kameraya bak', 'önümdekileri anlat', 'ne görüyorsun' gibi komutlarda 'start' kullan. "
            "'kamerayı kapat', 'artık bakma' gibi durumlarda 'stop' kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "start — akışı başlat  |  stop — akışı durdur"
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "play_media",
        "description": (
            "YouTube veya Spotify'da şarkı, müzik veya video açar. "
            "Kullanıcı belirli bir platform söylerse onu kullan. "
            "Belirtmezse uygun olanı dene. "
            "Kullanıcı 'çal', 'oynat', 'aç' diyorsa autoplay=true kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "Şarkı, sanatçı, albüm veya video arama ifadesi"
                },
                "provider": {
                    "type": "STRING",
                    "description": "auto | youtube | spotify"
                },
                "autoplay": {
                    "type": "BOOLEAN",
                    "description": "true ise mümkünse doğrudan oynatır"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "control_media",
        "description": (
            "Halihazirda calan medyayi kontrol eder: durdurur, devam ettirir, "
            "sonraki/onceki parcaya gecer. Spotify, YouTube veya hangi oynatici "
            "caliyorsa ona gider. "
            "Kullanici 'durdur', 'duraklat', 'sustur', 'muzigi kapat', 'devam et', "
            "'sonraki sarki', 'gec', 'onceki' gibi bir sey soyledigINDE bunu kullan. "
            "Yeni bir sarki BASLATMAK icin bu araci degil play_media'yi kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": (
                        "pause (durdur/duraklat) | resume (devam et) | stop (tamamen durdur) | "
                        "next (sonraki parca) | previous (onceki parca)"
                    )
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "analyze_screen",
        "description": (
            "Aktif pencerenin ekran goruntusunu alip Gemini vision ile analiz eder. "
            "Kullanici ekranda ne oldugunu, bir hatayi, gorunen metni, butonlari veya pencere icerigini sordugunda kullan. "
            "Bu surum yalnizca aktif pencereyi destekler."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "Kullanicinin ekranla ilgili sorusu. Ornek: 'Bu hatayi oku', 'Ekranda ne var?'"
                },
                "target": {
                    "type": "STRING",
                    "description": "Su an sadece active_window desteklenir."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "save_memory",
        "description": "Kullanıcı hakkında önemli bilgiyi kalıcı belleğe kaydeder. İsim, tercihler, projeler vb. duyunca sessizce çağır.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": "identity | preferences | projects | notes"
                },
                "key":   {"type": "STRING", "description": "Kısa anahtar (örn. 'name')"},
                "value": {"type": "STRING", "description": "Değer (İngilizce)"}
            },
            "required": ["category", "key", "value"]
        }
    },
    {
        "name": "delete_memory",
        "description": (
            "Kalici hafizadaki bir kaydi siler. "
            "Kullanici 'bunu hafizandan kaldir', 'unut', 'sil' gibi bir sey derse kullan. "
            "Mumkunse category ve key ile sil; emin degilsen match_text ile ilgili kaydi bulup kaldir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": "Kaydin kategorisi. Ornek: notes | identity | preferences | projects"
                },
                "key": {
                    "type": "STRING",
                    "description": "Silinecek anahtar. Ornek: dis_hekimi_randevusu"
                },
                "match_text": {
                    "type": "STRING",
                    "description": "Kaydi bulmak icin kullanilacak dogal dil parcasi. Ornek: 'dis hekimi randevusu'"
                }
            }
        }
    },
    {
        "name": "send_whatsapp_message",
        "description": (
            "WhatsApp Desktop veya WhatsApp Web üzerinden mesaj taslağı açar veya mesajı gönderir. "
            "Kişi adı veya telefon numarasıyla çalışabilir. "
            "Telefon numarası verilmemişse kişi adını önce kayıtlı WhatsApp kişileri ve içe aktarılan telefon rehberinde ara. "
            "Kullanıcı 'gönder', 'yolla', 'ile', 'hemen gönder' gibi açık bir gönderme niyeti söylüyorsa "
            "ekstra onay istemeden send_now=true kullan. "
            "Yalnızca 'hazırla', 'taslak aç', 'yaz ama gönderme' diyorsa send_now=false kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "recipient_name": {
                    "type": "STRING",
                    "description": "Kişi adı. Örn: 'Anne', 'Ahmet', 'Ece'"
                },
                "phone_number": {
                    "type": "STRING",
                    "description": "Uluslararası telefon numarası. Örn: +905551112233"
                },
                "message": {
                    "type": "STRING",
                    "description": "Gönderilecek mesaj içeriği"
                },
                "app_target": {
                    "type": "STRING",
                    "description": "desktop | web | auto. Varsayılan auto, tercihen desktop."
                },
                "send_now": {
                    "type": "BOOLEAN",
                    "description": "true ise sohbet açıldıktan sonra mesajı otomatik gönderir"
                }
            },
            "required": ["message"]
        }
    },
    {
        "name": "save_whatsapp_contact",
        "description": (
            "Sık kullanılan bir WhatsApp kişisini adı ve telefon numarasıyla kalıcı belleğe kaydeder. "
            "Kullanıcı bir kişiyi 'annem', 'Ahmet', 'iş ortağım' gibi tekrar kullanılacak şekilde tanımladığında kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "display_name": {
                    "type": "STRING",
                    "description": "Kaydedilecek kişi adı. Örn: 'Annem', 'Ahmet'"
                },
                "phone_number": {
                    "type": "STRING",
                    "description": "Uluslararası telefon numarası. Örn: +905551112233"
                },
                "aliases": {
                    "type": "STRING",
                    "description": "Virgülle ayrılmış alternatif hitaplar. Örn: 'anne, annem, mom'"
                }
            },
            "required": ["display_name", "phone_number"]
        }
    }
]
