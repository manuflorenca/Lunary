# Protótipos experimentais de áudio

Arquivos gerados a partir dos WAV de produção com FFmpeg e libvorbis (`-q:a 4`). Permanecem fora de `assets/` e não são referenciados pelo aplicativo. São apenas amostras para teste auditivo e de compatibilidade. Não foram validados em Flet Audio, Windows ou Android.
- `luna.wav` 1,045,294 bytes → `luna.ogg` 16,740 bytes (98.4% menor), duração 23.70s → 23.70s.
- `lunary_alarm.wav` 2,646,044 bytes → `lunary_alarm.ogg` 58,635 bytes (97.8% menor), duração 60.00s → 60.00s.
- `lunary_rest_alarm.wav` 2,646,044 bytes → `lunary_rest_alarm.ogg` 71,806 bytes (97.3% menor), duração 60.00s → 60.00s.
- `night.wav` 485,144 bytes → `night.ogg` 65,552 bytes (86.5% menor), duração 11.00s → 11.00s.
- `rain.wav` 525,020 bytes → `rain.ogg` 70,302 bytes (86.6% menor), duração 11.90s → 11.90s.

Teste manual necessário para cada arquivo. Confirme reprodução, interrupção manual dos alarmes, início/fim do loop de chuva e grilos, e comportamento ao alternar entre sons. Preserve os WAV originais até concluir esses testes.
